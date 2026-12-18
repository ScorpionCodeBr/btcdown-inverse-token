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

Each dated reading is sliced at its pre-fixed date (00:00 UTC; bars
closing at or before it), so running a reading late never adds
calendar to the window being judged. Gaps in either series are warned
about and left unfilled: a missing price bar is re-fetched on the next
collection, and a missing funding hour is reported instead of silently
counting as a zero rate. Writes are atomic (temp file plus rename), so
an interrupted run cannot truncate the register. The dates and the
criterion above are unchanged by all of this -- it only makes the
reading be the reading that was fixed in advance.

Usage: python3 simulation/forward_measurement.py          # collect + read
"""
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from real_history import (DATA, FUNDING_STAMP_TOLERANCE_MS, STEP_MS,  # noqa: E402
                          VARIANTS, _read_capped, run)

START_MS = int(datetime(2026, 12, 17, tzinfo=timezone.utc).timestamp() * 1000)
PRICES = DATA / "forward_btcusdt_spot_4h_close.csv"
FUNDING = DATA / "forward_design_venue_funding_hourly.csv"
HOUR_MS = 3600 * 1000
# Gap enumeration is capped (docs/PERFORMANCE.md): 2,000,000 steps is
# over 900 years of 4h bars or 228 years of hourly funding, so a span
# past it can only be an absurd timestamp -- a loud error, never a
# list of hundreds of millions of "missing" bars eating the machine.
# The pre-fixed dates and the criterion are untouched by this.
MAX_GAP_STEPS = 2_000_000


def _check_span(first, last, step, what):
    if (last - first) // step + 1 > MAX_GAP_STEPS:
        raise ValueError(
            f"{what} span {first}..{last} exceeds {MAX_GAP_STEPS} steps; "
            "an absurd timestamp is in the register or the feed -- "
            "refusing to enumerate it")


def _ms(year, month, day):
    return int(datetime(year, month, day, tzinfo=timezone.utc).timestamp() * 1000)


# Pre-fixed in docs/REAL_HISTORY.md. Do not move these.
READINGS = (
    ("2027-01-14", "4 weeks, sanity only", _ms(2027, 1, 14)),
    ("2027-03-11", "12 weeks", _ms(2027, 3, 11)),
    ("2027-06-17", "26 weeks, the reading that counts", _ms(2027, 6, 17)),
)


def _read(path):
    if not path.exists():
        return {}
    with path.open() as f:
        return {int(r[0]): float(r[1]) for r in list(csv.reader(f))[1:] if r}


def _write(path, header, rows):
    """Atomic rewrite: a crash mid-write leaves the old register intact,
    never a truncated one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(sorted(rows.items()))
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)


def missing_price_bars(timestamps, start_ms=None):
    """Open times of 4h bars absent between the first expected bar and
    the last recorded one."""
    ts = set(timestamps)
    if not ts:
        return []
    first = min(ts) if start_ms is None else start_ms
    _check_span(first, max(ts), STEP_MS, "price bar")
    return [t for t in range(first, max(ts) + 1, STEP_MS) if t not in ts]


def missing_funding_hours(timestamps):
    """Hourly settlements absent between the first and last recorded
    ones. Stamps carry millisecond jitter past the hour, so an hour is
    the floor of its stamp. A missing hour is reported, never filled
    with an invented rate -- the engine would otherwise count it as
    zero funding without saying so."""
    hours = {t // HOUR_MS * HOUR_MS for t in timestamps}
    if not hours:
        return []
    _check_span(min(hours), max(hours), HOUR_MS, "funding hour")
    return [t for t in range(min(hours), max(hours) + 1, HOUR_MS)
            if t not in hours]


def slice_to(prices, funding, end_ms):
    """The register as it stood at a pre-fixed reading date: bars
    closing at or before it, and funding settled at or before it
    (allowing the engine's stamp-jitter tolerance, so a settlement
    stamped milliseconds past the final close still belongs to it).
    Calendar collected after the date cannot leak into the reading."""
    return ([x for x in prices if x[0] + STEP_MS <= end_ms],
            [x for x in funding
             if x[0] <= end_ms + FUNDING_STAMP_TOLERANCE_MS])


def collect():
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    prices = _read(PRICES)
    # Start from the first missing bar, not past the last recorded one:
    # a gap the cursor has already jumped would otherwise never be
    # re-fetched. Recorded rows stay append-only via setdefault below.
    missing = missing_price_bars(prices, START_MS)
    t = missing[0] if missing else max(prices, default=START_MS - STEP_MS) + STEP_MS
    while t + STEP_MS <= now:
        url = ("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT"
               f"&interval=4h&limit=1000&startTime={t}")
        req = urllib.request.Request(url, headers={"User-Agent": "btcdown-research/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:  # capped read
            batch = json.loads(_read_capped(resp, req.full_url))
        new = [(int(k[0]), float(k[4])) for k in batch if int(k[6]) < now]
        if not new:
            break
        for ts, p in new:
            prices.setdefault(ts, p)  # append-only: recorded rows never change
        nxt = new[-1][0] + STEP_MS
        if nxt <= t:
            break
        t = nxt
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
        with urllib.request.urlopen(req, timeout=60) as resp:  # capped read
            batch = json.loads(_read_capped(resp, req.full_url))
        if not batch:
            break
        for r in batch:
            funding.setdefault(int(r["time"]), float(r["fundingRate"]))
        nxt = int(batch[-1]["time"]) + 1
        if nxt <= t:
            break
        t = nxt
    _write(FUNDING, ["time_ms", "settled_hourly_rate"], funding)
    gaps = missing_price_bars(prices, START_MS)
    if gaps:
        print(f"WARNING {len(gaps)} missing price bar(s), first open "
              f"{gaps[0]} -- re-fetched next run, never filled",
              file=sys.stderr)
    fholes = missing_funding_hours(funding)
    if fholes:
        print(f"WARNING {len(fholes)} missing hourly funding "
              f"settlement(s), first hour {fholes[0]} -- counted as no "
              f"settlement by the engine, never invented; judge any "
              f"reading over them accordingly", file=sys.stderr)
    return sorted(prices.items()), sorted(funding.items())


def report(prices, funding, title):
    print(title)
    if len(prices) < 2:
        print("  not enough calendar time yet -- that is the point; "
              "no reading faked")
        return
    print(f"  {len(prices)} 4h bars, {len(funding)} hourly funding "
          f"settlements; BTC {prices[0][1]:,.0f} -> {prices[-1][1]:,.0f} "
          f"({prices[-1][1] / prices[0][1] - 1:+.2%})")
    for name, kw in VARIANTS.items():
        r = run(prices, funding, **kw)
        print(f"  {name:22} {r['ret']:+.2%} net, trades {r['trades']}, "
              f"funding {r['funding']:+.2%} of NAV0, fees {r['fees']:.2%}")


if __name__ == "__main__":
    prices, funding = collect()
    print(f"forward register: {len(prices)} 4h bars, {len(funding)} hourly "
          f"funding settlements since 2026-12-17")
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    due = [r for r in READINGS if r[2] <= now]
    if not due:
        report(prices, funding,
               "interim only, not a dated reading (none is due yet):")
    for date, label, end_ms in due:
        sliced_prices, sliced_funding = slice_to(prices, funding, end_ms)
        if sliced_prices and sliced_prices[-1][0] + STEP_MS < end_ms:
            print(f"WARNING the register does not reach {date} yet "
                  f"(last close before it); the reading below is over "
                  f"the bars actually recorded", file=sys.stderr)
        report(sliced_prices, sliced_funding,
               f"reading {date} ({label}), sliced at the pre-fixed date:")
    print("Readings: 2027-01-14 sanity, 2027-03-11 (12w), 2027-06-17 (26w, counts).")
