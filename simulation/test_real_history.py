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
    # Flat, no funding: only mint+redeem fees (10bps each), no trades pay
    # (weekly resize delta is zero).
    r = run(bars([100] * 100), [])
    assert abs(r["ret"] - ((1 - 0.001) ** 2 - 1)) < 1e-9, r
    # Flat with positive funding: the short RECEIVES it.
    fund = [(2 * STEP_MS, 0.01)]
    r = run(bars([100] * 100), fund)
    assert r["funding"] > 0.009 and r["ret"] > 0.007, r
    # Steady fall inside one band step: NAV = 2 - P/P0 before fees.
    r = run(bars([100, 95, 95]), [])
    assert abs(r["ret"] - ((0.999 * 1.05) * 0.999 - 1)) < 1e-9, r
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
    assert run(jump, [])["trades"] >= 1 and run(jump, [], cranks=False)["trades"] == 0
    # Stress cost is never better than maker on the same path.
    w = bars([100 + (12 if i % 2 else 0) for i in range(200)])
    assert run(w, [], trade_bps=9.5)["ret"] <= run(w, [])["ret"]
    print("test_real_history: 8 checks OK (synthetic paths, arithmetic only)")


if __name__ == "__main__":
    main()
