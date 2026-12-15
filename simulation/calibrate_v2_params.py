#!/usr/bin/env python3
"""Emulated parameter calibration for the V2 (USDC, 1x, weekly batch) vault.

EMULATION, not market evidence: BTC paths are synthetic hourly geometric
Brownian motion with fixed seeds, zero drift and stated annual volatility.
No real price, funding or venue data enters here; funding is held at zero
so the deviation band is isolated (funding shifts NAV level, not the
band trade-off to first order). Results are inference under those
assumptions and must be re-run on real data before any launch decision
(post-v1.0 limit).

Model (faithful to BTCDownVaultV2 economics, simplified execution):
- NAV starts at US$ 1,000,000; short notional target = NAV (1x).
- Weekly batch resize always runs (168 hourly steps).
- Intra-epoch deviation crank fires when |P / P_ref - 1| > band, where
  P_ref is the price at the last resize (strict >, as in the contract).
- Between resizes NAV(t) = NAV_resize + qty * (P_resize - P(t)) - fees,
  qty = notional / P_resize. A resize trades only the delta back to
  target = NAV and pays maker 1.5 bps on |delta| (taker 4.5 bps is
  reported as a sensitivity multiplier of exactly 3x on fees).
- Metrics per band: RMS weekly tracking error vs -1x the BTC weekly
  return (bps/week), RMS effective-leverage deviation from 1x sampled
  hourly (bps), resizes/year, fees (bps of initial NAV/year).
"""
import numpy as np

SEED = 20261215
PATHS = 200
WEEKS = 52
HOURS = WEEKS * 168
NAV0 = 1_000_000.0
MAKER_BPS = 1.5
BANDS = [0.01, 0.02, 0.03, 0.05, 0.07, 0.10, None]  # None = weekly only
VOLS = [0.40, 0.60, 0.90]


def make_paths(vol: float) -> np.ndarray:
    rng = np.random.default_rng(SEED + int(vol * 100))
    sigma_h = vol / np.sqrt(365 * 24)
    shocks = rng.normal(-0.5 * sigma_h**2, sigma_h, size=(PATHS, HOURS))
    return np.exp(np.cumsum(shocks, axis=1))  # P0 = 1


def run_band(prices: np.ndarray, band) -> dict:
    te_sum = lev_sum = 0.0
    te_n = lev_n = 0
    n_resize, fees = [], []
    for row in prices:
        nav, qty, p_ref, nav_ref = NAV0, NAV0 / 1.0, 1.0, NAV0
        fees_paid = 0.0
        resizes = 0
        week_start_nav, week_start_p = NAV0, 1.0
        for h, p in enumerate(row, start=1):
            nav = nav_ref + qty * (p_ref - p) - 0.0  # fees already in nav_ref
            if nav > 0:
                lev_sum += (qty * p / nav - 1.0) ** 2
                lev_n += 1
            weekly = h % 168 == 0
            deviation = band is not None and abs(p / p_ref - 1.0) > band
            if weekly or deviation:
                delta = nav - qty * p  # target NAV minus actual notional
                fee = abs(delta) * MAKER_BPS / 10_000
                fees_paid += fee
                nav -= fee
                qty, p_ref, nav_ref = nav / p, p, nav
                resizes += 1
            if weekly:
                btc_ret = p / week_start_p - 1.0
                nav_ret = nav / week_start_nav - 1.0 if week_start_nav > 0 else 0.0
                te_sum += (nav_ret + btc_ret) ** 2  # vs -1x BTC return
                te_n += 1
                week_start_nav, week_start_p = nav, p
        n_resize.append(resizes)
        fees.append(fees_paid)
    return {
        "te_bps_week": float(np.sqrt(te_sum / te_n) * 10_000),
        "lev_dev_bps": float(np.sqrt(lev_sum / lev_n) * 10_000),
        "resizes_year": float(np.mean(n_resize)),
        "fees_bps_year": float(np.mean(fees) / NAV0 * 10_000),
    }


def buffer_table() -> None:
    """Adverse move that exhausts posted margin, by cash buffer.

    Margin posted = (1 - buffer) * NAV; short 1x loses NAV * x on an
    adverse move x (before any top-up). Emulated maintenance = 5% of
    current notional. Exhaustion when margin - NAV*x < 0.05*NAV*(1+x).
    """
    print("\nCash buffer vs adverse move to margin exhaustion (emulated")
    print("maintenance 5% of notional, no intra-epoch top-up):")
    print("  buffer | margin posted | exhaustion move | cash for payouts")
    for buf in (0.00, 0.05, 0.10, 0.20, 0.30):
        margin = 1.0 - buf
        x = (margin - 0.05) / 1.05
        print(f"  {buf:5.0%}  | {margin:12.0%}  | {x:14.1%}  | {buf:15.0%}")


def dust_table() -> None:
    print("\nDust US$ 10 as bps of NAV, by vault size:")
    for nav in (10_000, 100_000, 1_000_000, 10_000_000):
        print(f"  NAV US$ {nav:>10,}: {10 / nav * 10_000:6.2f} bps")


def main() -> None:
    print("V2 parameter calibration — EMULATED paths (seeded GBM, zero")
    print(f"drift, {PATHS} paths x {WEEKS} weeks hourly, funding = 0,")
    print(f"maker fee {MAKER_BPS} bps on delta; taker = 3x the fee column).")
    for vol in VOLS:
        prices = make_paths(vol)
        print(f"\nAnnual vol {vol:.0%}:")
        print("  band   | track err | lev dev | resizes | fees")
        print("         | bps/week  | bps RMS | /year   | bps NAV/year")
        for band in BANDS:
            r = run_band(prices, band)
            label = "weekly" if band is None else f"{band:.0%}"
            print(
                f"  {label:6} | {r['te_bps_week']:9.1f} | {r['lev_dev_bps']:7.0f} "
                f"| {r['resizes_year']:7.1f} | {r['fees_bps_year']:6.2f}"
            )
    buffer_table()
    dust_table()


if __name__ == "__main__":
    main()
