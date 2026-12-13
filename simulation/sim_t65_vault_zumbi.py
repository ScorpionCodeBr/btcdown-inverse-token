#!/usr/bin/env python3
"""T65 -- Mass exit leaves a zombie vault: who pays the fixed cost?

Question: every proportional cost scales down when holders redeem,
but the fixed cost per settlement batch F (gas + keeper minimum,
T53) does not. If a fraction f of supply redeems, the remaining
holders inherit the same F on a NAV shrunk by (1-f). The 0.10%
redeem fee stays in the NAV (it benefits the remainers), but how
many weeks of F does it pre-fund? At what exit fraction does the
0.1%-of-NAV keeper reward (T35 grade) stop covering F, so nobody
shows up to rebalance? And what exit fee would internalize one
year of fixed costs for the remainers (swing pricing, T30)?

Model: NAV0 = US$ 90,000, weekly batch (section-10 package),
F grades from T53 (US$ 0.50 / 5 / 50 per batch, illustrative, no
source in repo -- measuring is M4), redeem fee 10 bps retained in
NAV, keeper reward grade 0.1% of NAV per batch (T35), BTC flat
(isolates the fixed cost). Hand arithmetic, stdlib only.
Self-checks at the end. Writes results_t65_vault_zumbi.csv.
"""

import csv
import os

NAV0 = 90_000.0
BATCHES = 52            # weekly settlement (section-10 package)
FEE_BPS = 10            # redeem fee, retained in NAV
KEEPER_PCT = 0.001      # 0.1% of NAV per batch (T35 grade)


def remaining_nav(f):
    """NAV after fraction f redeems: (1-f)*NAV0 plus the retained
    fee f*NAV0*fee (the fee stays in the vault for remainers)."""
    return (1.0 - f) * NAV0 + f * NAV0 * FEE_BPS / 10_000.0


def drag_pct(f, fixed):
    """Annual fixed-cost drag on the remaining NAV, in %."""
    return 100.0 * BATCHES * fixed / remaining_nav(f)


def years_to_zero(f, fixed):
    """BTC flat: years until fixed costs alone drain the NAV."""
    return remaining_nav(f) / (BATCHES * fixed)


def fee_weeks(f, fixed):
    """Weeks of fixed cost pre-funded by the retained redeem fee."""
    return f * NAV0 * FEE_BPS / 10_000.0 / fixed


def internalizing_fee_bps(f, fixed, years=1.0):
    """Exit fee (bps on the redeemed amount) that pre-funds `years`
    of fixed costs for the remainers."""
    return 10_000.0 * years * BATCHES * fixed / (f * NAV0)


def row(key, caso, valor, extra=0.0):
    return {"key": key, "caso": caso,
            "valor_usd": round(valor, 6), "extra": round(extra, 6)}


def main():
    rows = []
    exits = (0.0, 0.5, 0.9, 0.99, 0.999)
    # (a) Remaining NAV and annual drag at F=5/week, per exit grade.
    for i, f in enumerate(exits):
        rows.append(row(f"T65-A{i+1}",
                        f"saida f={f}: NAV restante US$ "
                        f"(extra=drag fixo %/ano, F=5 semanal)",
                        remaining_nav(f), drag_pct(f, 5.0)))
    # (b) Years to zero (BTC flat) at F=5, per exit grade.
    for i, f in enumerate(exits):
        rows.append(row(f"T65-B{i+1}",
                        f"saida f={f}: anos p/ custo fixo zerar o NAV "
                        f"(F=5, extra=NAV restante)",
                        years_to_zero(f, 5.0), remaining_nav(f)))
    # (c) Retained fee vs fixed cost: weeks pre-funded at F=5.
    for i, f in enumerate((0.5, 0.9, 0.99, 0.999)):
        rows.append(row(f"T65-C{i+1}",
                        f"saida f={f}: taxa retida US$ "
                        f"(extra=semanas de F=5 pre-financiadas)",
                        f * NAV0 * FEE_BPS / 10_000.0, fee_weeks(f, 5.0)))
    # (d) Keeper liveness: reward 0.1% of remaining NAV vs F.
    # Reward covers F while remaining NAV >= 1000*F; exit fraction
    # where it stops covering, per F grade (fee retained approx.
    # ignored in the threshold solve, exact formula below).
    for i, fixed in enumerate((0.5, 5.0, 50.0)):
        # remaining_nav(f) = NAV0*(1 - 0.999f) = 1000*F
        f_star = (1.0 - 1000.0 * fixed / NAV0) / 0.999
        rows.append(row(f"T65-D{i+1}",
                        f"F={fixed}: saida maxima p/ recompensa keeper "
                        f"0,1% cobrir F (extra=NAV restante no limiar)",
                        f_star, remaining_nav(f_star)))
    # (e) Internalizing exit fee: bps on redeemed amount to
    # pre-fund 1 year of F=5 for the remainers.
    for i, f in enumerate((0.5, 0.9, 0.99, 0.999)):
        rows.append(row(f"T65-E{i+1}",
                        f"saida f={f}: taxa de saida internalizante "
                        f"bps (1 ano de F=5, extra=taxa atual bps)",
                        internalizing_fee_bps(f, 5.0), float(FEE_BPS)))
    # (f) Sequential exits: three holders of 1/3 each; drag faced
    # by the last one after the other two leave (f=2/3) vs the
    # drag if all stayed; and the last holder alone at f=0.99
    # paying F=50 (congested/paid keeper grade).
    rows.append(row("T65-F1",
                    "ultimo de 3 (f=2/3 saiu): drag %/ano F=5 "
                    "(extra=drag se ninguem saisse)",
                    drag_pct(2.0 / 3.0, 5.0), drag_pct(0.0, 5.0)))
    rows.append(row("T65-F2",
                    "saida f=0,99 com F=50: drag %/ano "
                    "(extra=anos p/ zerar, BTC parado)",
                    drag_pct(0.99, 50.0), years_to_zero(0.99, 50.0)))
    # (g) Wind-down floor: NAV below which drag exceeds the whole
    # proportional package cost (-1.55%/yr, section 10), per F.
    for i, fixed in enumerate((0.5, 5.0, 50.0)):
        floor = BATCHES * fixed / 0.0155
        rows.append(row(f"T65-G{i+1}",
                        f"F={fixed}: NAV piso onde drag fixo = 1,55%/ano "
                        f"(extra=saida f que leva o NAV0 ao piso)",
                        floor, (1.0 - floor / NAV0) / 0.999))

    for r in rows:
        print(f"{r['key']:<8} {r['caso']:<58} {r['valor_usd']:>14,.4f}  extra={r['extra']:.4f}")

    # Self-checks (hand values).
    assert abs(remaining_nav(0.0) - 90_000.0) < 1e-9
    assert abs(remaining_nav(0.9) - 9_081.0) < 1e-9
    assert abs(remaining_nav(0.99) - 989.1) < 1e-9
    assert abs(drag_pct(0.0, 5.0) - 0.288889) < 1e-6
    assert abs(drag_pct(0.99, 5.0) - 26.286) < 1e-3
    assert abs(years_to_zero(0.99, 5.0) - 3.804) < 1e-3
    assert abs(fee_weeks(0.99, 5.0) - 17.82) < 1e-9
    assert abs(internalizing_fee_bps(0.99, 5.0) - 29.18) < 1e-2
    f_star5 = (1.0 - 1000.0 * 5.0 / NAV0) / 0.999
    assert abs(remaining_nav(f_star5) - 5_000.0) < 1e-6
    assert abs(f_star5 - 0.94539) < 1e-5
    # Drag multiplies by ~1/(1-f): exit 90% -> ~10x the drag.
    assert 9.9 < drag_pct(0.9, 5.0) / drag_pct(0.0, 5.0) < 10.0
    print("self-checks OK")

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t65_vault_zumbi.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["key", "caso", "valor_usd", "extra"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
