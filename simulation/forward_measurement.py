#!/usr/bin/env python3
"""Forward (out-of-sample) measurement register for BTCDOWN.

Backtests can be tuned until they flatter; calendar time cannot. This
collector freezes the experiment that started 2026-12-17: the adopted
rules exactly as shipped (simulation/real_history.py `run`), fed only
with data that did not exist when the rules were adopted.

Sources (public, no account, no key): BTCUSDT spot 4h closes, and the
design venue's own settled hourly BTC funding (the historical replay
had to use another venue's archive as a proxy; forward, no proxy).
Append-only and idempotent: re-running never rewrites a recorded row,
so the register cannot be quietly re-based. A gap is reported, never
filled with an invented price or rate.

Dated readings (docs/REAL_HISTORY.md): 2027-01-14 (4 weeks, sanity
only), 2027-03-11 (12 weeks), 2027-06-17 (26 weeks, the reading that
counts). Criterion fixed in advance: in a fall window the pure design
must finish net positive after all NAV-scaling costs; the stop-only
mode is kept only if it does not surrender more than 10 points of the
pure fall gain while saving at least 5 points in a rise. If the window
is sideways, the bleed is reported as the result -- no re-labelling.

Usage: python3 simulation/forward_measurement.py          # collect + read
"""
import csv
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from real_history import DATA, STEP_MS, VARIANTS, run  # noqa: E402

START_MS = int(datetime(2026, 12, 17, tzinfo=timezone.utc).timestamp() * 1000)
PRICES = DATA / "forward_btcusdt_spot_4h_close.csv"
FUNDING = DATA / "forward_design_venue_funding_hourly.csv"


def _read(path):
    if not path.exists():
        return {}
    with path.open() as f:
        return {int(r[0]): float(r[1]) for r in list(csv.reader(f))[1:] if r}


def _write(path, header, rows):
    DATA.mkdir(exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(sorted(rows.items()))


def collect():
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    prices = _read(PRICES)
    t = max(prices, default=START_MS - STEP_MS) + STEP_MS
    while t + STEP_MS <= now:
        url = ("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT"
               f"&interval=4h&limit=1000&startTime={t}")
        req = urllib.request.Request(url, headers={"User-Agent": "btcdown-research/1.0"})
        batch = json.loads(urllib.request.urlopen(req, timeout=60).read())
        new = [(int(k[0]), float(k[4])) for k in batch if int(k[6]) < now]
        if not new:
            break
        for ts, p in new:
            prices.setdefault(ts, p)  # append-only: recorded rows never change
        t = new[-1][0] + STEP_MS
    _write(PRICES, ["open_time_ms", "close_usdt"], prices)

    funding = _read(FUNDING)
    t = max(funding, default=START_MS - 1) + 1
    while t < now:
        body = json.dumps({"type": "fundingHistory", "coin": "BTC",
                           "startTime": t}).encode()
        req = urllib.request.Request(
            "https://api.hyperliquid.xyz/info", data=body,
            headers={"Content-Type": "application/json",
                     "User-Agent": "btcdown-research/1.0"})
        batch = json.loads(urllib.request.urlopen(req, timeout=60).read())
        if not batch:
            break
        for r in batch:
            funding.setdefault(int(r["time"]), float(r["fundingRate"]))
        nxt = int(batch[-1]["time"]) + 1
        if nxt <= t:
            break
        t = nxt
    _write(FUNDING, ["time_ms", "settled_hourly_rate"], funding)
    gaps = [a for a, b in zip(sorted(prices), sorted(prices)[1:]) if b - a != STEP_MS]
    if gaps:
        print(f"WARNING {len(gaps)} price gap(s), first at {gaps[0]} -- not filled",
              file=sys.stderr)
    return sorted(prices.items()), sorted(funding.items())


if __name__ == "__main__":
    prices, funding = collect()
    print(f"forward register: {len(prices)} 4h bars, {len(funding)} hourly "
          f"funding settlements since 2026-12-17")
    if len(prices) < 2:
        print("not enough calendar time yet -- that is the point; no reading faked")
        raise SystemExit(0)
    print(f"BTC {prices[0][1]:,.0f} -> {prices[-1][1]:,.0f} "
          f"({prices[-1][1] / prices[0][1] - 1:+.2%})")
    for name, kw in VARIANTS.items():
        r = run(prices, funding, **kw)
        print(f"  {name:22} {r['ret']:+.2%} net, trades {r['trades']}, "
              f"funding {r['funding']:+.2%} of NAV0, fees {r['fees']:.2%}")
    print("Readings: 2027-01-14 sanity, 2027-03-11 (12w), 2027-06-17 (26w, counts).")
