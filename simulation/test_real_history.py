#!/usr/bin/env python3
"""Unit tests for the real-history engine. Paths here are SYNTHETIC and
labelled as such: they pin arithmetic and rule wiring only, never
market claims (those come from simulation/data/ via real_history.py).
Run: python3 simulation/test_real_history.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from real_history import (FUNDING_STAMP_TOLERANCE_MS, STEP_MS, WEEK_MS,  # noqa: E402
                          _require_increasing, run)


def bars(prices):
    return [(i * STEP_MS, float(p)) for i, p in enumerate(prices)]


def main():
    # Flat inside one week, no funding: mint+redeem (10bps each) plus
    # the opening and closing traded deltas (1.5bps each) -- both were
    # missing until 2026-12-17. The target is the pre-fee NAV, as
    # frozen on-chain, so the close pays 1.5bps on the full 0.999
    # notional, not on the post-fee NAV.
    r = run(bars([100] * 10), [])
    assert abs(r["ret"] - (0.999 ** 2 * (1 - 2 * 0.00015) - 1)) < 1e-9, r
    assert r["trades"] == 2 and r["fees"] > 0, r
    # Flat with positive funding: the short RECEIVES it.
    fund = [(2 * STEP_MS, 0.01)]
    r = run(bars([100] * 100), fund)
    assert r["funding"] > 0.009 and r["ret"] > 0.007, r
    # Steady fall inside one band step: NAV = 2 - P/P0 before fees;
    # the close pays 1.5bps on the shrunken notional, not on NAV.
    r = run(bars([100, 95, 95]), [])
    assert abs(r["ret"] - ((0.999 * 1.05 - 0.999 * 0.00015
                            - 0.999 * 0.95 * 0.00015) * 0.999 - 1)) < 1e-9, r
    # +100% gap with no crank in between: dead, honestly.
    r = run(bars([100, 200, 200]), [])
    assert r["ret"] == -1.0 and r["dead_at"], r
    # Stop-only cuts a rise: +30% in steps loses strictly less than pure.
    rise = bars([100 + i for i in range(31)] + [130] * 60)
    assert run(rise, [], intelligence=True)["ret"] > run(rise, [])["ret"]
    # ...and a V (fall, rebound, renewed fall) can make it miss the fall:
    # the real-history tail, pinned so nobody re-sells stops as free.
    v = bars([100 - i for i in range(21)] + [80 + i for i in range(1, 13)]
             + [92 - i for i in range(1, 23)] + [70] * 40)
    assert run(v, [], intelligence=True)["ret"] < run(v, [])["ret"]
    # Deviation crank trades intra-week; no-crank does not.
    jump = bars([100, 112] + [112] * 20)
    assert run(jump, [])["trades"] == 3  # open, deviation resize, close
    assert run(jump, [], cranks=False)["trades"] == 2  # open and close only
    # Stress cost is never better than maker on the same path.
    w = bars([100 + (12 if i % 2 else 0) for i in range(200)])
    assert run(w, [], trade_bps=9.5)["ret"] <= run(w, [])["ret"]
    # Liveness counters: the intelligence crank transacts every 4h bar
    # (anchors move even in the quiet band), except batch bars -- the
    # settlement steps the state machine itself, so counting a crank
    # there too would double-count one simulated update -- and the
    # closing bar. The pure design only transacts on triggers;
    # no-crank never deviation-cranks.
    flat = bars([100] * 200)
    r = run(flat, [], intelligence=True)
    assert r["intelligence_cranks"] == 199 - 4 - 1, r
    assert r["intelligence_state_cranks"] == 0
    r = run(bars([100] * (26 * 42 + 1)), [], intelligence=True)
    assert (r["intelligence_cranks"], r["weekly_settles"]) == (1066, 26), r
    r = run(flat, [])
    assert r["intelligence_cranks"] == 0 and r["deviation_cranks"] == 0
    assert r["weekly_settles"] == 4, r
    assert run(jump, [], cranks=False)["deviation_cranks"] == 0
    # Liquidation distance is measured before the crank resizes: a
    # +12% bar shows leverage 1.12/0.88 and adverse +12%, not 1x.
    r = run(jump, [])
    assert abs(r["max_adverse"] - 0.12) < 1e-9 and r["max_leverage"] > 1.27, r
    # Funding stamp jitter (audit 2026-12-18): venues stamp a
    # settlement milliseconds past the hour. Jittered or exact, the
    # settlement at a close belongs to that close, on the notional in
    # force before its crank; the entry settlement is never received
    # and the exit settlement never dropped.
    flat10 = bars([100] * 10)
    assert run(flat10, [(10 * STEP_MS + 2, 0.01)])["funding"] > 0.009
    assert run(flat10, [(1 * STEP_MS + 2, 0.01)])["funding"] == 0.0
    exact = run(jump, [(2 * STEP_MS, 0.003)])["funding"]
    assert run(jump, [(2 * STEP_MS + 2, 0.003)])["funding"] == exact
    assert abs(exact - 0.999 * 1.12 * 0.003) < 1e-12  # pre-resize notional
    # The band is the contract's floored bps: +10.005% floors to 1000
    # and does not trigger, +10.01% does.
    assert run(bars([100, 110.005] + [110.005] * 20), [])["trades"] == 2
    assert run(bars([100, 110.01] + [110.01] * 20), [])["trades"] == 3
    # A fill fee larger than a near-dead NAV is death, never a
    # negative-quantity zombie that a later moonshot revives, and a
    # redemption can never return less than -100%.
    r = run(bars([100, 199.99, 10000] + [10000] * 10), [])
    assert r["ret"] == -1.0 and r["dead_at"], r
    assert run(bars([100, 199.99]), [])["ret"] == -1.0
    # Wall-clock epochs: one missing bar inside two weeks still
    # settles both epochs (an index cadence settled one).
    gapped = [b for i, b in enumerate(bars([100] * 85)) if i != 10]
    assert run(gapped, [])["weekly_settles"] == 2
    # Forward register hygiene (2026-12-18), synthetic and offline --
    # no collection, no network, the real register is never touched.
    import tempfile
    import forward_measurement as f
    # The pre-fixed dates are the pre-fixed dates.
    assert [d for d, _, _ in f.READINGS] == ["2027-01-14", "2027-03-11",
                                             "2027-06-17"]
    # A late reading is sliced at its date: bars closing after it and
    # later funding cannot leak in, while a settlement stamped
    # milliseconds past the final close still belongs to that close.
    end = 10 * STEP_MS
    series = bars([100] * 10 + [50] * 10)  # a crash after the date
    fund = [(end + 2, 0.01), (end + STEP_MS, 0.50)]
    sp, sf = f.slice_to(series, fund, end)
    assert len(sp) == 10 and sf == [(end + 2, 0.01)]
    assert run(sp, sf)["ret"] == run(bars([100] * 10), [(end + 2, 0.01)])["ret"]
    assert run(series, fund)["ret"] != run(sp, sf)["ret"]  # extra calendar differs
    # Gaps are found in both series, jitter and all: a missing funding
    # hour is named, never silently a zero rate.
    assert f.missing_price_bars([0, STEP_MS, 3 * STEP_MS]) == [2 * STEP_MS]
    assert f.missing_price_bars([STEP_MS], start_ms=0) == [0]
    hours = [0, f.HOUR_MS + 3, 3 * f.HOUR_MS + 47]
    assert f.missing_funding_hours(hours) == [2 * f.HOUR_MS]
    assert f.missing_funding_hours([]) == [] and f.missing_price_bars([]) == []
    # Writes are atomic: the new register replaces the old whole, and
    # no temp file is left behind.
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "register.csv"
        f._write(path, ["t", "v"], {1: 1.0})
        f._write(path, ["t", "v"], {2: 2.0, 1: 1.0})
        assert path.read_text().splitlines() == ["t,v", "1,1.0", "2,2.0"]
        assert not list(Path(d).glob("*.tmp"))
    # Pathological cost (2026-12-18, docs/PERFORMANCE.md). Epochs due
    # are arithmetic, not a loop over weeks: a trillion-week gap (one
    # absurd CSV timestamp) settles exactly that many epochs, at once
    # -- the old loop ran one iteration per week of gap.
    assert run([(0, 100.0), (10**12 * WEEK_MS, 100.0)],
               [])["weekly_settles"] == 10**12
    # Funding entry is found by bisection, boundary exact: a settlement
    # at the entry close plus the stamp tolerance is the entry's and is
    # never received; one millisecond later it belongs to the holder.
    tol = FUNDING_STAMP_TOLERANCE_MS
    assert run(flat10, [(STEP_MS + tol, 0.01)])["funding"] == 0.0
    assert run(flat10, [(STEP_MS + tol + 1, 0.01)])["funding"] > 0.009
    # Gap enumeration refuses an absurd span loudly instead of building
    # a list of hundreds of millions of missing bars; honest spans are
    # unchanged (asserted above).
    for absurd in (lambda: f.missing_price_bars([0, 10**15]),
                   lambda: f.missing_funding_hours([0, 10**15])):
        try:
            absurd()
        except ValueError:
            pass
        else:
            raise AssertionError("absurd gap span was enumerated")
    # Input integrity: duplicate or shuffled stamps are refused loudly,
    # never priced as a different history in silence.
    assert _require_increasing([(0, 1.0), (1, 2.0)], "price")
    for bad in ([(0, 1.0), (0, 2.0)], [(2, 1.0), (1, 2.0)]):
        try:
            _require_increasing(bad, "price")
        except ValueError:
            pass
        else:
            raise AssertionError("non-increasing stamps accepted")
    print("test_real_history: 25 checks OK (synthetic paths, arithmetic only)")


if __name__ == "__main__":
    main()
