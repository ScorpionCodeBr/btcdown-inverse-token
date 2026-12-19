#!/usr/bin/env python3
"""
Tese T18 — Rebalanceamento por SINAL em vez de por calendario ou desvio.
Signal-based rebalancing instead of calendar or deviation rebalancing.

Pure Python, stdlib only. Standalone: imports nothing from simulate.py,
but reuses its conventions (NAV0 = US$ 90,000, DOWN0 = US$ 100,
BTC P0 = US$ 90,000, supply 900 DOWN for 1 deposited BTC).

THE THESIS
----------
Today the vault rebalances on a schedule (daily, or hourly in high
volatility) and Tese 3 adds a deviation trigger (rebalance when the price
moves 5% from the reference). Both pay the settlement cost on a clock or
on a level. T18 asks: what if the vault only rebalances when a simple,
transparent signal says a big move is likely or in progress — and stays
still on quiet days?

The signal (nothing black-box, all computable from daily closes):
    m7(d)  = P_d / P_{d-7} - 1        7-day momentum
    FIRE if |m7(d)| >= 5%             a trend is running, either way
    BACKSTOP: fire if >= 14 days since the last rebalance
              (the vault never goes more than 14 days without re-anchoring)

Variants measured alongside the primary signal:
    T18-S (strict):  |m7| >= 10%, backstop 14 days  (fewer fires, more lag)
    T18-V (vol):     primary + v7 >= 4%/day, where v7 is the population
                     standard deviation of the last 7 daily returns
                     (rebalance when the volatility regime turns loud)
    T18-B30:         primary with a 30-day backstop (cheaper, riskier)

Why momentum instead of deviation (Tese 3)? A deviation trigger is a
LEVEL rule: it fires whenever the price is far from the anchor, including
on a pure oscillation that will revert. Momentum is a DIRECTION rule: in
a mean-reverting oscillation the 7-day return stays near zero, so the
signal does NOT fire — the vault rides the linear formula and, if the
price returns to the anchor, pays no decay at all. In a trend, momentum
grows and the signal fires, locking in the daily-compounding that makes
the token gain in a crash and protecting the anchor before the next leg.

THE ENGINE
----------
Between rebalances the NAV follows the project's formula, identical for
the wBTC 2x design and the USDC 1x design (Tese 11):
    NAV(P) = NAV_anchor * (2 - P / P_anchor)
A rebalance resets the anchor to the current price and pays one
settlement: 0.03% of the NAV at the start of the day (USDC 1x, Hyperliquid
maker 0.015%/side — the package of RELATORIO_VIABILIDADE.md section 10),
or 0.06% (wBTC 2x). Funding is ZERO in every run here: the point is to
isolate the signal, not to re-price funding. Liquidation: within one
period (between anchors) a rise of +50% from the anchor liquidates the
2x short (wBTC design, C1) and +100% liquidates the 1x short (USDC
design). Checked on daily closes only — intraday moves between closes
are unmodelled, exactly as in simulate.py.

COMPARISON BASELINE
-------------------
The USDC weekly package: one maker settlement a week, 0.03% each,
(1 - 0.0003)**52 - 1 = -1.55%/year of execution cost only. T18 is
compared against that number, and against daily and weekly fixed
rebalancing, on the same paths.

PATHS (all deterministic toy paths, NOT real BTC history — see Limits)
----------------------------------------------------------------------
  T18-A  scenario 3:  +/-10% sideways, 10 days
  T18-B  scenario 18: +/-2% sideways, 30 days (realistic volatility)
  T18-C  scenario 23: +/-5% sideways, 30 days
  T18-D  scenario 4:  BTC -10%/day for 10 days (crash trend)
  T18-E  whipsaw spike: flat 6 days, +8% on day 7, -7.41% on day 8
         (back to 90,000), flat to day 14
  T18-F  lag build: flat 6 days, +3%/day on days 7-11, flat to day 14
         (slow rally — how late does the signal fire?)
  T18-G  ambush: flat 6 days, +45% on day 7, flat to day 14
         (single-day jump — can a backward-looking signal prevent it?)
  T18-H  stylized year: 365 days, seeded random walk, daily returns
         ~ N(0, 2%), seed 20261211 (reproducible, still a toy)
  T18-I  stylized year with regimes: 120 days sideways (seeded, sigma 2%),
         30 days crash (-3%/day + noise), 120 days sideways,
         30 days rally (+3%/day + noise), 65 days sideways; seed 20261212

LIMITS (read before quoting any number)
----------------------------------------
- Every path is a toy: hand-built alternations or a seeded Gaussian walk.
  No real BTC history was used (that is finding M9 of the adversarial
  review, still open). A threshold that looks good here proves nothing
  about real markets.
- The 5% / 10% thresholds were chosen a priori, NOT fitted by grid
  search. The variants exist to show the threshold matters, not to pick
  a winner after seeing the results.
- The liquidation check uses daily closes only; a +50% intraday spike
  that closes lower is invisible here.
- Funding is zero in all runs; the 2026 funding rate (~+0.03%/day of
  NAV at 2x, 20.1% of hours negative) is a separate leg, not in these
  numbers.
- Execution is assumed instant at the close (no async gap, no failed
  maker fill — the M4 fallback is not in this model).
"""

import math
import os
import random
import statistics

RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t18_sinal.csv")

P0 = 90_000.0
NAV0 = 90_000.0
SUPPLY = 900.0          # 1 deposited BTC generates 900 DOWN at US$ 100 each
DOWN0 = NAV0 / SUPPLY  # US$ 100

MAKER_USDC = 0.0003     # 0.03% of NAV per settlement (1x notional, maker)
MAKER_WBTC = 0.0006     # 0.06% of NAV per settlement (2x notional, maker)

LIQ_WBTC = 0.50         # +50% rise in one period liquidates the 2x short
LIQ_USDC = 1.00         # +100% rise in one period liquidates the 1x short


# ---------------------------------------------------------------- paths

def path_sideways(amp, days):
    """Alternates +amp / -amp/(1+amp), returning to P0 every 2 days."""
    prices = [P0]
    for _ in range(days // 2):
        prices.append(prices[-1] * (1.0 + amp))
        prices.append(prices[-1] / (1.0 + amp))
    return prices[:days + 1]


def path_trend(daily_ret, days):
    prices = [P0]
    for _ in range(days):
        prices.append(prices[-1] * (1.0 + daily_ret))
    return prices


def path_spike():
    """T18-E: flat 6 days, +8% day 7, back to P0 day 8, flat to day 14."""
    prices = [P0] * 7
    prices.append(P0 * 1.08)
    prices.append(P0)
    prices += [P0] * 6
    return prices


def path_lag_build():
    """T18-F: flat 6 days, +3%/day days 7-11, flat to day 14."""
    prices = [P0] * 7
    for _ in range(5):
        prices.append(prices[-1] * 1.03)
    prices += [prices[-1]] * 3
    return prices


def path_ambush():
    """T18-G: flat 6 days, +45% day 7, flat to day 14."""
    prices = [P0] * 7
    prices.append(P0 * 1.45)
    prices += [P0 * 1.45] * 6
    return prices


def path_year_random(seed=20261211, sigma=0.02, days=365):
    """T18-H: seeded Gaussian random walk, zero drift. Reproducible toy."""
    rng = random.Random(seed)
    prices = [P0]
    for _ in range(days):
        prices.append(prices[-1] * (1.0 + rng.gauss(0.0, sigma)))
    return prices


def path_year_regimes(seed=20261212, sigma=0.02):
    """T18-I: 120d sideways, 30d crash -3%/day, 120d sideways,
    30d rally +3%/day, 65d sideways; seeded noise on every day."""
    rng = random.Random(seed)
    prices = [P0]
    plan = ([0.0] * 120 + [-0.03] * 30 + [0.0] * 120
            + [0.03] * 30 + [0.0] * 65)
    for drift in plan:
        prices.append(prices[-1] * (1.0 + drift + rng.gauss(0.0, sigma)))
    return prices


# ------------------------------------------------------- rebalance rules

def days_daily(prices):
    return set(range(1, len(prices)))


def days_weekly(prices):
    return set(range(7, len(prices), 7))


def days_none(prices):
    return set()


def days_signal(prices, mom_threshold=0.05, backstop=14, vol_threshold=None):
    """T18 signal: fire on |7-day momentum| >= threshold, or on the
    volatility trigger, or when the backstop (days since last rebalance)
    is reached. Returns the set of rebalance days."""
    days = set()
    last = 0
    for d in range(1, len(prices)):
        fire = False
        if d >= 7:
            m7 = prices[d] / prices[d - 7] - 1.0
            if abs(m7) >= mom_threshold:
                fire = True
        if vol_threshold is not None and d >= 7:
            rets = [prices[i] / prices[i - 1] - 1.0
                    for i in range(d - 6, d + 1)]
            if statistics.pstdev(rets) >= vol_threshold:
                fire = True
        if d - last >= backstop:
            fire = True
        if fire:
            days.add(d)
            last = d
    return days


# ---------------------------------------------------------------- engine

def run(prices, rebalance_days, cost_frac=MAKER_USDC,
        liq_boundary=LIQ_WBTC):
    """Runs one price path under one rebalance rule.

    Returns a dict with the NAV series, final NAV, number of
    rebalances, total execution cost paid (US$), and liquidation info.
    The NAV between rebalances follows NAV_anchor * (2 - P/P_anchor);
    a rebalance resets the anchor and pays cost_frac of the NAV at the
    START of the day (same convention as simulate.py). If the price
    rises liq_boundary above the anchor at any close, the short is
    liquidated and the NAV is zero from that day on, terminal.
    liq_boundary=None disables the liquidation check (gross model).
    """
    nav = NAV0
    anchor_price = prices[0]
    anchor_nav = NAV0
    max_since_anchor = prices[0]
    nav_series = [NAV0]
    n_reb = 0
    total_cost = 0.0
    liquidated = False
    liquidated_day = None
    for day in range(1, len(prices)):
        nav_start = nav
        price = prices[day]
        max_since_anchor = max(max_since_anchor, price)
        if (liq_boundary is not None
                and max_since_anchor / anchor_price >= 1.0 + liq_boundary):
            liquidated = True
            liquidated_day = day
            nav = 0.0
            nav_series.append(0.0)
            # Terminal: every later day stays zero.
            nav_series.extend([0.0] * (len(prices) - day - 1))
            break
        nav = max(0.0, anchor_nav * (2.0 - price / anchor_price))
        if day in rebalance_days:
            cost = cost_frac * nav_start
            total_cost += cost
            nav = max(0.0, nav - cost)
            n_reb += 1
            anchor_price = price
            anchor_nav = nav
            max_since_anchor = price
        nav_series.append(nav)
    return {
        "nav_series": nav_series,
        "final_nav": nav_series[-1],
        "n_reb": n_reb,
        "total_cost_usd": total_cost,
        "liquidated": liquidated,
        "liquidated_day": liquidated_day,
        "rebalance_days": sorted(rebalance_days),
    }


def tracking_error(nav_series, ref_series):
    """Peak and final tracking error vs the reference (daily) series,
    in percent of the reference NAV. Only over days where both are alive."""
    diffs = []
    for a, b in zip(nav_series, ref_series, strict=True):
        if b > 0:
            diffs.append((a - b) / b)
    if not diffs:
        return None, None
    peak = max(abs(x) for x in diffs) * 100.0
    final = diffs[-1] * 100.0
    return peak, final


def whipsaws(prices, rebalance_days):
    """A signal rebalance is 'whipsawed' if the 7-day move that
    triggered it has (almost) fully reversed 3 days later: the price
    3 days after the rebalance is back within +/-2% of the price 7 days
    before the rebalance. The rebalance then locked in decay and paid
    a settlement for a move that did not persist. Fires in the last
    3 days of a path cannot be evaluated (no forward prices) and are
    not counted. Returns (count, days)."""
    hit = []
    for d in rebalance_days:
        if d >= 7 and d + 3 < len(prices):
            if abs(prices[d + 3] / prices[d - 7] - 1.0) <= 0.02:
                hit.append(d)
    return len(hit), hit


def annualized_drag(cost_frac, n_reb, days):
    """Annualized execution drag of n_reb settlements in `days` days,
    extrapolated to a year at the same rate."""
    if days <= 0:
        return 0.0
    per_year = n_reb * 365.0 / days
    return ((1.0 - cost_frac) ** per_year - 1.0) * 100.0


# ------------------------------------------------------------------ main

SCHEMES = [
    ("daily", lambda p: days_daily(p)),
    ("weekly", lambda p: days_weekly(p)),
    ("T18 (mom 5%, backstop 14d)",
     lambda p: days_signal(p, mom_threshold=0.05, backstop=14)),
    ("T18-S (mom 10%, backstop 14d)",
     lambda p: days_signal(p, mom_threshold=0.10, backstop=14)),
    ("T18-V (mom 5% + vol 4%, backstop 14d)",
     lambda p: days_signal(p, mom_threshold=0.05, backstop=14,
                           vol_threshold=0.04)),
    ("T18-B30 (mom 5%, backstop 30d)",
     lambda p: days_signal(p, mom_threshold=0.05, backstop=30)),
    ("none", lambda p: days_none(p)),
]


def report(name, prices, cost_frac=MAKER_USDC, liq_boundary=LIQ_WBTC):
    print(f"\n== {name} ==  ({len(prices) - 1} days, "
          f"BTC {(prices[-1] / prices[0] - 1) * 100:+.2f}%)")
    results = {}
    for label, rule in SCHEMES:
        days = rule(prices)
        results[label] = run(prices, days, cost_frac, liq_boundary)
    daily = results["daily"]
    print(f"{'scheme':<38} {'rebal':>5} {'cost US$':>9} "
          f"{'final NAV':>11} {'NAV chg':>8} {'peak track err':>14} "
          f"{'final track err':>15} {'LIQ':>4}")
    for label, r in results.items():
        peak, final = tracking_error(r["nav_series"], daily["nav_series"])
        peak_s = f"{peak:+.2f}%" if peak is not None else "  --  "
        final_s = f"{final:+.2f}%" if final is not None else "  --  "
        liq = f"day {r['liquidated_day']}" if r["liquidated"] else "no"
        print(f"{label:<38} {r['n_reb']:>5} {r['total_cost_usd']:>9,.2f} "
              f"{r['final_nav']:>11,.2f} "
              f"{(r['final_nav'] / NAV0 - 1) * 100:>+7.2f}% "
              f"{peak_s:>14} {final_s:>15} {liq:>4}")
    # Whipsaw count for the signal schemes (USDC cost basis shown).
    for label in ("T18 (mom 5%, backstop 14d)",
                  "T18-S (mom 10%, backstop 14d)",
                  "T18-V (mom 5% + vol 4%, backstop 14d)",
                  "T18-B30 (mom 5%, backstop 30d)"):
        r = results[label]
        n, hit = whipsaws(prices, r["rebalance_days"])
        print(f"  whipsawed rebalances, {label}: {n} of {r['n_reb']} "
              f"(days {hit if hit else 'none'})")
    return results


def main():
    paths = [
        ("T18-A — sideways +/-10%, 10 days (scenario 3)",
         path_sideways(0.10, 10)),
        ("T18-B — sideways +/-2%, 30 days (scenario 18)",
         path_sideways(0.02, 30)),
        ("T18-C — sideways +/-5%, 30 days (scenario 23)",
         path_sideways(0.05, 30)),
        ("T18-D — BTC -10%/day, 10 days (scenario 4, crash)",
         path_trend(-0.10, 10)),
        ("T18-E — whipsaw spike: flat, +8% day 7, back day 8, flat",
         path_spike()),
        ("T18-F — lag build: flat, +3%/day days 7-11, flat",
         path_lag_build()),
        ("T18-G — ambush: flat, +45% day 7, flat",
         path_ambush()),
        ("T18-H — stylized year, seeded random walk sigma 2%/day",
         path_year_random()),
        ("T18-I — stylized year with regimes (crash + rally)",
         path_year_regimes()),
    ]

    all_results = {}
    for name, prices in paths:
        all_results[name] = report(name, prices)

    # --- save summary CSV (read back by simulate.py scenario 30) ---
    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        f.write("path,days,btc_change_pct,daily_nav_usd,weekly_nav_usd,"
                "weekly_reb,t18_nav_usd,t18_reb,t18_drag_pct_yr,"
                "t18s_nav_usd,t18s_reb,t18s_drag_pct_yr,none_nav_usd\n")
        for name, prices in paths:
            days = len(prices) - 1
            res = all_results[name]
            t18 = res["T18 (mom 5%, backstop 14d)"]
            t18s = res["T18-S (mom 10%, backstop 14d)"]
            f.write(f'"{name.split(" ")[0]}",{days},'
                    f"{(prices[-1] / prices[0] - 1) * 100:.2f},"
                    f"{res['daily']['final_nav']:.2f},"
                    f"{res['weekly']['final_nav']:.2f},"
                    f"{res['weekly']['n_reb']},"
                    f"{t18['final_nav']:.2f},{t18['n_reb']},"
                    f"{annualized_drag(MAKER_USDC, t18['n_reb'], days):.2f},"
                    f"{t18s['final_nav']:.2f},{t18s['n_reb']},"
                    f"{annualized_drag(MAKER_USDC, t18s['n_reb'], days):.2f},"
                    f"{res['none']['final_nav']:.2f}\n")
    print(f"\nSaved {RESULTS_PATH}")

    # --- Annualized execution drag, USDC maker 0.03%/settlement ---
    # Baseline: weekly = 52 settlements/year -> -1.55%/year.
    print("\n== Annualized execution drag (USDC package, maker 0.03%/settlement) ==")
    print(f"weekly baseline: (1 - 0.0003)**52 - 1 = "
          f"{((1 - MAKER_USDC) ** 52 - 1) * 100:+.2f}%/year")
    for name, prices in paths:
        days = len(prices) - 1
        print(f"\n{name}:")
        for label, rule in SCHEMES:
            if label in ("daily", "none"):
                continue
            r = run(prices, rule(prices), MAKER_USDC, LIQ_WBTC)
            drag = annualized_drag(MAKER_USDC, r["n_reb"], days)
            print(f"  {label:<38} {r['n_reb']:>4} rebalances in {days} days"
                  f" -> {drag:+.2f}%/year "
                  f"(wBTC 2x maker: "
                  f"{annualized_drag(MAKER_WBTC, r['n_reb'], days):+.2f}%/year)")

    # --- Lag: first signal rebalance on the trend paths ---
    print("\n== Lag: first signal rebalance on the trend paths ==")
    for name, prices, trend_start in [
            ("T18-D (crash -10%/day)", path_trend(-0.10, 10), 1),
            ("T18-F (slow rally +3%/day from day 7)", path_lag_build(), 7)]:
        sig_days = sorted(days_signal(prices, mom_threshold=0.05,
                                      backstop=14))
        first = sig_days[0] if sig_days else None
        print(f"{name}: first T18 rebalance on day {first} "
              f"({first - trend_start} days after the trend started)")
        if first is not None:
            daily = run(prices, days_daily(prices), MAKER_USDC, LIQ_WBTC)
            sig = run(prices, set(sig_days), MAKER_USDC, LIQ_WBTC)
            print(f"  NAV on that day: signal US$ "
                  f"{sig['nav_series'][first]:,.2f} vs daily US$ "
                  f"{daily['nav_series'][first]:,.2f} "
                  f"({(sig['nav_series'][first] / daily['nav_series'][first] - 1) * 100:+.2f}%)")

    print("\nReference example check (daily scheme, zero cost, "
          "no liquidation — gross model):")
    r1 = run([P0, 45_000.0], days_daily([P0, 45_000.0]), 0.0, None)
    r2 = run([P0, 135_000.0], days_daily([P0, 135_000.0]), 0.0, None)
    r6 = run([P0, 180_000.0], days_none([P0, 180_000.0]), 0.0, None)
    print(f"  -50% day: NAV US$ {r1['final_nav']:,.2f} (expect 135,000)")
    print(f"  +50% day: NAV US$ {r2['final_nav']:,.2f} (expect 45,000)")
    print(f"  +100% day, no rebalance: NAV US$ {r6['final_nav']:,.2f} "
          f"(expect 0)")
    assert abs(r1["final_nav"] - 135_000.0) < 0.01
    assert abs(r2["final_nav"] - 45_000.0) < 0.01
    assert r6["final_nav"] == 0.0

    # Signal sanity checks (must hold by construction of the paths).
    b = path_sideways(0.02, 30)
    sig_b = days_signal(b, mom_threshold=0.05, backstop=14)
    assert sig_b == {14, 28}, f"T18-B signal days: {sorted(sig_b)}"
    e = path_spike()
    sig_e = days_signal(e, mom_threshold=0.05, backstop=14)
    assert 7 in sig_e, f"T18-E signal must fire on day 7: {sorted(sig_e)}"
    g = path_ambush()
    sig_g = days_signal(g, mom_threshold=0.05, backstop=14)
    assert 7 in sig_g, f"T18-G signal must fire on day 7: {sorted(sig_g)}"
    # Ambush: the +45% jump leaves NAV 49,500 under every scheme that
    # rebalances daily or by signal — the signal cannot prevent a
    # single-day jump, it only reacts to it.
    amb_daily = run(g, days_daily(g), 0.0, LIQ_WBTC)
    amb_sig = run(g, set(sig_g), 0.0, LIQ_WBTC)
    assert abs(amb_daily["nav_series"][7] - 49_500.0) < 0.01
    assert abs(amb_sig["nav_series"][7] - 49_500.0) < 0.01
    print("Signal sanity checks: OK (T18-B fires only on backstop days "
          "14/28; T18-E and T18-G fire on day 7; ambush NAV 49,500 under "
          "both daily and signal)")


if __name__ == "__main__":
    main()
