#!/usr/bin/env python3
"""
T16 simulation: peer-to-peer hedge via DLC (Discreet Log Contract) instead
of a perpetual short. Pure Python, stdlib only. Not investment advice.

Thesis: the vault stops opening a short on a perp venue and instead locks
real BTC with a hedge provider in a Taproot 2-of-2 DLC on Bitcoin L1. The
payout is settled by an oracle attestation at expiry (maturity), so there
is no venue, no funding rate, no liquidation by margin, no async order
execution and no borrow fee. The design reuses the Satoshi Dollar DLC
machinery (Taproot 2-of-2 vault, 5-of-7 FROST oracle set over a 1h TWAP,
7-day maturity, +/-30% roll trigger) with a different payout function:
the inverse payoff instead of a dollar peg.

Conventions (same as simulation/simulate.py): NAV0 = US$ 90,000,
DOWN0 = US$ 100, BTC P0 = US$ 90,000, supply 900 DOWN (1 BTC deposited).

Mechanism, one DLC leg:
  - Vault locks V BTC, provider locks C_p BTC, total T = V + C_p, in a
    2-of-2 Taproot address. Both sides pre-sign the CETs (Contract
    Execution Transactions) covering the price outcomes; the oracle
    attestation at maturity picks the winning CET.
  - The vault's BTC payout at price P is the BTC that buys the model NAV:
        V_vault(P) = NAV(P) / P,  NAV(P) = NAV_leg * (2 - P / P_ref),
    capped to [0, T]: below the covered range the vault takes all T BTC
    (upside capped), above 2x P_ref it takes 0 (the model's own zero).
  - The covered range is set by the provider's collateral: the lowest
    price fully covered is P_min = P_ref * 2 / (2 + C_p / V). With
    V = 1 BTC and C_p = 2 BTC, P_min = US$ 45,000 (-50%), and the top of
    the range is 2x P_ref = US$ 180,000, which is exactly the model's
    zero -- the top cap costs nothing against the model.
  - Roll: at maturity (7 days, the SATD tenor) the DLC settles, the vault
    re-locks its BTC with a (possibly new) provider at the new reference
    price, and the provider's collateral is re-sized to the same multiple
    of the vault's BTC. The premium and the on-chain fees are paid out of
    the NAV at each roll.
  - Tenor effect (measured in section B): inside one leg the payoff is
    linear from the leg's reference price -- there is no daily
    re-anchoring. A weekly roll therefore compounds less than the daily
    model on a sustained directional move (it captures ~75% of the
    daily model's crash gain on the scenario-4 path) and decays less on
    a sideways path (fewer re-anchorings). The tenor trades compounding
    against decay; 7 days is the SATD precedent, 1 day reproduces the
    model exactly (verified in section B).
  - The premium is the price of the provider's participation (SATD
    precedent: a stability fee of 1-8% APY, default 3%, on the locked
    amount -- see satoshi-dollar/DLC_ORACLE_SPEC.md). It is charged as an
    annual rate on the provider's locked collateral, so as a fraction of
    the NAV it is rate * C_p / V. Sign: the vault PAYS the provider.
  - On-chain fees are a stated assumption: US$ 10 per roll (funding tx +
    settlement tx on Bitcoin L1), i.e. US$ 520/year = 0.58%/year of a
    US$ 90,000 NAV. They are fixed in USD, so they bite harder on a
    small vault -- the DLC has a minimum viable scale.

Reference example (must match, inside the covered range):
    BTC 90,000 -> 45,000 (-50%): NAV 90,000 -> 135,000, DOWN 100 -> 150,
    redemption = 135,000 / 45,000 = 3 BTC.
    BTC 90,000 -> 135,000 (+50%): NAV 90,000 -> 45,000, DOWN 100 -> 50,
    redemption = 45,000 / 135,000 = 0.3333 BTC.
    NOTE the +50% day: the DLC vault is NOT liquidated (the perp LIQ NAV
    is 0 there -- simulation scenarios 20-22). The DLC only dies at
    +100% in one leg, the model's own zero.

What the simulation measures:
  A. Coverage: P_min and max redemption vs provider collateral.
  B. Price paths (the canonical paths of simulate.py, scenarios 1-6):
     model NAV (daily rebalancing, gross) vs DLC NAV (weekly rolls) vs
     perp LIQ NAV (0 once a period's rise reaches +50%).
  C. Premium cost: annual drag as % of NAV for premium rates 1/3/8% APY
     on the provider's collateral, and the breakeven premium against the
     out-of-box package (RELATORIO_VIABILIDADE.md section 10).
  D. Provider Monte Carlo: the hedge provider locks 2 BTC for one week;
     BTC lognormal, annual vol 50%, drift -20% / 0% / +50% per year.
     Distribution of the provider's weekly return, and how often the
     vault's cap binds (P < US$ 45,000 in the week).
  E. Oracle stress: what a wrong attestation costs each side.
  F. Roll-failure stress: no provider at the day-7 roll, vault unhedged
     while BTC falls 10%/day for 3 days.

Limitations (stated, not hidden): the premium is a parameter, not a
market quote -- there is no deep DLC provider market today, so the
clearing premium is unknown; the CET outcome set is discretized (a 1%
price step leaves up to ~0.5% of NAV of payout rounding, not simulated);
mint/redeem inside a leg needs a mutual early close or a buffer (not
simulated -- see the thesis doc); the EVM vault cannot hold a Bitcoin
key, so the vault side of the DLC needs an off-chain operator (liveness,
not custody -- see the thesis doc).
"""

import csv
import math
import os
import random

P0 = 90_000.0
NAV0 = 90_000.0
SUPPLY = 900.0
DOWN0 = NAV0 / SUPPLY

RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t16_dlc.csv")


def p_min(provider_btc, vault_btc=1.0, p_ref=P0):
    """Lowest price fully covered by the DLC leg.

    V_vault(P) = NAV_leg * (2 - P/P_ref) / P must stay <= V + C_p.
    With NAV_leg = V * P_ref this gives P_min = P_ref * 2 / (2 + C_p/V).
    """
    return p_ref * 2.0 / (2.0 + provider_btc / vault_btc)


def dlc_vault_btc(p, p_ref, vault_btc, provider_btc):
    """Vault's BTC payout at price p inside one DLC leg, capped [0, total]."""
    total = vault_btc + provider_btc
    nav_model = vault_btc * p_ref * (2.0 - p / p_ref)
    v = nav_model / p if p > 0 else 0.0
    return min(max(v, 0.0), total)


def run_dlc_path(prices, provider_multiple=2.0, tenor_days=7,
                 premium_apy=0.0, onchain_fee_usd_per_roll=0.0,
                 start_nav=NAV0, start_price=P0):
    """Runs a price series under the DLC hedge. Returns (final_nav, rows).

    prices[0] is the start price. The DLC leg re-anchors (rolls) every
    ``tenor_days`` days, except on the final day. At each roll the premium
    for the leg (premium_apy on the provider's locked collateral, pro-rated
    by tenor/365) and the on-chain fee are deducted from the NAV. Rows are
    (day, price, nav, down, redeem_btc). The NAV between rolls is the
    marked value of the live DLC leg (capped by the total locked funds).
    """
    vault_btc = start_nav / start_price
    p_ref = start_price
    nav_ref = start_nav
    provider_btc = provider_multiple * vault_btc
    rows = [(0, start_price, start_nav, start_nav / SUPPLY,
             start_nav / start_price)]
    nav = start_nav
    for day in range(1, len(prices)):
        p = prices[day]
        nav_mark = nav_ref * (2.0 - p / p_ref)
        nav_mark = min(max(nav_mark, 0.0), (vault_btc + provider_btc) * p)
        nav = nav_mark
        if day % tenor_days == 0 and day < len(prices) - 1:
            premium_usd = (premium_apy * provider_btc * p_ref
                           * tenor_days / 365.0)
            nav = max(0.0, nav - premium_usd - onchain_fee_usd_per_roll)
            vault_btc = nav / p if p > 0 else 0.0
            p_ref = p
            nav_ref = nav
            provider_btc = provider_multiple * vault_btc
        rows.append((day, p, nav, nav / SUPPLY, nav / p if p > 0 else 0.0))
    return nav, rows


def run_model_path(prices, start_nav=NAV0):
    """Gross model NAV with daily rebalancing (the perp design's model)."""
    nav = start_nav
    for i in range(1, len(prices)):
        nav = max(0.0, nav * (2.0 - prices[i] / prices[i - 1]))
    return nav


def run_liq_path(prices, start_nav=NAV0, boundary=0.50):
    """Perp LIQ NAV: 0 from the first day whose rise reaches +boundary."""
    nav = start_nav
    for i in range(1, len(prices)):
        if prices[i] / prices[i - 1] - 1.0 >= boundary:
            return 0.0
        nav = max(0.0, nav * (2.0 - prices[i] / prices[i - 1]))
    return nav


def sideways_prices(days, up_pct=0.10):
    """Alternating +up% / -up%/(1+up%) so the price returns to P0."""
    prices = [P0]
    p = P0
    for d in range(1, days + 1):
        if d % 2 == 1:
            p = p * (1.0 + up_pct)
        else:
            p = p / (1.0 + up_pct)
        prices.append(p)
    return prices


def fall_prices(days, daily_pct=-0.10):
    prices = [P0]
    p = P0
    for _ in range(days):
        p = p * (1.0 + daily_pct)
        prices.append(p)
    return prices


def main():
    out = []

    # ---- Reference example (asserts) ----
    nav, _ = run_dlc_path([P0, 45_000.0])
    assert abs(nav - 135_000.0) < 0.01, nav
    assert abs(nav / 45_000.0 - 3.0) < 1e-9
    nav, _ = run_dlc_path([P0, 135_000.0])
    assert abs(nav - 45_000.0) < 0.01, nav
    assert abs(nav / 135_000.0 - 1.0 / 3.0) < 1e-9
    nav, _ = run_dlc_path([P0, 180_000.0])
    assert nav == 0.0, nav
    # Coverage formula: C_p = 2 BTC covers down to US$ 45,000; a single
    # leg from US$ 90,000 to US$ 31,381.06 pays NAV0*(2 - P/P0)/P =
    # 4.7359 BTC (the 7.4388 BTC of scenario 4 is the DAILY-rebalanced
    # model, not one leg -- the weekly DLC re-anchors only at the roll).
    assert abs(p_min(2.0) - 45_000.0) < 0.01
    assert abs(dlc_vault_btc(31_381.06, P0, 1.0, 6.44) - 4.7359) < 0.001
    # Tenor 1 (daily rolls) reproduces the daily model exactly.
    nav_t1, _ = run_dlc_path(fall_prices(10), provider_multiple=2.0,
                             tenor_days=1)
    assert abs(nav_t1 - run_model_path(fall_prices(10))) < 0.01, nav_t1
    out.append("reference example OK: -50% -> NAV 135,000 / 3 BTC; "
               "+50% -> NAV 45,000 / 0.3333 BTC; +100% -> NAV 0")

    # ---- A. Coverage vs provider collateral ----
    out.append("\nA. COVERAGE vs PROVIDER COLLATERAL (vault locks 1 BTC)")
    out.append("C_p (BTC) | total locked (BTC) | P_min (USD) | P_min move | "
               "max redemption (BTC)")
    coverage = []
    for cp in (1.0, 2.0, 3.0, 4.0, 6.44, 8.0):
        pm = p_min(cp)
        coverage.append((cp, 1.0 + cp, pm, pm / P0 - 1.0, 1.0 + cp))
        out.append(f"  {cp:>5} | {1.0 + cp:>18.2f} | {pm:>11,.2f} | "
                   f"{pm / P0 - 1.0:>+9.1%} | {1.0 + cp:>19.2f}")
    out.append("  Reading: C_p = 2 BTC covers a fall to US$ 45,000 (-50%); "
               "below that the vault's upside is capped at 3 BTC. C_p = 4 "
               "BTC covers -66.7% in a week; C_p = 6.44 BTC covers -76.3%. "
               "Deeper coverage costs a higher premium (section C) -- "
               "coverage is bought with the provider's locked capital.")

    # ---- B. Price paths ----
    out.append("\nB. PRICE PATHS: model (daily rebalance, gross) vs DLC "
               "(weekly roll) vs perp LIQ")
    paths = {
        "S1 -50% in 1 day": [P0, 45_000.0],
        "S2 +50% in 1 day": [P0, 135_000.0],
        "S3 sideways +-10%, 10d": sideways_prices(10),
        "S4 -10%/day x10 (to 31,381)": fall_prices(10),
        "S5 +60%/day x2": [P0, 144_000.0, 230_400.0],
        "S6 +100% in 1 day": [P0, 180_000.0],
    }
    path_rows = []
    for name, prices in paths.items():
        model = run_model_path(prices)
        liq = run_liq_path(prices)
        dlc2, _ = run_dlc_path(prices, provider_multiple=2.0)
        dlc22, _ = run_dlc_path(prices, provider_multiple=2.2)
        path_rows.append((name, model, dlc2, dlc22, liq))
        out.append(f"  {name}: model NAV {model:>11,.2f} | DLC(2x) "
                   f"{dlc2:>11,.2f} | DLC(2.2x) {dlc22:>11,.2f} | "
                   f"perp LIQ {liq:>11,.2f}")
    out.append("  Reading: the DLC(2x) matches the model inside the covered "
               "range and survives the +50% day (S2) that liquidates the "
               "perp. On the crash path (S4) the DLC(2x) ends at US$ "
               "164,137 vs the model US$ 233,437 -- two separate effects: "
               "(a) the week-1 cap (price fell below US$ 45,000, so the "
               "vault kept only the 3 BTC locked) costs ~US$ 9,930 "
               "(DLC(2.2x), which never caps, ends at US$ 174,067); "
               "(b) the weekly re-anchoring compounds less than the daily "
               "model (US$ 174,067 vs US$ 233,437 -- the weekly leg "
               "captures ~75% of the daily model's crash gain). On S5 the "
               "weekly DLC dies (no re-anchor inside the week) while the "
               "daily model survives at US$ 14,400. On the sideways path "
               "(S3) the same weekly tenor helps: DLC US$ 88,364 vs model "
               "US$ 82,110 -- fewer re-anchorings, less decay. Tenor is a "
               "trade-off, not a free win.")
    out.append("\nB2. TENOR SENSITIVITY (no premium, no fees, C_p = 2.2x so "
               "no cap binds)")
    for name, prices in (("S3 sideways +-10%, 10d", sideways_prices(10)),
                         ("S4 -10%/day x10", fall_prices(10))):
        model = run_model_path(prices)
        line = f"  {name}: model {model:>11,.2f} |"
        for tenor in (1, 3, 7):
            nav_t, _ = run_dlc_path(prices, provider_multiple=2.2,
                                    tenor_days=tenor)
            line += f" tenor {tenor}d {nav_t:>11,.2f} |"
        out.append(line)
    out.append("  Reading: tenor 1d reproduces the model exactly (asserted "
               "above). Shorter tenors compound more on directional moves "
               "and decay more sideways; longer tenors do the opposite. "
               "Each roll pays a premium + on-chain fee, so the tenor also "
               "sets the roll-cost frequency (section C).")

    # ---- C. Premium cost ----
    out.append("\nC. PREMIUM COST (annual drag, % of NAV)")
    out.append("  Premium is charged on the provider's locked collateral "
               "(SATD precedent: 1-8% APY, default 3%). Annual cost as % "
               "of NAV = rate * C_p / V (V = 1 BTC). On-chain fees: "
               "US$ 10/roll x 52 = US$ 520/yr = 0.58%/yr of a US$ 90,000 NAV.")
    out.append("  rate APY | C_p=2 (cost %NAV/yr) | C_p=4 | C_p=6.44 | "
               "incl. on-chain, C_p=2")
    premium_rows = []
    for rate in (0.01, 0.03, 0.08):
        costs = [rate * cp for cp in (2.0, 4.0, 6.44)]
        premium_rows.append((rate, costs))
        out.append(f"  {rate:>8.0%} | {costs[0]:>20.2%} | {costs[1]:>5.2%} | "
                   f"{costs[2]:>6.2%} | {costs[0] + 520.0 / NAV0:>19.2%}")
    # Breakeven vs the out-of-box package: execution -1.55%/yr, funding
    # +11.2%/yr (2026 run-rate) -> net +9.65%/yr before decay. DLC net =
    # -(rate * 2) - 0.58%. Set equal: rate = -(9.65% + 0.58%) / 2.
    pkg_net = -0.0155 + 0.112
    breakeven = -(pkg_net + 520.0 / NAV0) / 2.0
    out.append(f"  Package S10 net (exec -1.55% + funding +11.2% 2026) = "
               f"{pkg_net:+.2%}/yr before decay. DLC net = -(rate x 2) - "
               f"0.58%. Breakeven premium rate = {breakeven:+.2%} APY on "
               f"collateral (negative = the provider would have to PAY "
               f"the vault 5.1%/yr for the DLC to match the package on "
               f"carry). At 3% premium the DLC costs -6.58%/yr; in a "
               f"negative-funding year (funding -5%/yr on notional, "
               f"package net -6.55%/yr) the DLC at 3% is a wash.")

    # ---- D. Provider Monte Carlo ----
    out.append("\nD. PROVIDER MONTE CARLO (locks 2 BTC = US$ 180,000, 1 week)")
    out.append("  BTC lognormal, annual vol 50%. Weekly payoff = "
               "(3 - vault_BTC(P)) * P; return vs just holding 2 BTC.")
    rng = random.Random(42)
    n = 200_000
    vol = 0.50
    tenor = 7.0 / 365.0
    mc_rows = []
    for drift in (-0.20, 0.0, 0.50):
        mu = drift - 0.5 * vol * vol
        rets = []
        cap_binds = 0
        for _ in range(n):
            z = rng.gauss(0.0, 1.0)
            p = P0 * math.exp(mu * tenor + vol * math.sqrt(tenor) * z)
            if p < 45_000.0:
                cap_binds += 1
            payoff = (3.0 - dlc_vault_btc(p, P0, 1.0, 2.0)) * p
            rets.append(payoff / 180_000.0 - 1.0)
        rets.sort()
        mean = sum(rets) / n
        median = rets[n // 2]
        p5 = rets[int(0.05 * n)]
        p95 = rets[int(0.95 * n)]
        p_loss50 = sum(1 for r in rets if r < -0.50) / n
        mc_rows.append((drift, mean, median, p5, p95, p_loss50,
                        cap_binds / n))
        out.append(f"  drift {drift:>+5.0%}/yr: mean {mean:>+7.2%}/wk | "
                   f"median {median:>+7.2%} | P5 {p5:>+7.2%} | P95 "
                   f"{p95:>+7.2%} | P(loss>50%) {p_loss50:.4%} | "
                   f"P(cap binds, P<45k) {cap_binds / n:.4%}")
    out.append("  Reading: the provider's payoff is a 2x leveraged long "
               "(slope 4 in USD). With a +50%/yr BTC drift they expect "
               "~+1.9%/week; with zero drift they expect ~0% -- the "
               "premium is what pays them for the lock-up and the "
               "total-loss tail, not for the expected payoff itself. A "
               "-50% week (cap binds) is a ~0.00x% event at 50% vol.")

    # ---- E. Oracle stress ----
    out.append("\nE. ORACLE STRESS (one attestation, C_p = 2 BTC)")
    cases = [
        ("true 45k, oracle says 90k", 45_000.0, 90_000.0),
        ("true 90k, oracle says 45k", 90_000.0, 45_000.0),
        ("true 135k, oracle says 90k", 135_000.0, 90_000.0),
        ("true 90k, oracle says 135k", 90_000.0, 135_000.0),
    ]
    for label, p_true, p_oracle in cases:
        v_true = dlc_vault_btc(p_true, P0, 1.0, 2.0)
        v_paid = dlc_vault_btc(p_oracle, P0, 1.0, 2.0)
        loss_btc = v_true - v_paid  # >0: vault loses; <0: provider loses
        loss_usd = loss_btc * p_true
        who = "vault loses" if loss_btc > 0 else "provider loses"
        out.append(f"  {label}: vault should get {v_true:.4f} BTC, gets "
                   f"{v_paid:.4f} BTC -> {who} {abs(loss_btc):.4f} BTC "
                   f"(US$ {abs(loss_usd):,.2f} at the true price)")
    out.append("  Reading: a wrong attestation moves the full hedge gain "
               "from one side to the other -- the oracle is a total-loss "
               "vector for whoever it rules against. If the oracle does "
               "not attest at all, the refund path returns the funds "
               "(SATD: maturity + 48h) and the vault is unhedged until a "
               "new DLC is set up.")

    # ---- F. Roll-failure stress ----
    out.append("\nF. ROLL-FAILURE STRESS (no provider at the day-7 roll)")
    prices_s3 = sideways_prices(10)
    # Hedged: roll at day 7 as usual. Unhedged: from day 7 the vault just
    # holds its BTC (NAV tracks the price 1:1).
    nav_hedged, _ = run_dlc_path(prices_s3, provider_multiple=2.0)
    nav7, _ = run_dlc_path(prices_s3[:8], provider_multiple=2.0)
    btc7 = nav7 / prices_s3[7]
    nav_unhedged = btc7 * prices_s3[10]
    out.append(f"  Sideways path: NAV at day 7 = US$ {nav7:,.2f} "
               f"({btc7:.4f} BTC). Hedged to day 10: US$ {nav_hedged:,.2f}. "
               f"Unhedged to day 10 (BTC ends at 90k): US$ "
               f"{nav_unhedged:,.2f} -- gap US$ "
               f"{nav_hedged - nav_unhedged:,.2f}.")
    # Falling path: -10%/day, roll fails at day 7, BTC keeps falling 3 days.
    prices_fall = fall_prices(10)
    nav7f, _ = run_dlc_path(prices_fall[:8], provider_multiple=2.0)
    btc7f = nav7f / prices_fall[7]
    nav_unhedged_f = btc7f * prices_fall[10]
    nav_hedged_f, _ = run_dlc_path(prices_fall, provider_multiple=2.0)
    out.append(f"  Crash path: NAV at day 7 (capped) = US$ {nav7f:,.2f} "
               f"({btc7f:.4f} BTC). Hedged to day 10: US$ {nav_hedged_f:,.2f}. "
               f"Unhedged to day 10: US$ {nav_unhedged_f:,.2f} -- the "
               f"unhedged vault LOSES US$ {nav7f - nav_unhedged_f:,.2f} "
               f"exactly when the token should gain.")
    out.append("  Reading: a failed roll leaves the vault long BTC (+1x) "
               "instead of inverse (-1x) until a new provider is found. "
               "The cost is the missed hedge, and it lands in the worst "
               "week to be unhedged -- a crash week.")

    # ---- Write CSV + print ----
    with open(RESULTS_PATH, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "model_nav_usd", "dlc_nav_cp2_usd",
                    "dlc_nav_cp2.2_usd", "perp_liq_nav_usd"])
        for name, model, dlc2, dlc22, liq in path_rows:
            w.writerow([name, f"{model:.2f}", f"{dlc2:.2f}",
                        f"{dlc22:.2f}", f"{liq:.2f}"])
        w.writerow([])
        w.writerow(["provider_collateral_btc", "total_locked_btc",
                    "p_min_usd", "p_min_move", "max_redemption_btc"])
        for cp, total, pm, move, mx in coverage:
            w.writerow([cp, f"{total:.2f}", f"{pm:.2f}", f"{move:.4f}",
                        f"{mx:.2f}"])
        w.writerow([])
        w.writerow(["premium_apy", "cost_pct_nav_cp2",
                    "cost_pct_nav_cp4", "cost_pct_nav_cp6.44"])
        for rate, costs in premium_rows:
            w.writerow([rate] + [f"{c:.4f}" for c in costs])
        w.writerow([])
        w.writerow(["drift_annual", "provider_mean_wk", "provider_median_wk",
                    "provider_p5_wk", "provider_p95_wk",
                    "p_loss_gt_50pct", "p_cap_binds"])
        for row in mc_rows:
            w.writerow([row[0]] + [f"{v:.4f}" for v in row[1:]])
    print("\n".join(out))
    print(f"\nWrote {RESULTS_PATH}")


if __name__ == "__main__":
    main()
