#!/usr/bin/env python3
"""
M9 real-history backtest harness for BTCDOWN (adversarial review 2026-12-09).

This file is the *harness*, not market evidence. The repo contains no real
BTC price series, so running it without --csv only runs synthetic
self-checks (labelled as such) and says so. To close M9 empirically, feed
it a real daily series, e.g. BTC daily closes 2020-2026 exported from an
exchange/oracle, with provenance recorded next to the CSV:

    python3 simulation/backtest_m9.py --csv path/to/btc_daily.csv

Input CSV columns: date (YYYY-MM-DD), close (USD, > 0), and optionally
funding_bps_per_day (signed; positive = the short RECEIVES that many bps
of the short notional that day). Rows must be strictly increasing by date;
gaps > 3 days are reported, duplicates/non-positive closes are errors.
Daily closes only: intraday liquidation spikes are invisible here, so the
+50% boundary below is a lower bound on liquidation frequency, not exact.

Tracks (all start at NAV ratio 1.0; redemption = NAV / BTC price):
  gross_daily_2x   wBTC collateral, 2x short, daily rebalance, no costs,
                   no liquidation cap (the model number; NAV factor 1 - r).
  liq_daily_2x     same, but a day with r >= +50% liquidates the short
                   (margin in USD, C1): NAV goes to 0 and stays 0.
  package_weekly_1x  section-10 package: USDC collateral, 1x short,
                   settled every 7 days (NAV factor 1 - R over the week,
                   liquidation only if the week rises >= +100%), maker
                   cost 0.03% of NAV per settlement (0.015%/side on 1x),
                   plus funding on the 1x notional when the column exists.
Funding, when present, is credited daily on the 2x tracks (2x notional)
and on the package track (1x notional) using the NAV at the start of
each day / settlement period respectively. Execution costs other than
the package maker fee, borrow, swap and keeper fees are NOT modelled.

Output: full-period result per track plus the distribution of rolling
30/90/365-day outcomes (every possible start day): percentiles of the
terminal NAV ratio, share of windows ending liquidated (ratio 0), and
share ending below 0.5. A distribution, not chosen paths -- that is
what M9 asked for. Not investment advice.
"""
import argparse
import csv
import statistics
import sys
from datetime import date

LIQ_DAILY_R = 0.50        # C1: 2x short, USD margin, dies at +50%/period
LIQ_WEEKLY_R = 1.00       # 1x short dies at +100%/period
PACKAGE_SETTLE_DAYS = 7
PACKAGE_MAKER_COST = 0.0003  # 0.03% of NAV per weekly settlement


def load_series(path):
    rows = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        if "date" not in fields or "close" not in fields:
            raise ValueError(f"{path}: need columns date,close (got {fields})")
        has_funding = "funding_bps_per_day" in fields
        for line, row in enumerate(reader, start=2):
            d = date.fromisoformat(row["date"].strip())
            close = float(row["close"])
            if close <= 0:
                raise ValueError(f"{path}:{line}: close must be > 0")
            funding = float(row["funding_bps_per_day"]) if has_funding else 0.0
            rows.append((d, close, funding))
    if len(rows) < 2:
        raise ValueError(f"{path}: need at least 2 rows")
    gaps = []
    for (d0, _, _), (d1, _, _) in zip(rows, rows[1:], strict=False):
        delta = (d1 - d0).days
        if delta <= 0:
            raise ValueError(f"{path}: dates not strictly increasing at {d1}")
        if delta > 3:
            gaps.append((d0, d1, delta))
    return rows, has_funding, gaps


def run_tracks(rows):
    """NAV ratio series per track, aligned with rows (index 0 = 1.0)."""
    gross, liq, package = [1.0], [1.0], [1.0]
    pkg_anchor_price = rows[0][1]
    pkg_nav_at_anchor = 1.0
    pkg_funding_accrued = 0.0  # in NAV-ratio units, on 1x notional
    for i in range(1, len(rows)):
        r = rows[i][1] / rows[i - 1][1] - 1.0
        funding_bps = rows[i][2]
        # gross: factor 1 - r, floored at 0 (r >= +100% zeroes it)
        g = gross[-1] * max(0.0, 1.0 - r)
        if g > 0:
            g += gross[-1] * 2.0 * funding_bps / 10_000.0
        gross.append(max(0.0, g))
        # liq: same until a +50% day kills it terminally
        if liq[-1] == 0.0 or r >= LIQ_DAILY_R:
            liq.append(0.0)
        else:
            v = liq[-1] * (1.0 - r) + liq[-1] * 2.0 * funding_bps / 10_000.0
            liq.append(max(0.0, v))
        # package: mark to market inside the week, settle every 7 days
        pkg_funding_accrued += pkg_nav_at_anchor * funding_bps / 10_000.0
        week_r = rows[i][1] / pkg_anchor_price - 1.0
        marked = pkg_nav_at_anchor * max(0.0, 1.0 - week_r) + pkg_funding_accrued
        if i % PACKAGE_SETTLE_DAYS == 0 or i == len(rows) - 1:
            if week_r >= LIQ_WEEKLY_R:
                marked = 0.0
            else:
                marked = max(0.0, marked - PACKAGE_MAKER_COST * pkg_nav_at_anchor)
            pkg_anchor_price = rows[i][1]
            pkg_nav_at_anchor = marked
            pkg_funding_accrued = 0.0
        package.append(max(0.0, marked))
    return {"gross_daily_2x": gross, "liq_daily_2x": liq,
            "package_weekly_1x": package}


def rolling_distribution(nav, horizon):
    """Terminal NAV ratio for every start day, horizon days later.
    A track already at 0 stays 0; ratios are relative to window start,
    except windows starting at 0 count as liquidated (0.0)."""
    out = []
    for s in range(0, len(nav) - horizon):
        start, end = nav[s], nav[s + horizon]
        out.append(0.0 if start == 0.0 else end / start)
    return out


def pct(sorted_vals, q):
    if not sorted_vals:
        return float("nan")
    idx = min(len(sorted_vals) - 1, max(0, round(q * (len(sorted_vals) - 1))))
    return sorted_vals[idx]


def report(rows, has_funding, gaps, source_label):
    tracks = run_tracks(rows)
    btc_ratio = rows[-1][1] / rows[0][1]
    print(f"Source: {source_label}")
    print(f"Rows: {len(rows)}  {rows[0][0]} -> {rows[-1][0]}  "
          f"BTC {rows[0][1]:,.2f} -> {rows[-1][1]:,.2f} "
          f"({(btc_ratio - 1) * 100:+.2f}%)  "
          f"funding column: {'yes' if has_funding else 'NO (funding = 0)'}")
    for d0, d1, delta in gaps:
        print(f"WARNING gap {d0} -> {d1} ({delta} days): returns across "
              f"the gap are treated as one period")
    for name, nav in tracks.items():
        print(f"\n{name}: final NAV ratio {nav[-1]:.4f} "
              f"({(nav[-1] - 1) * 100:+.2f}%), "
              f"redemption ratio {nav[-1] / btc_ratio:.4f} BTC per 1 BTC in")
        for horizon in (30, 90, 365):
            dist = sorted(rolling_distribution(nav, horizon))
            if not dist:
                print(f"  rolling {horizon:3d}d: not enough rows")
                continue
            liq_share = sum(1 for v in dist if v == 0.0) / len(dist)
            below_half = sum(1 for v in dist if v < 0.5) / len(dist)
            print(f"  rolling {horizon:3d}d (n={len(dist)}): "
                  f"p5 {pct(dist, .05):.3f}  p25 {pct(dist, .25):.3f}  "
                  f"median {statistics.median(dist):.3f}  "
                  f"p75 {pct(dist, .75):.3f}  p95 {pct(dist, .95):.3f}  "
                  f"liquidated {liq_share * 100:.1f}%  "
                  f"below-half {below_half * 100:.1f}%")
    return tracks


def self_check():
    """Synthetic checks only -- these verify arithmetic, not the market."""
    def series(prices, funding=None):
        funding = funding or [0.0] * len(prices)
        return [(date(2026, 1, 1 + i), float(p), float(f))
                for i, (p, f) in enumerate(zip(prices, funding, strict=True))]

    # Reference example: -50% day => 1.5; +50% day => gross 0.5, liq 0.
    t = run_tracks(series([90_000, 45_000]))
    assert abs(t["gross_daily_2x"][-1] - 1.5) < 1e-12, t
    assert abs(t["liq_daily_2x"][-1] - 1.5) < 1e-12, t
    t = run_tracks(series([90_000, 135_000]))
    assert abs(t["gross_daily_2x"][-1] - 0.5) < 1e-12, t
    assert t["liq_daily_2x"][-1] == 0.0, t
    # +100% day zeroes gross too; liquidation is terminal afterwards.
    t = run_tracks(series([90_000, 180_000, 90_000]))
    assert t["gross_daily_2x"][-1] == 0.0 and t["liq_daily_2x"][-1] == 0.0, t
    # Package: flat week costs exactly the maker fee; +50% week survives
    # (1x boundary is +100%) and ends at 0.5 - 0.0003.
    t = run_tracks(series([100] * 8))
    assert abs(t["package_weekly_1x"][-1] - (1.0 - PACKAGE_MAKER_COST)) < 1e-12, t
    t = run_tracks(series([100, 100, 100, 100, 100, 100, 100, 150]))
    assert abs(t["package_weekly_1x"][-1] - (0.5 - PACKAGE_MAKER_COST)) < 1e-12, t
    # Funding: +10 bps/day on 2x notional, flat BTC, 1 day => +0.2% NAV.
    t = run_tracks(series([100, 100], funding=[0, 10]))
    assert abs(t["gross_daily_2x"][-1] - 1.002) < 1e-12, t
    # Rolling distribution: constant NAV => every window ratio 1.0.
    assert rolling_distribution([2.0] * 40, 30) == [1.0] * 10
    print("Self-checks: OK (synthetic arithmetic only -- NOT market evidence)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--csv", help="real daily BTC series: date,close"
                                  "[,funding_bps_per_day]")
    args = ap.parse_args(argv)
    self_check()
    if not args.csv:
        print("No --csv given and the repo holds no real BTC series: "
              "M9 is NOT closed empirically. Feed a real 2020-2026 daily "
              "series (with provenance) to produce the distribution.")
        return 0
    rows, has_funding, gaps = load_series(args.csv)
    report(rows, has_funding, gaps, args.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
