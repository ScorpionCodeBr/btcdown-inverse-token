#!/usr/bin/env python3
"""
T17 — monthly -1x target for BTCDOWN Inverse (DOWN).
Radical thesis, local only. Pure Python, stdlib only. Not investment advice.

The idea: instead of rebalancing every day (or every week) to target -1x the
DAILY return of BTC, the token targets -1x the MONTHLY return: it rebalances
only once a month (30 days), or when the price moves more than a wide band
(20%) from the month's reference. Execution costs collapse because the short
is almost never closed and reopened — but the tracking error grows: mid-month
the token is no longer -1x the day.

Model (between rebalances, same formula as the main simulation):
    NAV(P) = NAV0 * (2 - P / P0)          (2x short, wBTC collateral)
    NAV(P) = NAV0 * (2 - P / P0)          (1x short, USDC collateral — identical,
                                           Tese 11: only the liquidation boundary
                                           and the costs change)
    DOWN_price = NAV / supply
    redemption_in_BTC = NAV / P

Effective daily leverage mid-month (the tracking error, derived from the
formula, not assumed): with r = P / P0 the month-to-date price ratio, one
more day with BTC return d moves the NAV by -r / (2 - r) * d. So the holder's
daily sensitivity is lambda = -r / (2 - r), not -1x:
    r = 0.50 (BTC -50% month-to-date) -> lambda = -0.33x
    r = 0.86 (BTC -14.3%)              -> lambda = -0.75x  (band edge)
    r = 1.00 (month start)             -> lambda = -1.00x
    r = 1.11 (BTC +11.1%)              -> lambda = -1.25x  (band edge)
    r = 1.20 (BTC +20%)                -> lambda = -1.50x
    r = 1.40 (BTC +40%)                -> lambda = -2.33x
    r = 1.50 (BTC +50%)                -> NAV zero (2x short liquidated)

Costs (same convention as simulation/simulate.py): one full settlement
(close + reopen) costs notional * (2 * fee_bps + 2 * impact_bps) / 10000,
i.e. 0.18% of the NAV at Hyperliquid taker (0.045%/side, 2x short) and
0.06% at maker (0.015%/side) — half that with a 1x short. Borrow accrues
DAILY on the open notional (it is time-based, so monthly rebalancing does
NOT save it); funding accrues daily too (2026 rate +1.53 bps/day on the
notional ~= 5.6%/year, per the M2 correction). Mint/redeem flow is NOT
modelled: the cost saving below assumes operations are also batched monthly
(Tese 12) — with daily flow the vault would settle on every operation and
T17 would save nothing (see the doc's honest limits).

Conventions (same as simulate.py): NAV0 = US$ 90,000, DOWN0 = US$ 100,
BTC P0 = US$ 90,000, supply 900 DOWN per 1 deposited BTC. Price paths reuse
scenarios 3, 18, 23 and 24 of simulate.py. Reference example must match:
BTC 90,000 -> 45,000 (-50%): NAV 135,000, DOWN 150, redemption 3 BTC.
"""

import os

P0 = 90_000.0
NAV0 = 90_000.0
SUPPLY = 900.0
DOWN0 = NAV0 / SUPPLY  # US$ 100

RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t17_mensal.csv")

# Effective daily leverage is "the promised -1x" while it stays in this band.
LEV_LO, LEV_HI = -0.75, -1.25


def eff_leverage(r):
    """Effective daily leverage at month-to-date price ratio r = P / P0.

    NAV(P) = NAV0 * (2 - r); a further daily BTC return d moves the NAV by
    -r / (2 - r) * d. Returns None at r >= 2 (NAV zero).
    """
    if r >= 2.0:
        return None
    return -r / (2.0 - r)


def settle_cost_usd(nav_period_start, short_multiple, fee_bps_per_side,
                    impact_bps=0.0):
    """Cost of one full settlement (close + reopen) on the period's notional.

    Same convention as simulate.py's daily_settlement_cost_usd: the notional
    is short_multiple * NAV at the start of the period, and each of the two
    trades pays the position fee (and impact) per side.
    """
    notional = short_multiple * nav_period_start
    return notional * (2.0 * fee_bps_per_side + 2.0 * impact_bps) / 10_000.0


def annualised(cost_frac_per_event, events_per_year):
    """Compounded annual drag of a cost charged cost_frac_per_event, that
    many times a year. (1 - c) ** n - 1."""
    return (1.0 - cost_frac_per_event) ** events_per_year - 1.0


def run_monthly(name, prices, period_days=30, short_multiple=2.0,
                collateral_beta=1.0, fee_bps_per_side=1.5, impact_bps=0.0,
                borrow_bps_per_day=0.0, funding_bps_per_day=0.0, band=None,
                verbose=False):
    """Runs one 30-day (or banded) monthly-target series.

    ``short_multiple`` is the short notional as a multiple of the NAV and
    ``collateral_beta`` is the collateral's BTC exposure (+1 for wBTC, 0 for
    USDC). The NAV factor is 1 + (beta - s) * (P/P0 - 1): with wBTC and a
    2x short it is 2 - P/P0, and with USDC and a 1x short it is the SAME
    2 - P/P0 (Tese 11) — a 1x short on wBTC collateral would be flat
    (net exposure 0), not inverse, so the two designs must not be confused.
    The liquidation boundary is 1/short_multiple from the period reference
    (+50% at 2x, +100% at 1x).

    Returns a dict with the final numbers and the daily rows. Rows are
    (day, price, nav_gross, nav_net, nav_daily, liq_nav_daily, liq_nav,
    eff_lev, settlements). ``nav_gross`` is the monthly-target model with
    free settlement (like the mock); ``nav_net`` pays borrow, funding and
    the settlement cost; ``nav_daily`` is the same price path with DAILY
    rebalancing (the current product, gross); ``liq_nav_daily`` is the daily
    track with the per-day liquidation boundary; ``liq_nav`` is the monthly
    track with the per-period boundary. The gross track keeps following the
    formula past the boundary (the model's number only, like scenarios
    20-22 of simulate.py); the LIQ track is zero from the liquidation day
    on, terminal.
    """
    boundary = 1.0 / short_multiple
    k = collateral_beta - short_multiple  # net exposure: -1x in both designs
    g_ps_nav, g_ps_price = NAV0, prices[0]
    n_ps_nav, n_ps_price = NAV0, prices[0]
    cum_funding = 0.0
    cum_borrow = 0.0
    cum_settle = 0.0
    settlements = 0
    liquidated = False
    liq_day = None
    days_outside = 0
    max_lev = 1.0
    d_nav = NAV0
    d_liq = NAV0
    d_liquidated = False
    rows = [(0, prices[0], NAV0, NAV0, NAV0, NAV0, NAV0, -1.0, 0)]
    for day in range(1, len(prices)):
        p_prev, p = prices[day - 1], prices[day]
        # --- daily-rebalanced comparator (current product, gross) ---
        d_factor = 1.0 + k * (p / p_prev - 1.0)
        d_nav = max(0.0, d_nav * d_factor)
        if not d_liquidated:
            if p / p_prev >= 1.0 + boundary:
                d_liquidated = True
                d_liq = 0.0
            else:
                d_liq = max(0.0, d_liq * d_factor)
        # --- monthly track: the gross formula keeps running past the
        # liquidation boundary (the model's number only, like scenarios
        # 20-22 of simulate.py); only the LIQ / net tracks go to zero.
        r = p / g_ps_price
        g_nav = max(0.0, g_ps_nav * (1.0 + k * (r - 1.0)))
        if liquidated:
            rows.append((day, p, g_nav, 0.0, d_nav, d_liq, 0.0, None, settlements))
            continue
        if r >= 1.0 + boundary:
            liquidated = True
            liq_day = day
            rows.append((day, p, g_nav, 0.0, d_nav, d_liq, 0.0, None, settlements))
            continue
        lev = eff_leverage(r)
        if lev is not None:
            if lev < LEV_HI or lev > LEV_LO:
                days_outside += 1
            max_lev = max(max_lev, abs(lev))
        # funding / borrow accrue daily on the FIXED period notional
        cum_funding += funding_bps_per_day / 10_000.0 * short_multiple * n_ps_nav
        cum_borrow += borrow_bps_per_day / 10_000.0 * short_multiple * n_ps_nav
        n_nav = (n_ps_nav * (1.0 + k * (p / n_ps_price - 1.0))
                 + cum_funding - cum_borrow - cum_settle)
        # band trigger: re-anchor as soon as the move from the reference
        # reaches the band (checked at the daily close)
        if band is not None and abs(r - 1.0) >= band:
            cost = settle_cost_usd(n_ps_nav, short_multiple, fee_bps_per_side, impact_bps)
            cum_settle += cost
            n_nav -= cost
            g_ps_nav, g_ps_price = g_nav, p
            n_ps_nav, n_ps_price = n_nav, p
            cum_funding = cum_borrow = cum_settle = 0.0
            settlements += 1
        # period end: settle and re-anchor (unless the band already did)
        elif day % period_days == 0:
            cost = settle_cost_usd(n_ps_nav, short_multiple, fee_bps_per_side, impact_bps)
            cum_settle += cost
            n_nav -= cost
            g_ps_nav, g_ps_price = g_nav, p
            n_ps_nav, n_ps_price = n_nav, p
            cum_funding = cum_borrow = cum_settle = 0.0
            settlements += 1
        rows.append((day, p, g_nav, n_nav, d_nav, d_liq, g_nav, lev, settlements))
    total_funding = sum(
        funding_bps_per_day / 10_000.0 * short_multiple * NAV0
        for _ in range(len(prices) - 1)) if funding_bps_per_day else 0.0
    result = {
        "name": name, "rows": rows, "liquidated": liquidated, "liq_day": liq_day,
        "settlements": settlements, "days_outside": days_outside,
        "max_lev": max_lev, "short_multiple": short_multiple,
        "collateral_beta": collateral_beta,
        "total_funding_usd": total_funding,
    }
    if verbose:
        print_scenario(result)
    return result


def print_scenario(res):
    rows = res["rows"]
    last = rows[-1]
    print(f"\n== {res['name']} ==")
    print(f"Short: {res['short_multiple']:.0f}x the NAV "
          f"({'USDC' if res['collateral_beta'] == 0.0 else 'wBTC'} collateral) — "
          f"liquidation boundary +{100.0 / res['short_multiple']:.0f}% "
          f"from the period reference")
    print(f"{'day':>3} | {'BTC (US$)':>12} | {'NAV monthly':>12} | {'NAV daily':>12} | "
          f"{'LIQ monthly':>12} | {'eff. lev.':>9} | {'settle':>6}")
    print("-" * 88)
    for day, p, g_nav, n_nav, d_nav, d_liq, liq_nav, lev, st in rows:
        lev_s = f"{lev:>9.3f}" if lev is not None else "      ---"
        print(f"{day:>3} | {p:>12,.2f} | {g_nav:>12,.2f} | {d_nav:>12,.2f} | "
              f"{liq_nav:>12,.2f} | {lev_s} | {st:>6}")
    print(f"BTC change: {(last[1] / rows[0][1] - 1) * 100:+.2f}% | "
          f"Monthly-target NAV: {(last[2] / NAV0 - 1) * 100:+.2f}% "
          f"(US$ {last[2]:,.2f}) | Daily-rebalanced NAV: "
          f"{(last[4] / NAV0 - 1) * 100:+.2f}% (US$ {last[4]:,.2f}) | "
          f"LIQ monthly NAV: US$ {last[6]:,.2f}")
    if abs(last[3] - last[2]) > 0.01:
        print(f"NET monthly NAV (after funding/borrow/settlement): "
              f"US$ {last[3]:,.2f} ({(last[3] / NAV0 - 1) * 100:+.2f}%)")
    print(f"Days with effective daily leverage outside [-1.25x, -0.75x]: "
          f"{res['days_outside']} of {len(rows) - 1} | "
          f"max |leverage|: {res['max_lev']:.3f}x | settlements: {res['settlements']}"
          + (f" | LIQUIDATED on day {res['liq_day']}" if res["liquidated"] else ""))


def cost_table():
    """Annualised execution drag by settlement frequency and short size.

    Position fee per settlement (fraction of NAV): short_multiple * 2 *
    fee_bps / 10000. Borrow is time-based: short_multiple * borrow_bps /
    10000 per day, every day the position is open — monthly rebalancing
    does not save it.
    """
    print("\n== Cost table — annualised execution drag (execution only) ==")
    print(f"{'design':<44} | {'per event':>9} | {'events/yr':>9} | {'drag/yr':>8}")
    print("-" * 80)
    cases = [
        # (label, cost per event as a fraction of the NAV, events/year)
        ("Daily full settlement, taker, 2x (current design)", 0.0018, 365),
        ("Daily taker + borrow 2 bps/day, 2x", 0.0022, 365),
        ("Daily full stack (taker+borrow 2bps+impact 2bps), 2x", 0.0030, 365),
        ("Weekly maker, 2x (Tese 3)", 0.0006, 52),
        ("Weekly maker, 1x — USDC package (Tese 11+12)", 0.0003, 52),
        ("MONTHLY maker, 2x (T17)", 0.0006, 12),
        ("MONTHLY taker, 2x (T17)", 0.0018, 12),
        ("MONTHLY maker, 1x — T17 + USDC package", 0.0003, 12),
        ("MONTHLY taker, 1x — T17 + USDC package", 0.0009, 12),
    ]
    out = {}
    for label, frac, n in cases:
        drag = annualised(frac, n)
        out[label] = drag
        print(f"{label:<44} | {frac * 100:>8.3f}% | {n:>9} | {drag * 100:>7.2f}%")
    print("\nBorrow sensitivity (time-based: NOT saved by monthly rebalancing):")
    print(f"{'borrow on notional':<22} | {'drag/day on NAV (2x)':>20} | {'drag/yr (2x)':>12} | {'drag/yr (1x)':>12}")
    print("-" * 80)
    for bps in (0.5, 2.0, 5.0):
        d2 = annualised(2.0 * bps / 10_000.0, 365)
        d1 = annualised(1.0 * bps / 10_000.0, 365)
        print(f"{bps:>5.1f} bps/day{'':<11} | {2.0 * bps / 100:>19.3f}% | {d2 * 100:>11.2f}% | {d1 * 100:>11.2f}%")
    # monthly taker 2x + daily borrow 2 bps/day, combined
    combined = (1.0 + out["MONTHLY taker, 2x (T17)"]) * (1.0 + annualised(2.0 * 2.0 / 10_000.0, 365)) - 1.0
    print(f"\nMonthly taker 2x + borrow 2 bps/day, combined: {combined * 100:.2f}%/year")
    print("Monthly maker 2x + borrow 2 bps/day, combined: "
          f"{((1.0 + out['MONTHLY maker, 2x (T17)']) * (1.0 + annualised(2.0 * 2.0 / 10_000.0, 365)) - 1.0) * 100:.2f}%/year")
    return out, combined


def main():
    results = {}

    # M1 — realistic-volatility sideways, 30 days (scenario 18 path)
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.02)
        prices.append(prices[-1] / 1.02)
    results["M1"] = run_monthly(
        "T17-M1 — sideways +-2% for 30 days (scenario 18 path), monthly target",
        prices)

    # M2 — intermediate-volatility sideways, 30 days (scenario 23 path)
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.05)
        prices.append(prices[-1] / 1.05)
    results["M2"] = run_monthly(
        "T17-M2 — sideways +-5% for 30 days (scenario 23 path), monthly target",
        prices)

    # M3 — high-volatility sideways, 30 days (scenario 3 path, extended)
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.10)
        prices.append(prices[-1] / 1.10)
    results["M3"] = run_monthly(
        "T17-M3 — sideways +-10% for 30 days (scenario 3 path, extended), monthly target",
        prices)

    # M4 — steady fall: -2% per day for 30 days
    prices = [90_000.0]
    for _ in range(30):
        prices.append(prices[-1] * 0.98)
    results["M4"] = run_monthly(
        "T17-M4 — BTC falls 2% per day for 30 days (steady crash)",
        prices, verbose=True)

    # M5 — steady rise: +2% per day for 30 days (liquidation case, 2x)
    prices = [90_000.0]
    for _ in range(30):
        prices.append(prices[-1] * 1.02)
    results["M5"] = run_monthly(
        "T17-M5 — BTC rises 2% per day for 30 days (steady rally, 2x short)",
        prices, verbose=True)
    results["M5-1x"] = run_monthly(
        "T17-M5b — same rally, 1x short on USDC collateral (Tese 11: boundary +100%)",
        prices, short_multiple=1.0, collateral_beta=0.0)

    # M6 — V-shape: -30% by day 15, back to flat by day 30
    fall = 0.70 ** (1.0 / 15.0)
    rise = (1.0 / 0.70) ** (1.0 / 15.0)
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * fall)
    for _ in range(15):
        prices.append(prices[-1] * rise)
    results["M6"] = run_monthly(
        "T17-M6 — V-shape: BTC -30% by day 15, back to 90,000 by day 30",
        prices)

    # M7 — moderate rally spread over the month: +1.25% per day, +45% total
    prices = [90_000.0]
    for _ in range(30):
        prices.append(prices[-1] * 1.0125)
    results["M7"] = run_monthly(
        "T17-M7 — BTC rises 1.25% per day for 30 days (+45% in the month)",
        prices)

    # M8 — band variant (rebalance at +-20% from the reference) on the
    # rally path and on the sideways path
    prices = [90_000.0]
    for _ in range(30):
        prices.append(prices[-1] * 1.02)
    results["M8"] = run_monthly(
        "T17-M8 — same rally as M5, but rebalance at +-20% band (T17 + band)",
        prices, band=0.20)
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.05)
        prices.append(prices[-1] / 1.05)
    results["M8b"] = run_monthly(
        "T17-M8b — sideways +-5% (M2 path), rebalance at +-20% band",
        prices, band=0.20)

    # M9 — sideways +-2% with 2026 funding (+1.53 bps/day on the notional)
    # and one monthly maker settlement: does funding still pay for it?
    prices = [90_000.0]
    for _ in range(15):
        prices.append(prices[-1] * 1.02)
        prices.append(prices[-1] / 1.02)
    results["M9"] = run_monthly(
        "T17-M9 — sideways +-2%, funding 2026 (+1.53 bps/day), monthly maker settlement",
        prices, fee_bps_per_side=1.5, funding_bps_per_day=1.53)

    for key in ("M1", "M2", "M3", "M5-1x", "M6", "M7", "M8", "M8b", "M9"):
        print_scenario(results[key])

    out, combined = cost_table()

    # --- save summary CSV (read back by simulate.py scenario 29) ---
    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        f.write("scenario,btc_change_pct,monthly_nav_usd,daily_nav_usd,"
                "liq_nav_usd,net_nav_usd,days_outside,max_lev,"
                "settlements,liquidated,liq_day,total_funding_usd\n")
        for key in ("M1", "M2", "M3", "M4", "M5", "M5-1x", "M6", "M7",
                    "M8", "M8b", "M9"):
            res = results[key]
            rows = res["rows"]
            last = rows[-1]
            f.write(f"\"{key}\","
                    f"{(last[1] / rows[0][1] - 1) * 100:.2f},"
                    f"{last[2]:.2f},{last[4]:.2f},{last[6]:.2f},"
                    f"{last[3]:.2f},{res['days_outside']},"
                    f"{res['max_lev']:.3f},{res['settlements']},"
                    f"{int(res['liquidated'])},"
                    f"{res['liq_day'] if res['liq_day'] is not None else ''},"
                    f"{res['total_funding_usd']:.2f}\n")
    print(f"\nSaved {RESULTS_PATH}")

    # ---- asserts: every number the doc cites is checked here ----
    # reference example (single move, monthly = daily for one period)
    assert abs(NAV0 * (2 - 45_000.0 / 90_000.0) - 135_000.0) < 0.01
    assert abs(NAV0 * (2 - 45_000.0 / 90_000.0) / SUPPLY - 150.0) < 0.01
    # effective leverage band edges: +11.1% MTD -> -1.25x; -14.3% MTD -> -0.75x
    assert abs(eff_leverage(1.0 / 0.9) - (-1.25)) < 0.001
    assert abs(eff_leverage(0.857142857) - (-0.75)) < 0.001
    assert abs(eff_leverage(1.20) - (-1.50)) < 1e-9
    assert abs(eff_leverage(1.40) - (-2.333333)) < 1e-6
    assert abs(eff_leverage(0.50) - (-1.0 / 3.0)) < 1e-9
    # M1: flat month ends flat (no intra-month decay); daily loses -1.17%
    assert abs(results["M1"]["rows"][-1][2] - 90_000.0) < 0.5
    assert abs(results["M1"]["rows"][-1][4] - 88_946.97) < 0.5
    assert abs(results["M1"]["max_lev"] - 1.040816) < 0.001
    assert results["M1"]["days_outside"] == 0
    # M2: flat month ends flat; daily loses -6.91%
    assert abs(results["M2"]["rows"][-1][2] - 90_000.0) < 0.5
    assert abs(results["M2"]["rows"][-1][4] - 83_781.36) < 0.5
    assert abs(results["M2"]["max_lev"] - 1.105263) < 0.001
    assert results["M2"]["days_outside"] == 0
    # M3: flat month ends flat; daily loses -24.06% over 30 days
    assert abs(results["M3"]["rows"][-1][2] - 90_000.0) < 0.5
    assert abs(results["M3"]["rows"][-1][4] - 68_347.0) < 5.0
    assert abs(results["M3"]["max_lev"] - 1.222222) < 0.001
    assert results["M3"]["days_outside"] == 0
    # M4: steady crash — monthly pays exactly -1x the month (-45.5%);
    # daily compounding pays +81.1%. Monthly leverage drifts: 23 of 30
    # days outside the [-1.25x, -0.75x] band.
    assert abs(results["M4"]["rows"][-1][2] - 130_907.0) < 5.0
    assert abs(results["M4"]["rows"][-1][4] - 163_022.0) < 5.0
    assert results["M4"]["days_outside"] == 23
    # M5: steady rally — liquidated on day 21 (cumulative +50% crossed);
    # gross formula would end at 16,978; daily survives at 49,091.
    assert results["M5"]["liquidated"] is True
    assert results["M5"]["liq_day"] == 21
    assert abs(results["M5"]["rows"][-1][2] - 16_978.0) < 5.0
    assert results["M5"]["rows"][-1][6] == 0.0
    assert abs(results["M5"]["rows"][-1][4] - 49_091.0) < 5.0
    assert results["M5"]["days_outside"] == 15
    # M5b: same rally, 1x short on USDC collateral — boundary +100%,
    # survives (+81% < +100%); the NAV formula is identical to the 2x
    # case (Tese 11), only the boundary and the cost differ. The daily
    # comparator is the same too (net exposure -1x in both designs).
    assert results["M5-1x"]["liquidated"] is False
    assert abs(results["M5-1x"]["rows"][-1][2] - 16_978.0) < 5.0
    assert abs(results["M5-1x"]["rows"][-1][4] - 49_091.0) < 5.0
    assert abs(results["M5-1x"]["rows"][-1][6] - 16_978.0) < 5.0
    assert results["M5-1x"]["days_outside"] == 25
    # net NAV after the single monthly maker settlement at 1x: 0.03% of NAV
    assert abs(results["M5-1x"]["rows"][-1][3] - 16_950.46) < 0.5
    # M6: V-shape round trip — monthly ends flat (0%); daily loses ~-1.7%
    assert abs(results["M6"]["rows"][-1][2] - 90_000.0) < 0.5
    assert abs(results["M6"]["rows"][-1][4] - 88_488.0) < 50.0
    # M7: +45% month — monthly loses -45.2%, daily loses -31.4%
    assert abs(results["M7"]["rows"][-1][2] - 49_355.0) < 5.0
    assert abs(results["M7"]["rows"][-1][4] - 61_708.0) < 5.0
    assert results["M7"]["liquidated"] is False
    # M8: band variant survives the M5 rally with 3 settlements
    assert results["M8"]["liquidated"] is False
    assert results["M8"]["settlements"] == 3
    assert abs(results["M8"]["rows"][-1][2] - 42_875.0) < 2.0
    assert results["M8b"]["settlements"] == 1  # band never triggers sideways
    # M9: funding (2026 rate) pays the monthly maker settlement ~15x
    assert abs(results["M9"]["total_funding_usd"] - 826.20) < 0.5
    assert abs(results["M9"]["rows"][-1][3] - 90_772.20) < 0.5
    assert results["M9"]["settlements"] == 1
    # cost table annualisations (execution only)
    assert abs(out["Daily full settlement, taker, 2x (current design)"] - (-0.48196)) < 0.001
    assert abs(out["Daily taker + borrow 2 bps/day, 2x"] - (-0.55246)) < 0.001
    assert abs(out["Daily full stack (taker+borrow 2bps+impact 2bps), 2x"] - (-0.66572)) < 0.001
    assert abs(out["Weekly maker, 1x — USDC package (Tese 11+12)"] - (-0.01548)) < 0.001
    assert abs(out["MONTHLY maker, 2x (T17)"] - (-0.00717)) < 0.001
    assert abs(out["MONTHLY taker, 2x (T17)"] - (-0.02139)) < 0.001
    assert abs(out["MONTHLY maker, 1x — T17 + USDC package"] - (-0.00359)) < 0.001
    assert abs(annualised(2.0 * 2.0 / 10_000.0, 365) - (-0.13583)) < 0.001
    assert abs(combined - (-0.15431)) < 0.001
    print("\nAll T17 checks passed.")


if __name__ == "__main__":
    main()
