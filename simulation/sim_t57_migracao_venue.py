#!/usr/bin/env python3
"""T57 — Venue migration window: delta 0 or delta -2.

Question: T27 prices splitting the short across venues and T50
prices margin trapped on a bridge, but nobody prices MOVING the
short from one venue/adapter to another while the vault is live
(adapter upgrade, venue exit, Tese 4 venue switch). The two legs
cannot be assumed simultaneous: close-first leaves delta 0 (cash,
no inverse exposure) during the gap; open-first leaves delta -2
(two 1x shorts) during the overlap and halves the death frontier
from +100% to +50%. Migrating in k tranches caps the delta error
at 1/k of NAV per unit BTC move, at fixed cost per tranche (T53)
and a longer total window. Piggybacking the scheduled weekly
settlement makes the proportional fee incremental-zero; a forced
mid-epoch migration pays close+open again.

Model (section-10 package: USDC collateral, short 1x, weekly
settlement, maker 0.03%/side, funding +5.6%/yr baseline):
  NAV0 = 90,000, supply 900 DOWN at US$ 100.
  NAV(delta, r) = max(NAV0 * (1 + delta*r), 0); target delta -1.
  Error = NAV - target NAV. Raw shortfall below zero is reported
  separately (who absorbs it is T51/insurance, not modelled).
  Move grades (+/-10%, +50%, +60%, +/-10%/day stuck) are
  illustrative, no source; whether any venue pair allows atomic
  close+open (same chain, synchronous fills) is M4 verification,
  not asserted here. Slippage, partial fills and mint/redeem
  flows during the window are out. Stdlib only. Self-checks at
  the end. Writes results_t57_migracao_venue.csv.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0
MAKER = 0.0003          # 0.03% per side (section-10 package)
FUNDING_YR = 0.056      # +5.6%/yr baseline, short receives


def nav(delta, r):
    return max(NAV0 * (1.0 + delta * r), 0.0)


def row(key, caso, delta, r, extra_usd=0.0):
    raw = NAV0 * (1.0 + delta * r) + extra_usd
    n = max(raw, 0.0)
    target = max(NAV0 * (1.0 - r), 0.0)
    return {
        "key": key,
        "caso": caso,
        "delta": round(delta, 4),
        "btc_move_pct": round(100.0 * r, 4),
        "nav_usd": round(n, 2),
        "nav_alvo_usd": round(target, 2),
        "erro_vs_alvo_usd": round(n - target, 2),
        "preco_down_usd": round(n / SUPPLY, 4),
        "shortfall_bruto_usd": round(max(-raw, 0.0), 2) or 0.0,
    }


def main():
    rows = []
    # Normal -1x reference and the two migration sequences, +/-10%
    rows.append(row("T57-A", "normal delta-1 BTC+10%", -1.0, 0.10))
    rows.append(row("T57-B", "fecha-antes gap delta0 BTC+10%", 0.0, 0.10))
    rows.append(row("T57-C", "fecha-antes gap delta0 BTC-10%", 0.0, -0.10))
    rows.append(row("T57-D", "abre-antes overlap delta-2 BTC+10%", -2.0, 0.10))
    rows.append(row("T57-E", "abre-antes overlap delta-2 BTC-10%", -2.0, -0.10))
    # Overlap halves the frontier: +50% zeroes, +60% shortfall
    rows.append(row("T57-F", "overlap delta-2 BTC+50% fronteira", -2.0, 0.50))
    rows.append(row("T57-G", "overlap delta-2 BTC+60%", -2.0, 0.60))
    # Tranches: one slice of 1/k in transit caps delta error at 1/k
    rows.append(row("T57-H", "tranches k=10 fecha delta-0.9 BTC+10%", -0.9, 0.10))
    rows.append(row("T57-I", "tranches k=10 abre delta-1.1 BTC+10%", -1.1, 0.10))
    rows.append(row("T57-J", "tranches k=4 fecha delta-0.75 BTC+10%", -0.75, 0.10))
    rows.append(row("T57-K", "tranches k=4 abre delta-1.25 BTC+10%", -1.25, 0.10))
    # Cost: mid-epoch pays close+open maker again; piggybacking the
    # scheduled weekly settlement is incremental-zero (BTC flat)
    fee = 2.0 * MAKER * NAV0
    rows.append(row("T57-L", "migracao meio-epoca taxa fecha+abre", -1.0, 0.0,
                    extra_usd=-fee))
    rows.append(row("T57-M", "migracao no settle semanal incremental", -1.0, 0.0))
    # Funding during 1 day of window (baseline +5.6%/yr, short
    # receives): gap forgoes it, overlap earns it twice
    fund_day = NAV0 * FUNDING_YR / 365.0
    rows.append(row("T57-N", "gap 1d funding perdido", 0.0, 0.0,
                    extra_usd=-fund_day))
    rows.append(row("T57-O", "overlap 1d funding dobrado", -2.0, 0.0,
                    extra_usd=fund_day))
    # Stuck window (second leg fails / venue halt): 7 days gap in a
    # crash, 4 days overlap/gap in a rally (before +50% liquidation)
    r_crash7 = 0.9 ** 7 - 1.0
    r_rally4 = 1.1 ** 4 - 1.0
    rows.append(row("T57-P", "gap preso 7d BTC-10%/dia", 0.0, r_crash7))
    rows.append(row("T57-Q", "overlap preso 4d BTC+10%/dia", -2.0, r_rally4))
    rows.append(row("T57-R", "gap preso 4d BTC+10%/dia", 0.0, r_rally4))
    # Atomic close+open (same chain, synchronous fills) = normal;
    # feasibility per venue pair is M4, not asserted
    rows.append(row("T57-S", "atomico fecha+abre BTC+10% (se viavel)", -1.0, 0.10))

    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    # Normal: 90,000 * 0.9 = 81,000, error zero
    assert by["T57-A"]["nav_usd"] == 81_000.0
    assert by["T57-A"]["erro_vs_alvo_usd"] == 0.0
    # Gap delta 0: NAV flat 90,000; +10% windfall vs target,
    # -10% misses 9,000 of the crash gain
    assert by["T57-B"]["nav_usd"] == 90_000.0
    assert by["T57-B"]["erro_vs_alvo_usd"] == 9_000.0
    assert by["T57-C"]["nav_alvo_usd"] == 99_000.0
    assert by["T57-C"]["erro_vs_alvo_usd"] == -9_000.0
    # Overlap delta -2: 72,000 / 108,000, error -/+9,000
    assert by["T57-D"]["nav_usd"] == 72_000.0
    assert by["T57-D"]["erro_vs_alvo_usd"] == -9_000.0
    assert by["T57-E"]["nav_usd"] == 108_000.0
    assert by["T57-E"]["erro_vs_alvo_usd"] == 9_000.0
    # Frontier halves: +50% zeroes (target 45,000); +60% raw
    # shortfall 18,000 below zero
    assert by["T57-F"]["nav_usd"] == 0.0
    assert by["T57-F"]["nav_alvo_usd"] == 45_000.0
    assert by["T57-G"]["shortfall_bruto_usd"] == 18_000.0
    assert by["T57-G"]["erro_vs_alvo_usd"] == -36_000.0
    # Tranches cap the error at NAV*|r|/k: k=10 -> 900, k=4 -> 2,250
    assert by["T57-H"]["nav_usd"] == 81_900.0
    assert by["T57-H"]["erro_vs_alvo_usd"] == 900.0
    assert by["T57-I"]["nav_usd"] == 80_100.0
    assert by["T57-I"]["erro_vs_alvo_usd"] == -900.0
    assert by["T57-J"]["erro_vs_alvo_usd"] == 2_250.0
    assert by["T57-K"]["erro_vs_alvo_usd"] == -2_250.0
    # Mid-epoch fee: 2 * 0.03% * 90,000 = 54; piggyback = 0
    assert by["T57-L"]["nav_usd"] == 89_946.0
    assert by["T57-L"]["erro_vs_alvo_usd"] == -54.0
    assert by["T57-M"]["erro_vs_alvo_usd"] == 0.0
    # Funding/day: 90,000 * 5.6% / 365 = 13.81 (rounded)
    assert by["T57-N"]["erro_vs_alvo_usd"] == -13.81
    assert by["T57-O"]["erro_vs_alvo_usd"] == 13.81
    # Stuck gap 7d crash: target 90,000 * (2 - 0.9^7) = 136,953.28
    assert by["T57-P"]["nav_usd"] == 90_000.0
    assert abs(by["T57-P"]["nav_alvo_usd"] - 136_953.28) < 0.01
    assert abs(by["T57-P"]["erro_vs_alvo_usd"] + 46_953.28) < 0.01
    # Stuck overlap 4d rally: cum +46.41%, NAV 90,000*(1-2*0.4641)
    # = 6,462.00 vs target 48,231.00; stuck gap keeps 90,000
    assert by["T57-Q"]["nav_usd"] == 6_462.0
    assert by["T57-Q"]["nav_alvo_usd"] == 48_231.0
    assert by["T57-Q"]["erro_vs_alvo_usd"] == -41_769.0
    assert by["T57-R"]["erro_vs_alvo_usd"] == 41_769.0
    # Atomic = normal, if feasible
    assert by["T57-S"]["nav_usd"] == by["T57-A"]["nav_usd"]
    # Split-margin leg check (text): 45,000 margin vs 90,000
    # notional per leg zeroes at r = +50% (mm = 0)
    assert 45_000.0 - 90_000.0 * 0.50 == 0.0

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t57_migracao_venue.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)
    print("self-checks OK ->", out)


if __name__ == "__main__":
    main()
