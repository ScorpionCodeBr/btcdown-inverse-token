#!/usr/bin/env python3
"""
T15 — BTCDOWN via long BTC put options instead of a 2x perpetual short.

Radical thesis (parallel exploration, 2026-12-11). Pure Python, stdlib only.
Not investment advice. No real money, no mainnet, no deploy.

THE IDEA
--------
The vault holds BTC collateral and buys BTC put options instead of holding a
2x perpetual short. The puts' negative delta replaces the short:

    dNAV/dS = c + n * delta_put = -NAV / S        (-1x target)

where c is the BTC held, n the number of puts (each on 1 BTC) and delta_put
the put's delta (between -1 and 0). The vault re-hedges daily: it adjusts
(c, n) so the total delta stays -1x and the NAV is preserved (minus
execution costs). Puts are rolled at expiry.

WHY DEEP IN-THE-MONEY, NOT AT-THE-MONEY
-----------------------------------------
An at-the-money put is almost all time value: a 30-day ATM put at 60% IV
costs ~US$ 6,174 per BTC, and the vault would need ~25% of the NAV in puts
to reach -2 delta. Held to expiry on a flat market, that premium is gone:
~-25% of NAV per month. Rejected (measured below as variant T15-A).

A deep in-the-money put (strike 1.33x spot) is almost all intrinsic value:
~US$ 30,339 per BTC, of which only ~US$ 339 is time value. Its delta is
~-0.94, so it behaves almost like a linear short, and the theta cost is
only the small time-value slice. The premium is large because most of it is
intrinsic value that moves 1:1 with spot — it is capital, not cost.

WHAT THE PUTS CHANGE (vs the perp design)
------------------------------------------
- No funding rate: there is no short paying or receiving funding.
- No liquidation: a long put's worst case is losing the premium. The +50%
  cliff of the perp (C1) disappears — the vault survives a +50% or +100%
  day. The price is tracking error: the hedge weakens as BTC rises (put
  delta -> 0), so the token under-delivers -1x on rallies.
- Long gamma: the vault GAINS from realized volatility (puts gain more on
  down moves than they lose on up moves). The perp design LOSES from
  volatility (decay). The put's cost is the volatility risk premium:
  implied vol (what the puts cost) minus realized vol (what the gamma
  P&L pays back). If realized vol equals implied vol, theta + gamma = 0
  (Black-Scholes PDE) and the hedge is free except spreads.
- No synchronous execution problem: buying a put is a single trade, not
  an async keeper order — but the venue problem is worse (see the doc):
  liquid BTC options live on Deribit (centralized), not on-chain.

MODEL
-----
- Black-Scholes European put, r = 0 (Deribit BTC options are BTC-settled;
  rates in BTC terms are ~0), IV sigma = 0.60 base (sensitivity 0.45/0.80).
  Live read 2026-12-11: Deribit 30D DVOL ~73%, ATM IV ~67% — the base
  case is cheaper than the market that day; the 0.80 sensitivity covers it.
- Primary variant T15-B: strike K = 1.33 x spot at roll, 30-day expiry,
  roll at expiry, daily delta re-hedge to exactly -1x, plus a RE-STRIKE
  rule: the puts are rolled whenever S/K leaves [0.60, 0.90] (a +-20%
  move from the strike reference). The rule is load-bearing, not cosmetic:
  below 0.60 the puts are so deep in the money that the delta equation
  demands negative BTC holdings (the vault cannot short spot); above 0.90
  delta collapses and the re-hedge demands an exploding number of nearly
  worthless puts (thousands of contracts on a +60%/day path). Without it
  the design is unexecutable on large moves; with it, each re-strike costs
  spread + fee on both legs (sell old, buy new).
- Execution costs: bid-ask spread 50 bps on traded premium (base;
  sensitivity 0/100 bps) + Deribit option fee 0.03% of traded notional,
  capped at 12.5% of the premium (fee schedule checked 2026-12-11) +
  delivery fee 0.015% on ITM settlement. Spot BTC trades to fund the puts
  are assumed at ~0 spread (major-venue spot spread is 1-2 bps; negligible
  next to the option costs, stated not ignored silently).
- Conventions (same as simulate.py): NAV0 = US$ 90,000, DOWN0 = US$ 100,
  supply 900 DOWN, BTC P0 = US$ 90,000. Redemption = NAV / P per 1 BTC
  deposited. Perp comparison tracks: gross -1x (daily re-anchored) and net
  of full daily taker settlement (0.18% of NAV/day, Hyperliquid taker).

REFERENCE EXAMPLE (must match, perp gross):
    BTC 90,000 -> 45,000 (-50%): NAV 90,000 -> 135,000, DOWN 100 -> 150,
    redemption 3 BTC.  BTC 90,000 -> 135,000 (+50%): NAV -> 45,000,
    DOWN 50, redemption 0.33 BTC (model only — on a real perp the short
    liquidates and the LIQ NAV is 0; see scenarios 20-22).
"""

import math
import os

P0 = 90_000.0
NAV0 = 90_000.0
SUPPLY = 900.0          # 1 deposited BTC generates 900 DOWN at US$ 100 each
DOWN0 = NAV0 / SUPPLY  # US$ 100

RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t15_puts.csv")


# ---------------------------------------------------------------- Black-Scholes
def _ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _npdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def bs_put(S, K, T, sigma, r=0.0):
    """European put under Black-Scholes. Returns (value, delta, gamma,
    theta_per_year). At expiry (T <= 0) the put is worth its intrinsic
    value, delta is -1 if in the money else 0, gamma and theta are 0."""
    if T <= 0.0:
        return (max(K - S, 0.0), -1.0 if S < K else 0.0, 0.0, 0.0)
    sqrt_t = math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * sqrt_t)
    d2 = d1 - sigma * sqrt_t
    value = K * math.exp(-r * T) * _ncdf(-d2) - S * _ncdf(-d1)
    delta = _ncdf(d1) - 1.0
    gamma = _npdf(d1) / (S * sigma * sqrt_t)
    theta = -S * _npdf(d1) * sigma / (2.0 * sqrt_t) \
        + r * K * math.exp(-r * T) * _ncdf(-d2)
    return (value, delta, gamma, theta)


# ------------------------------------------------------------------- mechanics
def solve_allocation(nav, S, V, delta):
    """(c, n) that gives total delta -nav/S while holding value nav.

    delta: c + n*delta = -nav/S ; value: c*S + n*V = nav.
    Solving: n = 2*nav / (V - delta*S), c = -nav/S - n*delta.
    V - delta*S = K * N(-d2) > 0 for a put, so n > 0 always.
    """
    denom = V - delta * S
    if denom <= 0.0:
        raise ValueError("put value minus delta*S must be positive")
    n = 2.0 * nav / denom
    c = -nav / S - n * delta
    return c, n


def deribit_fee_usd(traded_notional_btc, S, traded_premium_usd):
    """Deribit option fee: 0.03% of the underlying value per side, capped at
    12.5% of the option's premium (fee schedule checked 2026-12-11)."""
    fee = 0.0003 * traded_notional_btc * S
    return min(fee, 0.125 * traded_premium_usd)


def exec_cost_usd(trade_premium_usd, trade_notional_btc, S, spread_bps):
    """One option trade: bid-ask spread on the premium + Deribit fee."""
    return (spread_bps / 10_000.0) * trade_premium_usd \
        + deribit_fee_usd(trade_notional_btc, S, trade_premium_usd)


def perp_gross_factor(p_prev, p_new):
    """Gross -1x daily factor with daily re-anchoring (same as simulate.py
    nav_after with short_multiple=2.0), floored at 0."""
    return max(0.0, 2.0 - p_new / p_prev)


def run_path(name, prices, strike_mult=1.33, expiry_days=30, sigma=0.60,
             spread_bps=50.0, verbose=False):
    """Runs one price path through the put vault. Returns a dict with the
    final state, the daily rows, and the cost decomposition.

    State: c (BTC held), n (puts), K (strike), days_left. Day 0 is the
    inception: the vault buys puts struck at strike_mult * P0 with
    expiry_days to expiry, sized for exactly -1x delta.
    Each day: the price moves, the puts are marked, theta/gamma P&L are
    split out (theta = time decay at constant price; gamma = convexity
    beyond the linear delta move), then either the puts expire (settle to
    intrinsic + roll into fresh puts struck at strike_mult * current spot)
    or the vault re-hedges (adjusts n to restore exactly -1x delta,
    funded by selling/buying BTC, paying spread + Deribit fee).
    Perp tracks: gross -1x and net of full daily taker settlement
    (0.18% of NAV/day) on the same path, for comparison.
    """
    rows = []
    # --- inception (day 0) ---
    S = prices[0]
    K = strike_mult * S
    T = expiry_days / 365.0
    V, delta, _, _ = bs_put(S, K, T, sigma)
    c, n = solve_allocation(NAV0, S, V, delta)
    nav = NAV0
    days_left = expiry_days
    cum_theta = 0.0
    cum_gamma = 0.0
    cum_costs = 0.0
    cum_roll_spread = 0.0
    cum_restrikes = 0
    max_n = n
    min_c = c
    flags = []
    perp_gross = NAV0
    perp_net = NAV0
    rows.append((0, S, nav, nav / SUPPLY, nav / S, c, n, K, days_left,
                 0.0, 0.0, 0.0, perp_gross, perp_net))
    for day in range(1, len(prices)):
        S_prev = prices[day - 1]
        S = prices[day]
        # --- perp tracks on the same path ---
        f = perp_gross_factor(S_prev, S)
        perp_gross = perp_gross * f
        perp_net = perp_net * f
        if perp_net > 0.0:
            perp_net = max(0.0, perp_net - 0.0018 * perp_net)
        # --- mark the puts at the new price, old expiry ---
        # NOTE: delta_old must be the delta at the START of the day
        # (S_prev). Using the delta at the new price understates the
        # linear move and flips the sign of the gamma split.
        T_old = days_left / 365.0
        V_old_T, _, _, _ = bs_put(S, K, T_old, sigma)
        V_old_price, delta_old, _, _ = bs_put(S_prev, K, T_old, sigma)
        # P&L split (per put): theta = decay at constant price;
        # gamma = move beyond the linear delta move.
        T_new = (days_left - 1) / 365.0
        V_new_T, _, _, _ = bs_put(S, K, T_new, sigma)
        theta_day = n * (V_new_T - V_old_T)
        gamma_day = n * ((V_old_T - V_old_price) - delta_old * (S - S_prev))
        cum_theta += theta_day
        cum_gamma += gamma_day
        days_left -= 1
        if days_left == 0:
            # --- expiry: puts settle to intrinsic, then roll ---
            intrinsic = max(K - S, 0.0)
            settled_cash = n * intrinsic
            # delivery fee 0.015% of underlying on ITM settlement
            delivery_fee = 0.00015 * n * S if intrinsic > 0.0 else 0.0
            nav = c * S + settled_cash - delivery_fee
            cum_costs += delivery_fee
            # roll into fresh puts struck at strike_mult * current spot
            K = strike_mult * S
            days_left = expiry_days
            T = expiry_days / 365.0
            V, delta, _, _ = bs_put(S, K, T, sigma)
            nav_settled = c * S + settled_cash - delivery_fee
            nav_target = nav_settled
            for _ in range(3):  # fixed point: costs depend on trade size
                c_new, n_new = solve_allocation(nav_target, S, V, delta)
                cost = exec_cost_usd(n_new * V, n_new, S, spread_bps)
                nav_target = max(0.0, nav_settled - cost)
            c, n = solve_allocation(nav_target, S, V, delta)
            cost = nav_settled - nav_target
            cum_costs += cost
            cum_roll_spread += cost
            nav = c * S + n * V
            assert abs(nav - nav_target) < 1.0, "roll allocation does not hold NAV"
            if c < 0.0:
                flags.append(f"day {day}: c < 0 after roll ({c:.4f} BTC)")
        elif S / K < 0.60 or S / K > 0.90:
            # --- re-strike: the puts left the usable moneyness band ---
            # At inception S/K = 1/1.33 = 0.75, so the band is a +-20%
            # move from the strike reference. Below 0.60 the puts are so
            # deep in the money (delta -> -1) that the delta equation
            # demands negative BTC holdings (c < 0) — the vault cannot
            # short spot, so it must roll. Above 0.90 the puts are so
            # close to the strike that delta collapses and the re-hedge
            # demands an exploding number of nearly worthless puts.
            # The old puts are SOLD at market (capturing their remaining
            # time value back) and fresh puts are bought at 1.33x spot.
            # Both legs pay spread + Deribit fee.
            V_old, _, _, _ = bs_put(S, K, T_new, sigma)
            sale_value = n * V_old
            sale_cost = exec_cost_usd(sale_value, n, S, spread_bps)
            nav_after_sale = c * S + sale_value - sale_cost
            cum_costs += sale_cost
            cum_roll_spread += sale_cost
            cum_restrikes += 1
            K = strike_mult * S
            days_left = expiry_days
            V, delta, _, _ = bs_put(S, K, expiry_days / 365.0, sigma)
            nav_target = nav_after_sale
            for _ in range(3):  # fixed point: costs depend on trade size
                c_new, n_new = solve_allocation(nav_target, S, V, delta)
                cost = exec_cost_usd(n_new * V, n_new, S, spread_bps)
                nav_target = max(0.0, nav_after_sale - cost)
            c, n = solve_allocation(nav_target, S, V, delta)
            cost = nav_after_sale - nav_target
            cum_costs += cost
            cum_roll_spread += cost
            nav = c * S + n * V
            assert abs(nav - nav_target) < 1.0, "restrike allocation does not hold NAV"
        else:
            # --- ordinary day: mark and re-hedge to exactly -1x ---
            V, delta, _, _ = bs_put(S, K, T_new, sigma)
            nav_pre = c * S + n * V
            nav_target = nav_pre
            for _ in range(3):  # fixed point: costs depend on trade size
                c_new, n_new = solve_allocation(nav_target, S, V, delta)
                traded_n = abs(n_new - n)
                cost = exec_cost_usd(traded_n * V, traded_n, S, spread_bps)
                nav_target = max(0.0, nav_pre - cost)
            c, n = solve_allocation(nav_target, S, V, delta)
            cost = nav_pre - nav_target
            cum_costs += cost
            nav = c * S + n * V
            assert abs(nav - nav_target) < 1.0, "allocation does not hold NAV"
        max_n = max(max_n, n)
        min_c = min(min_c, c)
        if c < 0.0:
            flags.append(f"day {day}: c < 0 ({c:.4f} BTC)")
        if n > 20.0:
            flags.append(f"day {day}: put notional {n:.2f} BTC (extreme re-hedge)")
        rows.append((day, S, nav, nav / SUPPLY, nav / S if S else 0.0, c, n,
                     K, days_left, cum_theta, cum_gamma, cum_costs,
                     perp_gross, perp_net))
    return {
        "name": name, "rows": rows, "strike_mult": strike_mult,
        "expiry_days": expiry_days, "sigma": sigma, "spread_bps": spread_bps,
        "final_nav": rows[-1][2], "final_down": rows[-1][3],
        "final_redeem": rows[-1][4], "final_c": rows[-1][5],
        "final_n": rows[-1][6], "cum_theta": cum_theta,
        "cum_gamma": cum_gamma, "cum_costs": cum_costs,
        "cum_roll_spread": cum_roll_spread, "cum_restrikes": cum_restrikes,
        "max_n": max_n, "min_c": min_c,
        "flags": flags, "perp_gross_final": perp_gross,
        "perp_net_final": perp_net, "days": len(prices) - 1,
    }


def print_result(res, show_rows=False):
    r = res
    print(f"\n== {r['name']} ==")
    print(f"Put: strike {r['strike_mult']:.2f}x spot at roll, "
          f"{r['expiry_days']}-day expiry, IV {r['sigma'] * 100:.0f}%, "
          f"spread {r['spread_bps']:.0f} bps on premium")
    if show_rows:
        print(f"{'day':>3} | {'BTC (US$)':>12} | {'NAV (US$)':>12} | "
              f"{'DOWN (US$)':>11} | {'redemption (BTC)':>13} | "
              f"{'BTC held':>8} | {'puts':>6} | {'cum theta':>11} | "
              f"{'cum gamma':>11} | {'cum costs':>10}")
        for (day, price, nav, down, redeem, c, n, K, dl, th, ga, co,
             pg, pn) in r["rows"]:
            print(f"{day:>3} | {price:>12,.2f} | {nav:>12,.2f} | "
                  f"{down:>11,.2f} | {redeem:>13,.4f} | {c:>8,.4f} | "
                  f"{n:>6,.2f} | {th:>11,.2f} | {ga:>11,.2f} | {co:>10,.2f}")
    last = r["rows"][-1]
    print(f"BTC change: {(last[1] / r['rows'][0][1] - 1) * 100:+.2f}% | "
          f"NAV/DOWN change: {(r['final_nav'] / NAV0 - 1) * 100:+.2f}% | "
          f"Final redemption: {r['final_redeem']:.4f} BTC per 1 deposited BTC")
    print(f"Perp on the same path — gross: US$ {r['perp_gross_final']:,.2f} "
          f"({(r['perp_gross_final'] / NAV0 - 1) * 100:+.2f}%), net of full "
          f"daily taker settlement: US$ {r['perp_net_final']:,.2f} "
          f"({(r['perp_net_final'] / NAV0 - 1) * 100:+.2f}%)")
    print(f"Put vault at end: {r['final_c']:.4f} BTC held + "
          f"{r['final_n']:.2f} puts (max {r['max_n']:.2f} puts, "
          f"min {r['min_c']:.4f} BTC held), "
          f"{r['cum_restrikes']} re-strikes")
    print(f"Cost split over {r['days']} days: theta US$ {r['cum_theta']:,.2f} "
          f"({r['cum_theta'] / NAV0 * 100:+.2f}% of initial NAV), "
          f"gamma P&L US$ {r['cum_gamma']:,.2f} "
          f"({r['cum_gamma'] / NAV0 * 100:+.2f}%), execution costs "
          f"US$ {r['cum_costs']:,.2f} "
          f"({r['cum_costs'] / NAV0 * 100:.2f}%, of which roll "
          f"US$ {r['cum_roll_spread']:,.2f})")
    net_hedge = r['cum_theta'] + r['cum_gamma'] - r['cum_costs']
    print(f"Net hedge P&L (theta + gamma - costs): US$ {net_hedge:,.2f} "
          f"({net_hedge / NAV0 * 100:+.2f}% of initial NAV)")
    if r["days"] >= 365:
        ann = (r['final_nav'] / NAV0) ** (365.0 / r['days']) - 1.0
        ann_perp_net = (r['perp_net_final'] / NAV0) ** (365.0 / r['days']) - 1.0
        print(f"Annualized drag on this path: T15 {ann * 100:+.2f}%/year vs "
              f"perp net {ann_perp_net * 100:+.2f}%/year")
    for f in r["flags"]:
        print(f"FLAG: {f}")
    if r["final_nav"] == 0.0:
        print("NAV is zero — terminal (this should not happen for puts: "
              "a long put cannot liquidate the vault).")


def main():
    results = []

    # --- price paths (same as simulate.py scenarios 1-6 and 18) ---
    path_s1 = [90_000.0, 45_000.0]                       # -50% in 1 day
    path_s2 = [90_000.0, 135_000.0]                      # +50% in 1 day
    path_s3 = [90_000.0]
    for _ in range(5):
        path_s3.append(path_s3[-1] * 1.10)
        path_s3.append(path_s3[-1] / 1.10)               # sideways +-10%, 10d
    path_s4 = [90_000.0]
    for _ in range(10):
        path_s4.append(path_s4[-1] * 0.90)               # -10%/day, 10d
    path_s5 = [90_000.0, 144_000.0, 230_400.0]           # +60%/day, 2d
    path_s6 = [90_000.0, 180_000.0]                      # +100% in 1 day
    path_s18 = [90_000.0]
    for _ in range(15):
        path_s18.append(path_s18[-1] * 1.02)
        path_s18.append(path_s18[-1] / 1.02)             # sideways +-2%, 30d
    # expiry paths: crash / rally, then flat into expiry (day 30)
    path_s1x = [90_000.0, 45_000.0] + [45_000.0] * 29
    path_s2x = [90_000.0, 135_000.0] + [135_000.0] * 29
    # annual paths: flat, and realistic sideways +-2% for 365 days
    path_flat365 = [90_000.0] * 366
    path_side365 = [90_000.0]
    for _ in range(182):
        path_side365.append(path_side365[-1] * 1.02)
        path_side365.append(path_side365[-1] / 1.02)
    path_side365.append(path_side365[-1] / 1.02)         # 365 days total

    # --- primary variant T15-B: deep ITM puts, 1.33x strike, 30d ---
    results.append(run_path(
        "T15-B-1 — BTC 90,000 -> 45,000 (-50% in 1 day), deep ITM puts",
        path_s1))
    results.append(run_path(
        "T15-B-2 — BTC 90,000 -> 135,000 (+50% in 1 day), deep ITM puts",
        path_s2))
    results.append(run_path(
        "T15-B-3 — volatile sideways BTC for 10 days (ends at 90,000)",
        path_s3))
    results.append(run_path(
        "T15-B-4 — BTC falls 10% per day for 10 days", path_s4))
    results.append(run_path(
        "T15-B-5 — BTC +60% per day for 2 days", path_s5))
    results.append(run_path(
        "T15-B-6 — BTC 90,000 -> 180,000 (+100% in 1 day)", path_s6))
    results.append(run_path(
        "T15-B-18 — realistic-volatility sideways BTC for 30 days "
        "(alternates +2% / -1.96%, ends at 90,000)", path_s18))
    results.append(run_path(
        "T15-B-1x — BTC crashes to 45,000, then flat into expiry (day 30)",
        path_s1x))
    results.append(run_path(
        "T15-B-2x — BTC rallies to 135,000, then flat into expiry (day 30)",
        path_s2x))
    results.append(run_path(
        "T15-B-F365 — BTC flat at 90,000 for 365 days (pure theta + rolls)",
        path_flat365))
    results.append(run_path(
        "T15-B-S365 — realistic sideways BTC for 365 days (+-2%)",
        path_side365))

    # --- rejected variant T15-A: ATM puts (strike = spot at roll) ---
    results.append(run_path(
        "T15-A-S365 — ATM puts, realistic sideways BTC for 365 days "
        "(why ATM is rejected: premium is ~25% of NAV per month)",
        path_side365, strike_mult=1.0))
    results.append(run_path(
        "T15-A-2 — ATM puts, BTC +50% in 1 day", path_s2, strike_mult=1.0))

    # --- sensitivities on the 365-day sideways path (T15-B base) ---
    results.append(run_path(
        "T15-B-S365-IV45 — IV 45% (realized vol near implied)",
        path_side365, sigma=0.45))
    results.append(run_path(
        "T15-B-S365-IV80 — IV 80% (live DVOL was ~73% on 2026-12-11)",
        path_side365, sigma=0.80))
    results.append(run_path(
        "T15-B-S365-SP0 — zero spread (frictionless execution)",
        path_side365, spread_bps=0.0))
    results.append(run_path(
        "T15-B-S365-SP100 — spread 100 bps on premium",
        path_side365, spread_bps=100.0))
    results.append(run_path(
        "T15-B-S365-K120 — strike 1.20x spot at roll",
        path_side365, strike_mult=1.20))
    results.append(run_path(
        "T15-B-S365-K150 — strike 1.50x spot at roll",
        path_side365, strike_mult=1.50))
    results.append(run_path(
        "T15-B-S365-T90 — 90-day expiry, rolled quarterly",
        path_side365, expiry_days=90))

    for res in results:
        print_result(res)

    # --- summary table ---
    print("\n== SUMMARY — final NAV (US$) per path ==")
    print(f"{'scenario':<62} | {'T15 NAV':>10} | {'perp gross':>10} | "
          f"{'perp net':>10} | {'T15 redeem':>11}")
    for res in results:
        print(f"{res['name'][:62]:<62} | {res['final_nav']:>10,.2f} | "
              f"{res['perp_gross_final']:>10,.2f} | "
              f"{res['perp_net_final']:>10,.2f} | {res['final_redeem']:>11,.4f}")

    # --- save CSV ---
    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        f.write("scenario,strike_mult,expiry_days,iv,spread_bps,days,"
                "final_nav_usd,final_down_usd,final_redeem_btc,"
                "perp_gross_usd,perp_net_usd,cum_theta_usd,cum_gamma_usd,"
                "cum_costs_usd,restrikes,final_btc_held,final_puts\n")
        for res in results:
            f.write(f"\"{res['name']}\",{res['strike_mult']},"
                    f"{res['expiry_days']},{res['sigma']},{res['spread_bps']},"
                    f"{res['days']},{res['final_nav']:.2f},"
                    f"{res['final_down']:.2f},{res['final_redeem']:.4f},"
                    f"{res['perp_gross_final']:.2f},{res['perp_net_final']:.2f},"
                    f"{res['cum_theta']:.2f},{res['cum_gamma']:.2f},"
                    f"{res['cum_costs']:.2f},{res['cum_restrikes']},"
                    f"{res['final_c']:.4f},"
                    f"{res['final_n']:.4f}\n")
    print(f"\nSaved {RESULTS_PATH}")

    # --- self-checks (asserts) ---
    # Black-Scholes sanity: ATM 30d put ~US$ 6,174; deep ITM K=120k ~US$ 30,339.
    v_atm, d_atm, _, _ = bs_put(90_000.0, 90_000.0, 30 / 365.0, 0.60)
    assert abs(v_atm - 6174.0) < 150.0, f"ATM put value {v_atm:.2f}"
    v_itm, d_itm, _, _ = bs_put(90_000.0, 120_000.0, 30 / 365.0, 0.60)
    assert abs(v_itm - 30339.0) < 150.0, f"deep ITM put value {v_itm:.2f}"
    assert abs(d_itm - (-0.9437)) < 0.01, f"deep ITM delta {d_itm:.4f}"
    # Inception delta is exactly -1x by construction.
    c0, n0 = solve_allocation(NAV0, P0, v_itm, d_itm)
    total_delta = c0 + n0 * d_itm
    assert abs(total_delta - (-NAV0 / P0)) < 1e-9, "inception delta not -1x"
    # P1 (crash -50%): T15 must track the +50% target closely.
    assert 130_000.0 < results[0]["final_nav"] < 145_000.0, \
        f"T15-B-1 NAV {results[0]['final_nav']:.2f}"
    # P2 (+50% day): NO liquidation — NAV stays well above zero, unlike the
    # perp (LIQ NAV 0). Tracking is loose by design (hedge weakens).
    assert results[1]["final_nav"] > 50_000.0, \
        f"T15-B-2 NAV {results[1]['final_nav']:.2f} — liquidation-like loss"
    # P6 (+100% day): the vault survives; the perp is terminal at 0.
    assert results[5]["final_nav"] > 50_000.0, \
        f"T15-B-6 NAV {results[5]['final_nav']:.2f}"
    assert results[5]["perp_gross_final"] == 0.0, "perp gross must be 0"
    # Flat year: theta drags the NAV down but the vault survives.
    assert 0.0 < results[9]["final_nav"] < NAV0, \
        f"flat-year NAV {results[9]['final_nav']:.2f}"
    # Sideways year: T15 must end far above the perp net (the bleed claim).
    assert results[10]["final_nav"] > 1.5 * results[10]["perp_net_final"], \
        f"T15 {results[10]['final_nav']:.2f} vs perp net " \
        f"{results[10]['perp_net_final']:.2f}"
    # ATM variant must be much worse than deep ITM on the same path.
    assert results[11]["final_nav"] < 0.5 * results[10]["final_nav"], \
        "ATM variant should be far worse than deep ITM"
    print("\nAll self-checks passed.")


if __name__ == "__main__":
    main()
