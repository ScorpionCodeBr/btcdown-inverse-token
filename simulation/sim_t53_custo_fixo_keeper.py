#!/usr/bin/env python3
"""T53 — Fixed cost per settlement lot (gas + keeper) and minimum NAV.

Question: every cost priced so far is proportional to NAV/notional
(position fee, funding, slippage, mint/redeem fee). The fixed cost of
executing one settlement lot -- gas for the rebalance transaction(s)
plus the keeper's minimum take -- is recorded in the repo as
"unmodeled" (simulation/README Limitations; T23/T26/T35 caveats) and
never priced. A fixed cost does not scale down with a small vault:
drag = lots_per_year * F / NAV. This script prices it.

F grades (USD per lot, NO source in repo -- illustrative grid, M4
must measure gas on the chosen chain and the keeper market):
  0.50  cheap L2, self-run keeper
  5     L2 normal / modest keeper margin
  50    expensive L2 congestion or paid keeper
  500   L1 congestion / keeper with real margin

Frequencies: monthly (12, T17), weekly package (52, section-10),
daily (365, current design), 7 staggered weekly tranches (364, T23).
NAV scales: 90k (model vault, 1 BTC), 900k, 9M.
Also: keeper reward of 0.1% of NAV per lot (T35 grade) vs F -- if
reward < F nobody shows up (liveness, T35); and the user's fixed
gas for mint+redeem vs ticket size.

Flat BTC path isolates the fixed cost: NAV after 1 year of lots =
NAV - lots*F (deducted from NAV); years to zero = NAV/(lots*F).
Stdlib only. Self-checks at the end. Writes
results_t53_custo_fixo_keeper.csv next to this file.
"""

import csv
import os

NAV0 = 90_000.0
REWARD_PCT = 0.001      # keeper reward grade: 0.1% of NAV per lot (T35)
DRAG_TARGET = 0.001     # 0.10%/year drag budget for NAV-minimum
FEE = 0.001             # mint/redeem fee 0.10% (contract default)


def row(key, caso, lotes_ano, f, nav):
    custo_anual = lotes_ano * f
    return {
        "key": key,
        "caso": caso,
        "lotes_ano": lotes_ano,
        "custo_fixo_usd": f,
        "nav_usd": nav,
        "custo_anual_usd": round(custo_anual, 2),
        "drag_anual_pct": round(100.0 * custo_anual / nav, 4),
        "nav_1ano_flat_usd": round(nav - custo_anual, 2),
        "anos_ate_zero": round(nav / custo_anual, 2) if custo_anual else "",
        "nav_min_drag_0_1pct_usd": round(lotes_ano * f / DRAG_TARGET, 2),
        "nav_min_recompensa_usd": round(f / REWARD_PCT, 2),
        "recompensa_lote_usd": round(REWARD_PCT * nav, 2),
    }


def main():
    rows = [
        # Weekly package (52 lots/yr) at model NAV, F grid
        row("T53-A", "semanal F=0.50 NAV=90k", 52, 0.50, NAV0),
        row("T53-B", "semanal F=5 NAV=90k", 52, 5.0, NAV0),
        row("T53-C", "semanal F=50 NAV=90k", 52, 50.0, NAV0),
        row("T53-D", "semanal F=500 NAV=90k", 52, 500.0, NAV0),
        # Frequency at same F: daily and T23 tranches vs weekly
        row("T53-E", "diario F=5 NAV=90k", 365, 5.0, NAV0),
        row("T53-F", "diario F=50 NAV=90k", 365, 50.0, NAV0),
        row("T53-G", "tranches7 F=5 NAV=90k", 364, 5.0, NAV0),
        row("T53-H", "mensal F=50 NAV=90k", 12, 50.0, NAV0),
        # Scale: same weekly F=50 at 10x and 100x NAV
        row("T53-I", "semanal F=50 NAV=900k", 52, 50.0, 900_000.0),
        row("T53-J", "semanal F=50 NAV=9M", 52, 50.0, 9_000_000.0),
        row("T53-K", "semanal F=500 NAV=900k", 52, 500.0, 900_000.0),
        # User side: mint+redeem fixed gas (2 tx) vs ticket.
        # lotes_ano=2, nav_usd column carries the ticket.
        row("T53-L", "usuario ida-volta F=5 ticket=100", 2, 5.0, 100.0),
        row("T53-M", "usuario ida-volta F=5 ticket=1000", 2, 5.0, 1_000.0),
        row("T53-N", "usuario ida-volta F=50 ticket=1000", 2, 50.0, 1_000.0),
        row("T53-O", "usuario ida-volta F=50 ticket=10000", 2, 50.0, 10_000.0),
    ]
    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    # Reference example untouched when F=0 (fixed cost is additive)
    assert NAV0 * 1.5 == 135_000.0 and NAV0 * 0.5 == 45_000.0
    # Weekly F=50 at 90k: 2,600/yr = 2.8889% drag, NAV 87,400 flat
    assert by["T53-C"]["custo_anual_usd"] == 2_600.0
    assert abs(by["T53-C"]["drag_anual_pct"] - 2.8889) < 1e-4
    assert by["T53-C"]["nav_1ano_flat_usd"] == 87_400.0
    # Weekly F=500: 26,000/yr, zero in 3.46 years flat
    assert by["T53-D"]["custo_anual_usd"] == 26_000.0
    assert abs(by["T53-D"]["anos_ate_zero"] - 3.46) < 0.01
    # Daily F=5 costs ~7x weekly F=5 (365/52)
    assert abs(by["T53-E"]["custo_anual_usd"]
               / by["T53-B"]["custo_anual_usd"] - 365 / 52) < 1e-9
    # T23 tranches (364 lots) ~= daily lot count at same F
    assert by["T53-G"]["lotes_ano"] == 364
    assert abs(by["T53-G"]["custo_anual_usd"] - 1_820.0) < 1e-9
    # NAV minimum for 0.10%/yr drag, weekly F=50: 2.6M
    assert by["T53-C"]["nav_min_drag_0_1pct_usd"] == 2_600_000.0
    # Keeper reward 0.1% of 90k = 90/lot: covers F=50, not F=500
    assert by["T53-C"]["recompensa_lote_usd"] == 90.0
    assert by["T53-C"]["recompensa_lote_usd"] > 50.0
    assert by["T53-D"]["recompensa_lote_usd"] < 500.0
    assert by["T53-D"]["nav_min_recompensa_usd"] == 500_000.0
    # Scale kills drag linearly: 100x NAV -> drag/100
    assert abs(by["T53-J"]["drag_anual_pct"]
               - by["T53-C"]["drag_anual_pct"] / 100) < 1e-4
    # User: round-trip F=5 on US$100 ticket = 10% before any fee;
    # mint+redeem fees alone are 0.2% of ticket
    assert by["T53-L"]["drag_anual_pct"] == 10.0
    assert abs(2 * FEE * 100 - 0.2) < 1e-9
    # Break-even ticket where round-trip gas = round-trip fee:
    # 2F = 2*FEE*ticket -> ticket = F/FEE = 1000F
    assert 5.0 / FEE == 5_000.0 and 50.0 / FEE == 50_000.0

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t53_custo_fixo_keeper.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("T53 fixed cost per lot (gas+keeper), flat BTC")
    for r in rows:
        print(f"{r['key']} {r['caso']:<38} custo/ano "
              f"US$ {r['custo_anual_usd']:>10,.2f}  drag "
              f"{r['drag_anual_pct']:>8.4f}%  NAVmin(0.1%) "
              f"US$ {r['nav_min_drag_0_1pct_usd']:>12,.0f}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
