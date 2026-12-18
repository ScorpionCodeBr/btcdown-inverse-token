#!/usr/bin/env python3
"""Unit tests for the real-history engine. Paths here are SYNTHETIC and
labelled as such: they pin arithmetic and rule wiring only, never
market claims (those come from simulation/data/ via real_history.py).
Run: python3 simulation/test_real_history.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from real_history import STEP_MS, run  # noqa: E402


def bars(prices):
    return [(i * STEP_MS, float(p)) for i, p in enumerate(prices)]


def main():
    # Flat, no funding: mint+redeem (10bps each) plus the opening and
    # closing traded deltas (1.5bps each) -- both were missing until
    # 2026-12-17; weekly resize delta is zero, so exactly 2 trades.
    r = run(bars([100] * 100), [])
    assert abs(r["ret"] - ((1 - 0.001) ** 2 * (1 - 0.00015) ** 2 - 1)) < 1e-9, r
    assert r["trades"] == 2 and r["fees"] > 0, r
    # Flat with positive funding: the short RECEIVES it.
    fund = [(2 * STEP_MS, 0.01)]
    r = run(bars([100] * 100), fund)
    assert r["funding"] > 0.009 and r["ret"] > 0.007, r
    # Steady fall inside one band step: NAV = 2 - P/P0 before fees;
    # the close pays 1.5bps on the shrunken notional, not on NAV.
    r = run(bars([100, 95, 95]), [])
    nav0 = 0.999 * (1 - 0.00015)
    assert abs(r["ret"] - ((nav0 * 1.05 - nav0 * 0.95 * 0.00015) * 0.999 - 1)) < 1e-9, r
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
    # (anchors move even in the quiet band), the pure design only on
    # triggers; no-crank never deviation-cranks.
    flat = bars([100] * 200)
    r = run(flat, [], intelligence=True)
    assert r["intelligence_cranks"] == 199 and r["intelligence_state_cranks"] == 0
    r = run(flat, [])
    assert r["intelligence_cranks"] == 0 and r["deviation_cranks"] == 0
    assert r["weekly_settles"] == 4, r
    assert run(jump, [], cranks=False)["deviation_cranks"] == 0
    # Liquidation distance is measured before the crank resizes: a
    # +12% bar shows leverage 1.12/0.88 and adverse +12%, not 1x.
    r = run(jump, [])
    assert abs(r["max_adverse"] - 0.12) < 1e-9 and r["max_leverage"] > 1.27, r
    print("test_real_history: 11 checks OK (synthetic paths, arithmetic only)")


if __name__ == "__main__":
    main()
