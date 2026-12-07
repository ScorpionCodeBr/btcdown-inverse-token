#!/usr/bin/env python3
"""
Simulation of BTCDOWN Inverse (-1x daily, with daily rebalancing).
Pure Python, stdlib only. Not investment advice.

Model (between rebalancings, valid for 1 period):
    NAV(P) = NAV0 * (2 - P / P0)
    NAV_return = - BTC_return  (in the period)
    DOWN_price = NAV / supply
    redemption_in_BTC = NAV / P     (for the position that deposited 1 BTC at the start)

Why NAV = 2*P0 - P (at the example's scale)?
The vault holds 1 BTC of collateral (long 1x) and opens a short of 2x the value.
Net = +1 - 2 = -1. In dollars, with NAV0 = P0 in the 1 BTC example:
    NAV = P (collateral) + 2*(P0 - P) (short profit)
        = 2*P0 - P.
Generalization: for a -Lx target, short = (1 + L) * NAV.

Daily rebalancing: at the end of each day the PnL is realized, P0 becomes the
current price and the short is readjusted to 2x the current NAV. This prevents
an accumulated BTC rise from zeroing the NAV, but creates volatility decay: in a
sideways, volatile market the NAV falls even with BTC ending at the same price.

Reference example (must match):
    BTC 90,000 -> 45,000 (-50%): NAV 90,000 -> 135,000, DOWN 100 -> 150,
    redemption of 1 deposited BTC = 135,000 / 45,000 = 3 BTC.
    BTC 90,000 -> 135,000 (+50%): NAV 90,000 -> 45,000, DOWN 100 -> 50,
    redemption = 45,000 / 135,000 = 0.33 BTC.
"""

import csv
import os

P0 = 90_000.0
NAV0 = 90_000.0
SUPPLY = 900.0          # 1 deposited BTC generates 900 DOWN at US$ 100 each
DOWN0 = NAV0 / SUPPLY  # US$ 100

RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.csv")


def nav_after(nav, p_prev, p_new):
    """NAV after 1 period, with rebalancing at the start of the period.

    NAV return = -BTC return. If BTC rises more than 100% in a period,
    the NAV goes to zero (floor at 0) — that is the period's liquidation.
    """
    if p_prev <= 0 or p_new < 0:
        raise ValueError("prices must be positive")
    factor = 2.0 - p_new / p_prev
    return max(0.0, nav * factor)


def run_series(name, prices):
    """Runs a price series. Returns a list of (day, price, nav, down, redeem_btc)."""
    rows = [(0, prices[0], NAV0, DOWN0, NAV0 / prices[0])]
    nav = NAV0
    for day in range(1, len(prices)):
        nav = nav_after(nav, prices[day - 1], prices[day])
        rows.append((day, prices[day], nav, nav / SUPPLY, nav / prices[day] if prices[day] else 0.0))
    return name, rows


def print_scenario(name, rows):
    print(f"\n== {name} ==")
    print(f"{'day':>3} | {'BTC (US$)':>12} | {'NAV (US$)':>12} | {'DOWN (US$)':>11} | {'redemption (BTC)':>13}")
    print("-" * 63)
    for day, price, nav, down, redeem in rows:
        print(f"{day:>3} | {price:>12,.2f} | {nav:>12,.2f} | {down:>11,.2f} | {redeem:>13,.4f}")
    first = rows[0]
    last = rows[-1]
    print(f"BTC change: {(last[1] / first[1] - 1) * 100:+.2f}% | "
          f"NAV/DOWN change: {(last[2] / first[2] - 1) * 100:+.2f}% | "
          f"Final redemption: {last[4]:.4f} BTC per 1 deposited BTC")


def main():
    scenarios = []

    # Scenario 1 — 50% drop in 1 day (reference example)
    scenarios.append(run_series(
        "Scenario 1 — BTC 90,000 -> 45,000 (-50% in 1 day)",
        [90_000.0, 45_000.0],
    ))

    # Scenario 2 — 50% rise in 1 day (reference example)
    scenarios.append(run_series(
        "Scenario 2 — BTC 90,000 -> 135,000 (+50% in 1 day)",
        [90_000.0, 135_000.0],
    ))

    # Scenario 3 — sideways, volatile BTC: alternates +10% / -9.09%, returning to 90,000
    # every 2 days. Over 10 days BTC ends at 90,000, but the NAV falls (decay).
    prices = [90_000.0]
    for _ in range(5):
        prices.append(prices[-1] * 1.10)        # +10%  -> 99,000
        prices.append(prices[-1] / 1.10)        # -9.09% -> 90,000
    scenarios.append(run_series(
        "Scenario 3 — volatile sideways BTC for 10 days (ends at 90,000)",
        prices,
    ))

    # Scenario 4 — prolonged drop: -10% per day for 10 days
    prices = [90_000.0]
    for _ in range(10):
        prices.append(prices[-1] * 0.90)
    scenarios.append(run_series(
        "Scenario 4 — BTC falls 10% per day for 10 days",
        prices,
    ))

    # Scenario 5 — rise that would zero out without rebalancing, but does not zero with it
    # BTC +60% in one day and +60% in the next: without rebalancing, NAV = 2*90,000 - 230,400 < 0.
    # With daily rebalancing: day 1 NAV *0.40; day 2 NAV *0.40 again.
    scenarios.append(run_series(
        "Scenario 5 — BTC +60% per day for 2 days (more than doubles past 2x)",
        [90_000.0, 144_000.0, 230_400.0],
    ))

    for name, rows in scenarios:
        print_scenario(name, rows)

    # Save results.csv (one file, all series)
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "day", "btc_price_usd", "nav_usd", "down_price_usd",
                    "redeem_btc_per_1_btc_deposited"])
        for name, rows in scenarios:
            for day, price, nav, down, redeem in rows:
                w.writerow([name, day, f"{price:.2f}", f"{nav:.2f}",
                            f"{down:.2f}", f"{redeem:.6f}"])

    print(f"\nResults saved to {RESULTS_PATH}")

    # Consistency check against the reference example (fails if it diverges)
    _, r1 = scenarios[0]
    _, r2 = scenarios[1]
    assert abs(r1[-1][2] - 135_000.0) < 0.01, f"NAV scenario 1: {r1[-1][2]}"
    assert abs(r1[-1][3] - 150.0) < 0.01, f"DOWN scenario 1: {r1[-1][3]}"
    assert abs(r1[-1][4] - 3.0) < 1e-9, f"redemption scenario 1: {r1[-1][4]}"
    assert abs(r2[-1][2] - 45_000.0) < 0.01, f"NAV scenario 2: {r2[-1][2]}"
    assert abs(r2[-1][3] - 50.0) < 0.01, f"DOWN scenario 2: {r2[-1][3]}"
    assert abs(r2[-1][4] - 1.0 / 3.0) < 1e-9, f"redemption scenario 2: {r2[-1][4]}"
    print("Reference example check: OK "
          "(drop -50% => NAV US$ 135,000, DOWN US$ 150, redemption 3 BTC; "
          "rise +50% => NAV US$ 45,000, DOWN US$ 50, redemption 0.33 BTC)")


if __name__ == "__main__":
    main()
