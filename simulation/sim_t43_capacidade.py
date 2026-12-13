#!/usr/bin/env python3
"""
T43 — Capacidade e teto de mint: o -1x sobrevive ao proprio
sucesso?

Premissa questionada: o custo de execucao por token e constante
em qualquer tamanho de vault. Todas as teses anteriores precificam
o pacote section-10 (short 1x, colateral USDC, lote semanal) a
partir de um NAV de US$ 90.000: settle maker 0,03%/semana
(-1,55%/ano) e funding +5,6%/ano (taxa de 2026). Mas a liquidacao
semanal negocia o nocional inteiro do short (1x o NAV) duas vezes
(fecha e reabre). Impacto de mercado cresce com o tamanho do
trade: na lei da raiz quadrada usual,

    impacto_bps_por_trade = A * sqrt(trade / ADV)

com A = 50 bps e ADV = US$ 2 bi/dia — GRADES ilustrativas sem
fonte (medir impacto e ADV da venue escolhida e o M4); a
sensibilidade A = 25/100 bps vai na tabela. O arrasto semanal de
impacto e 2 trades x impacto sobre o NAV; o anual compoe 52
semanas. Pergunta: a partir de que NAV o impacto sozinho come o
funding inteiro (+5,6%/ano)? E o que um teto de mint protege e
custa?

Variantes de politica, avaliadas com demanda de US$ 90 mi:
- SEM_TETO: o vault cresce ate a demanda; todos pagam o impacto
  do tamanho final.
- TETO_25M / TETO_10M: mint fecha no teto; quem esta dentro paga
  o impacto do teto; a demanda excedente fica fora (rejeitada ou
  em fila — a fila e desenho, nao numero).
O holder de referencia tem US$ 90.000 e fica 52 semanas planas
(BTC parado: so carry — funding - settle - impacto). Linha de
crash: semana de -50% com o impacto da liquidacao seguinte
(trade de 1,5x o NAV inicial, NAV pos-crash) cobrado uma vez.

Caveats: funding constante nao cai com a participacao do vault
no open interest (um short grande deprime o funding que recebe —
segundo canal de capacidade, nao modelado, M8); ADV constante
(no estresse o ADV some justamente quando o trade e maior);
impacto simetrico e sem recuperacao de preco entre fechar e
reabrir; grades A/ADV decidem o nivel — o que a tese entrega e a
forma (arrasto ~ sqrt(NAV)) e o parametro que falta medir.
"""

import csv
import math
import os

HOLDER = 90_000.0
FUNDING = 0.056          # /ano sobre o nocional 1x (taxa de 2026)
SETTLE_WEEK = 0.0003     # maker semanal do pacote section-10
ADV = 2_000_000_000.0    # grade ilustrativa, sem fonte (M4)
A_BPS = 50.0             # grade ilustrativa, sem fonte (M4)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t43_capacidade.csv")


def impact_bps(trade, a_bps=A_BPS, adv=ADV):
    return a_bps * math.sqrt(trade / adv)


def weekly_drag(nav, a_bps=A_BPS):
    """Arrasto semanal de impacto: 2 trades do nocional 1x."""
    return 2.0 * impact_bps(nav, a_bps) / 10_000.0


def annual_impact_drag(nav, a_bps=A_BPS):
    return 1.0 - (1.0 - weekly_drag(nav, a_bps)) ** 52


def flat_year_holder(nav, a_bps=A_BPS):
    """US$ 90.000, 52 semanas planas: funding - settle - impacto."""
    weekly = (1.0 + FUNDING / 52.0) * (1.0 - SETTLE_WEEK) \
        * (1.0 - weekly_drag(nav, a_bps))
    return HOLDER * weekly ** 52


R_TYP = 0.10  # |r| semanal tipico (grade): tamanho do ajuste delta


def weekly_drag_delta(nav, r=R_TYP):
    """Ajuste so do delta (cf. T20): trade = |r| x NAV, nao o
    nocional inteiro. Arrasto = fracao negociada x impacto."""
    return 2.0 * r * impact_bps(r * nav) / 10_000.0


def flat_year_holder_delta(nav):
    weekly = (1.0 + FUNDING / 52.0) * (1.0 - SETTLE_WEEK) \
        * (1.0 - weekly_drag_delta(nav))
    return HOLDER * weekly ** 52


def crash_week_holder(nav):
    """Semana de -50%: NAV x1,5 menos o impacto de liquidar o
    short pos-crash (trade de 1,5x o NAV inicial, 2 trades)."""
    drag = 2.0 * impact_bps(1.5 * nav) / 10_000.0
    return HOLDER * 1.5 * (1.0 - drag)


def breakeven_nav(a_bps=A_BPS):
    """NAV em que o arrasto anual de impacto = funding (5,6%)."""
    # 1-(1-w)^52 = FUNDING  =>  w = 1-(1-FUNDING)^(1/52)
    w = 1.0 - (1.0 - FUNDING) ** (1.0 / 52.0)
    bps = w * 10_000.0 / 2.0
    return ADV * (bps / a_bps) ** 2


# (key, rotulo, NAV do vault)
ROWS = [
    ("T43-A", "NAV US$ 90 mil (referencia)", 90_000.0),
    ("T43-B", "NAV US$ 900 mil", 900_000.0),
    ("T43-C", "NAV US$ 9 mi", 9_000_000.0),
    ("T43-D", "NAV US$ 25 mi", 25_000_000.0),
    ("T43-E", "NAV US$ 90 mi (demanda)", 90_000_000.0),
    ("T43-F", "NAV US$ 900 mi", 900_000_000.0),
]


def main():
    # Self-checks
    assert impact_bps(0.0) == 0.0
    assert annual_impact_drag(90_000.0) < annual_impact_drag(9_000_000.0) \
        < annual_impact_drag(900_000_000.0), "arrasto nao cresce com NAV"
    be = breakeven_nav()
    assert abs(annual_impact_drag(be) - FUNDING) < 1e-9, \
        f"breakeven nao fecha: {annual_impact_drag(be)}"
    # Sensibilidade: A dobra => NAV de breakeven cai 4x (sqrt).
    assert abs(breakeven_nav(100.0) - be / 4.0) < 1.0
    assert abs(breakeven_nav(25.0) - be * 4.0) < 1.0
    # Sem impacto (NAV -> 0) o ano plano reproduz o pacote: ~+4,0%.
    assert abs(flat_year_holder(1.0) - 93_708.98) < 60.0, \
        f"ano plano sem impacto: {flat_year_holder(1.0):,.2f}"
    # Delta negocia menos: arrasto menor em qualquer NAV > 0, e a
    # razao e r*sqrt(r) = 0,0316 a r=10% (forma, nao grade).
    assert weekly_drag_delta(90_000_000.0) < weekly_drag(90_000_000.0)
    ratio = weekly_drag_delta(90_000_000.0) / weekly_drag(90_000_000.0)
    assert abs(ratio - R_TYP ** 1.5) < 1e-12, ratio
    # Teto >= demanda = sem teto (identidade).
    assert flat_year_holder(min(90_000_000.0, 90_000_000.0)) \
        == flat_year_holder(90_000_000.0)

    print("T43 — capacidade: impacto da liquidacao semanal vs tamanho do vault")
    print(f"Grades: impacto = {A_BPS:.0f} bps x sqrt(trade/ADV), "
          f"ADV = US$ {ADV/1e9:.0f} bi/dia (ilustrativo, M4); "
          f"funding +{FUNDING*100:.1f}%/ano; settle 0,03%/semana")
    print(f"NAV de breakeven (impacto anual = funding): US$ {be:,.0f} "
          f"(A=25: US$ {breakeven_nav(25.0):,.0f}; "
          f"A=100: US$ {breakeven_nav(100.0):,.0f})")
    header = (f"{'caso':<30} | {'impacto/trade':>13} | {'arrasto/ano':>11} | "
              f"{'holder ano plano':>16} | {'holder crash-50%':>16}")
    print(header)
    print("-" * len(header))
    out = []
    for key, label, nav in ROWS:
        bps = impact_bps(nav)
        drag = annual_impact_drag(nav)
        flat = flat_year_holder(nav)
        crash = crash_week_holder(nav)
        print(f"{label:<30} | {bps:>10.2f} bps | {drag*100:>10.2f}% | "
              f"{flat:>16,.2f} | {crash:>16,.2f}")
        out.append({
            "key": key, "caso": label, "nav_usd": f"{nav:.0f}",
            "impacto_bps_trade": f"{bps:.4f}",
            "arrasto_impacto_ano_pct": f"{drag*100:.4f}",
            "arrasto_a25_pct": f"{annual_impact_drag(nav, 25.0)*100:.4f}",
            "arrasto_a100_pct": f"{annual_impact_drag(nav, 100.0)*100:.4f}",
            "holder_ano_plano_usd": f"{flat:.2f}",
            "holder_crash50_usd": f"{crash:.2f}",
            "holder_ano_plano_delta_usd": f"{flat_year_holder_delta(nav):.2f}",
        })

    print("\nPoliticas com demanda de US$ 90 mi (holder de US$ 90 mil, ano plano):")
    for label, cap in [("SEM_TETO (90 mi)", 90_000_000.0),
                       ("TETO_25M", 25_000_000.0),
                       ("TETO_10M", 10_000_000.0)]:
        fora = max(90_000_000.0 - cap, 0.0)
        print(f"  {label:<18} holder US$ {flat_year_holder(cap):>12,.2f} | "
              f"demanda fora do vault: US$ {fora:,.0f}")
        out.append({
            "key": "T43-" + label.split()[0], "caso": label,
            "nav_usd": f"{cap:.0f}",
            "impacto_bps_trade": f"{impact_bps(cap):.4f}",
            "arrasto_impacto_ano_pct": f"{annual_impact_drag(cap)*100:.4f}",
            "arrasto_a25_pct": f"{annual_impact_drag(cap, 25.0)*100:.4f}",
            "arrasto_a100_pct": f"{annual_impact_drag(cap, 100.0)*100:.4f}",
            "holder_ano_plano_usd": f"{flat_year_holder(cap):.2f}",
            "holder_crash50_usd": f"{crash_week_holder(cap):.2f}",
            "holder_ano_plano_delta_usd": f"{flat_year_holder_delta(cap):.2f}",
        })

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print(f"\nSalvo em {RESULTS_PATH}")


if __name__ == "__main__":
    main()
