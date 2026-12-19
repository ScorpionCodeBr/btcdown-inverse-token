#!/usr/bin/env python3
"""BTCDOWN adopted design on REAL BTC price and settled funding history.

Why this exists: until 2026-12-17 the win-in-the-fall / stop-in-the-rise
intelligence had only ever been measured on seeded synthetic GBM
(simulation/intelligence_triggers.py, docs/INTELLIGENCE.md), and that
model also omitted the vault's 10% deviation crank, so its "pure
weekly" baseline was not the shipped vault. GBM has no momentum, gaps
or funding regime shifts -- exactly what stop rules live or die on.

This script replays the shipped rules on real history:

- Prices: BTCUSDT spot 4h closes (public market-data API), crank every
  4h, the cadence docs/RUNBOOK_V2.md assumes for the permissionless
  cranks. Intra-4h gaps are therefore NOT seen: a gap that jumps past
  a stop inside 4h is only caught at the next close, and liquidation
  inside the bar is invisible here. Stated, not hidden.
- Funding: real settled perpetual funding (8h, public archive of a
  major venue; a PROXY for the design venue's funding, which has no
  multi-year public archive). Positive funding is received by the
  short. Never a parameter, never invented. Settlement stamps carry
  millisecond jitter past the hour (3,403 of 7,578 here, up to 47 ms;
  the forward hourly stamps too): a stamp within minutes after a bar
  close is that close's settlement, applied on the notional in force
  before any crank at that close -- until 2026-12-18 the jittered
  half was applied a bar late, on the resized notional, and a jittered
  entry/exit settlement was wrongly received or dropped. Fixed before
  any forward reading; no threshold was touched.
- Rules, faithful to the contract: weekly batch resize to the current
  target exposure, on wall-clock epochs (the snapshot has one missing
  4h bar, 2020-02-19; an index cadence would shift every later epoch,
  the contract's anchor does not move); deviation crank when the
  contract's floored bps deviation from the last resize price exceeds
  1000 (adopted band, OWNER_DECISIONS #2 -- 10.005% floors to 1000 bps
  on-chain and does not trigger); resize targets are the pre-fee NAV
  times exposure, as frozen on-chain, with the fill fee landing after;
  optional stop-only persistent intelligence with the exact
  `adoptedIntelligenceParams()` thresholds (adverse +10% -> 50%,
  +20% -> 0; rebound +7.5%/+15% from trough after a >=10% fall ->
  50%/0; trend re-entry 2% below the cut trough; completed-V reset;
  4-week time re-entry at a weekly batch).
- Costs, all of them that scale with NAV: mint and redemption fee
  10 bps each (deploy default, the contract cap), maker 1.5 bps on
  every traded delta -- including the opening 1x short and the final
  close of whatever notional is still open at redemption (both were
  missing until 2026-12-17, before any forward reading; the adapter
  charges every filled delta, so the engine now does too) -- plus a
  stress column at 9.5 bps (taker 4.5 +
  5 bps slippage). Fixed costs are excluded and named: gas and the
  unpaid permissionless cranks (they depend on AUM and chain, and if
  nobody cranks the stops do not fire -- the `no_crank` column shows
  weekly-only, the honest floor of liveness).

What else this cannot see, named: a maker fill is assumed instant at
the bar close (the shipped ladder rests, reprices and can escalate or
cancel, so real fills lag the close and may differ in price); the
oracle gates (stale or >1% divergent prices pausing a crank) never
fire here; spot USDT closes stand in for the BTC oracle and the perp
mark, so basis and USDT depeg are absent; funding inside a bar (the
forward hourly register) is applied on the bar-close notional, not
the hourly mark; mint/redemption fees are charged in full to this
holder, although on-chain they accrue to NAV except the insurance
split, and batch netting can shrink the traded delta -- both make
this holder's costs conservative; dust deltas (an absolute US$ floor)
depend on AUM and are not modelled; the cash buffer does not scale
the short (target is NAV times exposure on-chain too), it only moves
the liquidation boundary, which stays invisible at closes.

Historical, not a forecast and not a promise. Past regimes will not
repeat on schedule. No real money, no deploy: this reads public data.

Usage:
  python3 simulation/real_history.py --fetch   # refresh simulation/data/
  python3 simulation/real_history.py           # replay the committed snapshot
"""
import bisect
import csv
import io
import json
import statistics
import sys
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
PRICES_CSV = DATA / "btcusdt_spot_4h_close.csv"
FUNDING_CSV = DATA / "btcusdt_perp_funding_settled.csv"
START_MS = int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
STEP_MS = 4 * 3600 * 1000
STEPS_PER_WEEK = 42
WEEK_MS = 7 * 24 * 3600 * 1000
# Settlements are at least hourly and stamped at the hour plus
# milliseconds of venue jitter; five minutes absorbs the stamp
# without ever reaching the next settlement.
FUNDING_STAMP_TOLERANCE_MS = 5 * 60 * 1000
MINT_REDEEM_BPS = 10.0
MAKER_BPS = 1.5
STRESS_BPS = 9.5
BAND_BPS = 1000  # floored on-chain: deviationBpsInternal > 1000
# Third-party bytes are capped, not trusted (docs/PERFORMANCE.md): a
# 1000-bar kline page and a monthly funding archive are each well
# under a megabyte, so 16 MB is generous headroom, and a response or
# a decompressed archive past it is an error, never an unbounded read.
MAX_FETCH_BYTES = 16 * 1024 * 1024


def _read_capped(stream, what):
    data = stream.read(MAX_FETCH_BYTES + 1)
    if len(data) > MAX_FETCH_BYTES:
        raise ValueError(f"{what} exceeds {MAX_FETCH_BYTES} bytes; refusing it")
    return data


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "btcdown-research/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return _read_capped(r, url)


def fetch():
    DATA.mkdir(exist_ok=True)
    # Spot 4h klines, paginated, complete bars only.
    rows, t = [], START_MS
    now = int(datetime.now(timezone.utc).timestamp() * 1000)
    while t < now:
        url = ("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT"
               f"&interval=4h&limit=1000&startTime={t}")
        batch = json.loads(_get(url))
        if not batch:
            break
        rows += [(int(k[0]), float(k[4])) for k in batch if int(k[6]) < now]
        t = int(batch[-1][0]) + STEP_MS
        if len(batch) < 1000:
            break
    rows = sorted(dict(rows).items())
    with PRICES_CSV.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["open_time_ms", "close_usdt"]); w.writerows(rows)
    # Settled funding, monthly public archive (complete months only).
    fund, y, m = [], 2020, 1
    today = datetime.now(timezone.utc)
    while (y, m) < (today.year, today.month):
        url = (f"https://data.binance.vision/data/futures/um/monthly/fundingRate/"
               f"BTCUSDT/BTCUSDT-fundingRate-{y:04d}-{m:02d}.zip")
        try:
            z = zipfile.ZipFile(io.BytesIO(_get(url)))
            with z.open(z.namelist()[0]) as member:  # capped: no zip bomb
                text = _read_capped(member, url).decode()
            for row in csv.DictReader(io.StringIO(text)):
                fund.append((int(row["calc_time"]), float(row["last_funding_rate"])))
        except Exception as e:  # a missing month is reported, never filled in
            print(f"WARNING funding {y}-{m:02d} unavailable: {e}", file=sys.stderr)
        m += 1
        if m == 13:
            y, m = y + 1, 1
    fund = sorted(dict(fund).items())
    with FUNDING_CSV.open("w", newline="") as f:
        w = csv.writer(f); w.writerow(["calc_time_ms", "settled_rate"]); w.writerows(fund)
    print(f"prices {len(rows)} bars, funding {len(fund)} settlements -> {DATA}")


def _require_increasing(rows, what):
    """Refuse duplicate or out-of-order stamps loudly: shuffled prices
    would otherwise price a different history with no error
    (docs/PERFORMANCE.md, 2026-12-18). The committed snapshot is
    strictly increasing in both files, so this changes no result."""
    for (a, _), (b, _) in zip(rows, rows[1:], strict=False):
        if b <= a:
            raise ValueError(f"{what} stamps not strictly increasing: {a} then {b}")
    return rows


def load():
    with PRICES_CSV.open() as f:
        prices = [(int(r["open_time_ms"]), float(r["close_usdt"]))
                  for r in csv.DictReader(f)]
    with FUNDING_CSV.open() as f:
        funding = [(int(r["calc_time_ms"]), float(r["settled_rate"]))
                   for r in csv.DictReader(f)]
    _require_increasing(prices, "price")
    _require_increasing(funding, "funding")
    # Only the overlap: a price bar with no funding coverage is not evidence.
    lo, hi = funding[0][0], funding[-1][0]
    prices = [(t, p) for t, p in prices if lo - STEP_MS <= t <= hi]
    return prices, funding


def run(prices, funding, intelligence=False, cranks=True, trade_bps=MAKER_BPS):
    """One holder, NAV0 = 1 after the mint fee. Returns dict of outcomes.

    prices: [(open_ms, close)] 4h bars; the close of bar i is the price
    at open_ms + 4h. Funding settlements inside (prev_close, close],
    allowing FUNDING_STAMP_TOLERANCE_MS of stamp jitter past the hour,
    are applied on the notional in force at the bar close, before any
    crank at that close resizes it. Weekly epochs are wall-clock from
    the entry close, as on-chain, so a missing bar shifts nothing.
    """
    nav = 1.0 - MINT_REDEEM_BPS / 10_000
    p0 = prices[0][1]
    # Opening the 1x short is a traded delta like any other: the
    # adapter charges it (_chargeFee on every fill), so does this.
    # The target is the pre-fee NAV, as frozen on-chain; the fee lands
    # after the fill.
    exposure, qty = 1.0, nav / p0
    fees = nav * trade_bps / 10_000
    nav -= fees
    trades = 1
    nav_ref, p_trade, last_resize = nav, p0, p0
    entry = peak = trough = p0
    cut_trough = cut_at = None
    fund_total = 0.0
    weekly_settles = deviation_cranks = intelligence_cranks = 0
    intelligence_state_cranks = 0
    max_leverage = max_adverse = 0.0
    peak_nav, max_dd, min_nav = nav, 0.0, nav
    fund = sorted(funding)
    n_fund = len(fund)
    entry_close = prices[0][0] + STEP_MS
    next_epoch = entry_close + WEEK_MS
    # First settlement after the entry close (tolerance included), by
    # bisection: a late window over a long funding register used to
    # rescan every earlier settlement, once per run, so a report over
    # overlapping windows paid windows x funding (docs/PERFORMANCE.md).
    fi = bisect.bisect_right(fund, entry_close + FUNDING_STAMP_TOLERANCE_MS,
                             key=lambda x: x[0])

    def dead(t_close):
        return dict(ret=-1.0, max_dd=1.0, trades=trades, fees=fees,
                    funding=fund_total, dead_at=t_close, min_nav=0.0,
                    weekly_settles=weekly_settles,
                    deviation_cranks=deviation_cranks,
                    intelligence_cranks=intelligence_cranks,
                    intelligence_state_cranks=intelligence_state_cranks,
                    max_leverage=max_leverage, max_adverse=max_adverse)

    for i, (t_open, p) in enumerate(prices[1:], start=1):
        nav = nav_ref + qty * (p_trade - p)
        t_close = t_open + STEP_MS
        while fi < n_fund and fund[fi][0] <= t_close + FUNDING_STAMP_TOLERANCE_MS:
            got = qty * p * fund[fi][1]  # short receives positive funding
            nav += got; fund_total += got; fi += 1
        nav_ref, p_trade = nav, p
        if nav <= 0:
            return dead(t_close)
        # Liquidation distance at this close, before any crank resizes:
        # effective leverage and the rise since the last resize (the
        # emulated liquidation boundary is about +81% with no top-up,
        # docs/CALIBRATION.md). Intra-4h extremes stay invisible.
        if qty > 0:
            max_leverage = max(max_leverage, qty * p / nav)
            max_adverse = max(max_adverse, p / last_resize - 1.0)
        peak_nav = max(peak_nav, nav)
        max_dd = max(max_dd, 1.0 - nav / peak_nav)
        min_nav = min(min_nav, nav)
        # Epochs due, in O(1): the count is arithmetic, not a loop over
        # weeks -- one absurd timestamp in a price file (a CSV integer
        # has no practical bound) used to hang the engine for as many
        # iterations as the gap had weeks (docs/PERFORMANCE.md).
        epochs_due = ((t_close - next_epoch) // WEEK_MS + 1
                      if t_close >= next_epoch else 0)
        next_epoch += epochs_due * WEEK_MS
        weekly = epochs_due > 0
        target = exposure
        fresh = state_changed = False
        # The batch steps the state machine too (updateInternal at
        # settlement), so weekly-only intelligence still updates
        # weekly; the 4h cranks are what liveness adds.
        if intelligence and (cranks or weekly):
            state_changed = p > peak or p < trough
            peak, trough = max(peak, p), min(trough, p)
            fall = 1.0 - trough / peak
            for rise, exp in ((0.10, 0.50), (0.20, 0.0)):
                if p >= entry * (1 + rise):
                    target = min(target, exp)
            if fall >= 0.10:
                for rebound, exp in ((0.075, 0.50), (0.15, 0.0)):
                    if p >= trough * (1 + rebound) and exp < target:
                        target, cut_trough = exp, trough
            if cut_trough is not None and p <= cut_trough * 0.98:
                target, cut_trough = max(target, 1.0), None
            fresh = (weekly and exposure < 1.0 and cut_at is not None
                     and t_close - cut_at >= 4 * WEEK_MS) or \
                    (cut_trough is not None and fall >= 0.10 and p >= peak)
            if fresh:
                entry = peak = trough = p
                cut_trough = cut_at = None
                target = 1.0
            if target < exposure:
                cut_at = t_close
        deviation = cranks and int(abs(p - last_resize) * 10_000
                                   / last_resize) > BAND_BPS
        # On-chain calls under the simulated cadence (a maker ladder
        # can add finalize/retry per resize). One update per bar is
        # simulated: on a batch bar the settlement itself steps the
        # state machine, so no separate intelligence crank is counted
        # there (until 2026-12-18 it was, inflating the count by the
        # number of epochs). State cranks are the subset of the
        # intelligence cranks that moved an anchor, changed exposure
        # or reset the cycle -- a keeper who skips exactly the other
        # bars replicates this path, and one who skips a state bar
        # changes the anchors. The pure design only transacts when a
        # trigger actually fires. The last bar closes the position:
        # only its batch, if one is due, is a call.
        last = i == len(prices) - 1
        if intelligence and cranks and not weekly and not last:
            intelligence_cranks += 1
            if state_changed or fresh or target != exposure:
                intelligence_state_cranks += 1
        if weekly:
            weekly_settles += epochs_due
        elif deviation and target == exposure and not last:
            deviation_cranks += 1
        # The last bar is the redemption batch: the short closes
        # directly below, it is not first resized and then closed.
        if not last and (target != exposure or weekly or deviation):
            target_notional = target * nav  # pre-fee, as frozen on-chain
            delta = target_notional - qty * p
            if abs(delta) > 1e-12:
                fee = abs(delta) * trade_bps / 10_000
                fees += fee; nav -= fee; trades += 1
            if nav <= 0:  # the fill fee ate a near-dead NAV: dead,
                return dead(t_close)  # never a negative-quantity zombie
            qty, exposure = target_notional / p, target
            nav_ref, p_trade, last_resize = nav, p, p
    if qty > 0:  # redemption closes the holder's share of the short
        fee = qty * prices[-1][1] * trade_bps / 10_000
        fees += fee; nav -= fee; trades += 1
        if nav <= 0:
            return dead(prices[-1][0] + STEP_MS)
    nav *= 1.0 - MINT_REDEEM_BPS / 10_000  # redemption fee
    return dict(ret=nav - 1.0, max_dd=max_dd, trades=trades, fees=fees,
                funding=fund_total, dead_at=None, min_nav=min_nav,
                weekly_settles=weekly_settles,
                deviation_cranks=deviation_cranks,
                intelligence_cranks=intelligence_cranks,
                        intelligence_state_cranks=intelligence_state_cranks,
                max_leverage=max_leverage, max_adverse=max_adverse)


VARIANTS = {
    "pure (weekly+band)": dict(),
    "stop-only adopted": dict(intelligence=True),
    "no_crank weekly only": dict(cranks=False),
    "stop-only stress cost": dict(intelligence=True, trade_bps=STRESS_BPS),
}


def _fmt(t_ms):
    return datetime.fromtimestamp(t_ms / 1000, timezone.utc).strftime("%Y-%m-%d")


def report(prices, funding):
    print(f"REAL history {_fmt(prices[0][0])} .. {_fmt(prices[-1][0])} "
          f"({len(prices)} 4h bars, {len(funding)} settled funding payments)")
    print(f"BTC {prices[0][1]:,.0f} -> {prices[-1][1]:,.0f} "
          f"({prices[-1][1] / prices[0][1] - 1:+.1%}); mint/redeem 10bps each, "
          f"maker {MAKER_BPS}bps/delta (stress {STRESS_BPS}), band 10%, crank 4h\n")

    def window(label, sl):
        if len(sl) < STEPS_PER_WEEK:
            return
        btc = sl[-1][1] / sl[0][1] - 1
        cells = []
        for name, kw in VARIANTS.items():
            r = run(sl, funding, **kw)
            cells.append(f"{name} {r['ret']:+.1%}"
                         + (" DEAD" if r["dead_at"] else ""))
        print(f"{label:28} BTC {btc:+7.1%} | " + " | ".join(cells))

    print("== Calendar years (holder in on Jan 1, out on Dec 31) ==")
    years = sorted({datetime.fromtimestamp(t / 1000, timezone.utc).year
                    for t, _ in prices})
    for y in years:
        sl = [(t, p) for t, p in prices
              if datetime.fromtimestamp(t / 1000, timezone.utc).year == y]
        window(str(y), sl)

    print("\n== Named episodes ==")
    def between(a, b):
        lo = datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp() * 1000
        hi = datetime.fromisoformat(b).replace(tzinfo=timezone.utc).timestamp() * 1000
        return [(t, p) for t, p in prices if lo <= t < hi]
    for label, a, b in [
            ("2020-03 crash+rebound", "2020-03-01", "2020-05-01"),
            ("2021-05..07 crash", "2021-05-01", "2021-07-21"),
            ("2021-11..2022-11 bear", "2021-11-08", "2022-11-22"),
            ("2022-11..2024-03 bull", "2022-11-22", "2024-03-14"),
            ("2024-03..2024-10 sideways", "2024-03-14", "2024-10-15"),
            ("full history, buy&hold", "2020-01-01", "2100-01-01")]:
        window(label, between(a, b))

    print("\n== Rolling 26-week windows (weekly step), by what BTC did ==")
    n = 26 * STEPS_PER_WEEK
    buckets = {"fall (BTC <= -20%)": [], "sideways (-20%..+20%)": [],
               "rise (BTC >= +20%)": []}
    index_at = {t: i for i, (t, _) in enumerate(prices)}
    for s in range(0, len(prices) - n, STEPS_PER_WEEK):
        # End by wall clock, not bar count: a window crossing the
        # missing 2020-02-19 bar is 26 weeks, not 26 weeks plus 4h.
        end = index_at.get(prices[s][0] + 26 * WEEK_MS)
        if end is None:
            continue
        sl = prices[s:end + 1]
        btc = sl[-1][1] / sl[0][1] - 1
        key = ("fall (BTC <= -20%)" if btc <= -0.20 else
               "rise (BTC >= +20%)" if btc >= 0.20 else "sideways (-20%..+20%)")
        buckets[key].append((btc, {k: run(sl, funding, **kw)
                                   for k, kw in VARIANTS.items()}))
    for key, items in buckets.items():
        if not items:
            print(f"{key}: no windows"); continue
        print(f"\n{key}: {len(items)} windows, BTC median "
              f"{statistics.median(b for b, _ in items):+.1%}")
        for name in VARIANTS:
            rets = sorted(r[name]["ret"] for _, r in items)
            dead = sum(1 for _, r in items if r[name]["dead_at"])
            pos = sum(1 for x in rets if x > 0) / len(rets)
            print(f"  {name:22} median {statistics.median(rets):+7.1%}  "
                  f"worst {rets[0]:+7.1%}  best {rets[-1]:+7.1%}  "
                  f"positive {pos:.0%}  dead {dead}")
    print("\n== Liveness and liquidation distance (4h closes only) ==")
    print("Calls are the simulated cadence (maker ladders can add finalize/retry per "
          "resize); cranks are unpaid, so this is the incentive gap "
          "counted. Leverage/adverse are the worst close in any 26-week "
          "window, before that bar's crank; intra-4h extremes and the "
          "~+81% emulated liquidation boundary stay as named in "
          "docs/REAL_HISTORY.md.")
    every = [r for items in buckets.values() for _, r in items]
    for name in VARIANTS:
        calls = [r[name]["weekly_settles"] + r[name]["deviation_cranks"]
                 + r[name]["intelligence_cranks"] for r in every]
        print(f"  {name:22} calls/26w median {statistics.median(calls):.0f} "
              f"(max {max(calls)})  trades median "
              f"{statistics.median(r[name]['trades'] for r in every):.0f}  "
              f"worst leverage at a close "
              f"{max(r[name]['max_leverage'] for r in every):.2f}x  "
              f"worst rise since resize "
              f"{max(r[name]['max_adverse'] for r in every):+.1%}  "
              f"intelligence state cranks median "
              f"{statistics.median(r[name]['intelligence_state_cranks'] for r in every):.0f}")
    print("\nWindows overlap (weekly step over 26 weeks): counts are not "
          "independent samples. Historical, not a forecast.")


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    report(*load())
