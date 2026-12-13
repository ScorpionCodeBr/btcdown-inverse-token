#!/usr/bin/env python3
"""T61 -- Anchor phase: where the daily boundary falls decides.

Question: BTC trades 24/7, so the "day" of a daily -1x token is an
arbitrary clock choice (e.g. 00:00 UTC). No thesis prices the phase
of that boundary. The same BTC round trip gives different DOWN
outcomes depending on whether the excursion and its reversion fall
inside one anchor day or straddle the boundary: +50% then -33.3%
back inside one day leaves DOWN at US$ 100, split at the peak it
leaves US$ 66.67; -50% then +100% back inside one day leaves
US$ 100, split at the trough the second day is a +100% day and DOWN
is wiped out (US$ 0) even though BTC ends where it started. The
crash-then-revert split is strictly worse than the spike-then-
revert split at the same size. Staggering N sub-vaults/cohorts at
different phases (stylised: one cohort straddles, the rest see the
round trip inside their day) dilutes the phase loss toward the
inside outcome, at the cost of N keeper lots (T53) and fragmented
liquidity (T40). A uniform-phase expectation for an excursion of
duration h hours (probability h/24 the boundary falls inside it)
prices the same risk without staggering.

Model: DOWN0 = US$ 100, daily factor max(0, 1 - r) for BTC daily
return r (NAV = 2*P0 - P), gross of funding/fees. Hand paths, no
real history (M9); the uniform-phase and one-of-N-straddles
assumptions are illustrative, not measured. Stdlib only.
Self-checks at the end. Writes results_t61_fase_ancora.csv.
"""

import csv
import os

PRICE0 = 100.0


def factor(r):
    return max(0.0, 1.0 - r)


def split_spike(x):
    """BTC +x then reverts (-x/(1+x)), boundary at the peak."""
    return PRICE0 * factor(x) * factor(-x / (1.0 + x))


def split_crash(y):
    """BTC -y then reverts (+y/(1-y)), boundary at the trough."""
    return PRICE0 * factor(-y) * factor(y / (1.0 - y))


def row(key, caso, preco, extra=0.0):
    return {"key": key, "caso": caso,
            "preco_down_usd": round(preco, 4),
            "extra": round(extra, 4)}


def main():
    rows = [row("T61-A", "ida e volta dentro do dia (qualquer tamanho)", PRICE0)]
    # Split at the extreme, spike vs crash, three sizes.
    for i, x in enumerate((0.20, 0.3333, 0.50)):
        rows.append(row(f"T61-B{i+1}", f"spike +{x:.1%} e reversao, corte no topo",
                        split_spike(x)))
    for i, y in enumerate((0.20, 1 / 3, 0.50)):
        rows.append(row(f"T61-C{i+1}", f"crash -{y:.1%} e reversao, corte no fundo",
                        split_crash(y)))
    # Ten repeated split spikes compound; one split crash at -50% ends it.
    rows.append(row("T61-D", "10 spikes +50% cortados no topo",
                    PRICE0 * (split_spike(0.50) / PRICE0) ** 10))
    # Staggered cohorts: 1 of N straddles, rest inside (stylised).
    for n in (2, 4, 24):
        rows.append(row(f"T61-E{n}", f"{n} coortes defasadas, spike +50%",
                        ((n - 1) * PRICE0 + split_spike(0.50)) / n,
                        extra=n))
        rows.append(row(f"T61-F{n}", f"{n} coortes defasadas, crash -50%",
                        ((n - 1) * PRICE0 + split_crash(0.50)) / n,
                        extra=n))
    # Uniform phase: excursion of h hours, P(cut inside) = h/24.
    for h in (2, 6, 12):
        p = h / 24.0
        rows.append(row(f"T61-G{h}", f"fase uniforme, excursao {h}h, spike +50% esperado",
                        (1 - p) * PRICE0 + p * split_spike(0.50),
                        extra=100.0 * p))
        rows.append(row(f"T61-H{h}", f"fase uniforme, excursao {h}h, crash -50% esperado",
                        (1 - p) * PRICE0 + p * split_crash(0.50),
                        extra=100.0 * p))

    by = {r["key"]: r for r in rows}
    # --- self-checks (hand values) ---
    assert by["T61-A"]["preco_down_usd"] == 100.0
    assert abs(by["T61-B1"]["preco_down_usd"] - 93.3333) < 0.001   # .8*1.1667
    assert abs(by["T61-B3"]["preco_down_usd"] - 66.6667) < 0.001   # .5*1.3333
    assert abs(by["T61-C1"]["preco_down_usd"] - 90.0) < 0.001      # 1.2*.75
    assert abs(by["T61-C2"]["preco_down_usd"] - 66.6667) < 0.001   # 1.3333*.5
    assert by["T61-C3"]["preco_down_usd"] == 0.0                   # 1.5*0
    assert abs(by["T61-D"]["preco_down_usd"] - 1.7342) < 0.001     # (2/3)^10*100
    assert abs(by["T61-E2"]["preco_down_usd"] - 83.3333) < 0.001
    assert by["T61-F2"]["preco_down_usd"] == 50.0
    assert abs(by["T61-E4"]["preco_down_usd"] - 91.6667) < 0.001
    assert by["T61-F4"]["preco_down_usd"] == 75.0
    assert abs(by["T61-E24"]["preco_down_usd"] - 98.6111) < 0.001
    assert abs(by["T61-F24"]["preco_down_usd"] - 95.8333) < 0.001
    assert abs(by["T61-G2"]["preco_down_usd"] - 97.2222) < 0.001
    assert abs(by["T61-H2"]["preco_down_usd"] - 91.6667) < 0.001
    assert abs(by["T61-G12"]["preco_down_usd"] - 83.3333) < 0.001
    assert by["T61-H12"]["preco_down_usd"] == 50.0
    # Crash split is never better than spike split at the same size.
    for b, c in (("T61-B1", "T61-C1"), ("T61-B3", "T61-C3")):
        assert by[c]["preco_down_usd"] <= by[b]["preco_down_usd"]

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t61_fase_ancora.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print("self-checks OK ->", out)


if __name__ == "__main__":
    main()
