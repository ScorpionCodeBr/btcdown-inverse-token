#!/usr/bin/env python3
"""
T37 — coortes / serie transitoria: quem entra no meio da epoca
compra -1x?

Premissa questionada: um unico DOWN fungivel, uma unica ancora para
todos. O pacote section-10 resolve com lote semanal (mint/resgate
so na reancora), mas qualquer mint continuo — e as T17/T23/T35/T36
todas registram "mint/resgate com L != 1 nao modelado (coortes)" —
entrega ao entrante a alavancagem derivada da epoca, nao -1x: se o
BTC ja subiu r1 desde a ancora, o incumbente tem equity
E1 = 90.000*(1-r1) e L = (1+r1)/(1-r1) (+50% -> 3x; -50% ->
0,333x). O entrante que poe US$ 90.000 no token fungivel (o vault
abre short novo de US$ 90.000 ao preco corrente) compra a media
ponderada L_eff = (q_old*P1 + 90.000)/(E1 + 90.000), e de quebra
dilui o L do incumbente em direcao a 1x sem ele pedir.

Variantes (entrante poe US$ 90.000 apos o movimento r1 da epoca;
segue o movimento r2 ate o fim da epoca; depois 50 semanas planas
com reancora semanal — funding +5,6%/ano sobre o nocional, settle
maker 0,03% em cada reancora, convencao das T20-T36):
- FUNGIVEL: mint continuo no token unico, claim pro-rata do
  agregado (short novo so para o dinheiro novo).
- TRANSITORIA: coorte com ancora propria (-1x exato desde a
  entrada) que se funde ao token fungivel na reancora seguinte,
  quando as ancoras coincidem — fragmentacao dura no maximo uma
  epoca, nao e serie permanente. Custo: settle extra de 0,03%
  sobre o aporte + US$ 5 fixos por coorte (grade da T27, nao
  cotacao; em aporte de US$ 900 os US$ 5 ja sao 0,56%).
- LOTE: espera a reancora (pacote section-10): caixa parado
  durante r2, entra -1x no lote. Honesto, mas nao e mint continuo.
- VINTAGE: coorte permanente sem custo modelado (teto teorico da
  transitoria; fragmentacao de liquidez secundaria fora do modelo).

Morte se equity <= 0 no fim da epoca (pico intra-epoca fora do
modelo: fronteiras otimistas). O incumbente tambem e medido: no
fungivel a entrada alheia muda o L dele; na transitoria/lote, nao.
Caminhos a mao, sem historia real (M9): a distribuicao de r1 no
momento em que as pessoas de fato entram decide o tamanho disto.
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
APORTE = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
FIXO_COORTE = 5.0
SEMANAS_PLANAS = 50
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t37_coortes.csv")
VARIANTS = ["fungivel", "transitoria", "lote", "vintage"]


def grow_flat(equity, weeks=SEMANAS_PLANAS):
    """Semanas planas com reancora: funding sobre nocional = equity."""
    for _ in range(weeks):
        equity = equity * (1.0 - SETTLE) + equity * FUNDING / 52.0
    return equity


def epoch_end(equity, notional, r2):
    """Fim da epoca: PnL do short + funding da semana - settle."""
    equity = equity - notional * r2
    if equity <= 0.0:
        return 0.0
    funding = notional * FUNDING / 52.0
    return equity * (1.0 - SETTLE) + funding


def run(r1, r2, variant):
    """Valor final do aporte de US$ 90.000 do entrante."""
    p1 = P0 * (1.0 + r1)
    e1 = NAV0 * (1.0 - r1)          # equity do incumbente
    q_old_usd = P0 * (p1 / P0)      # nocional do short antigo = 1 BTC
    if variant == "fungivel":
        agg_e = e1 + APORTE
        agg_q = q_old_usd + APORTE  # short novo so p/ dinheiro novo
        share = APORTE / agg_e
        end = epoch_end(agg_e, agg_q, r2)
        return grow_flat(end * share)
    if variant in ("transitoria", "vintage"):
        aporte = APORTE
        if variant == "transitoria":
            aporte = APORTE * (1.0 - SETTLE) - FIXO_COORTE
        end = epoch_end(aporte, aporte, r2)
        return grow_flat(end)
    if variant == "lote":
        return grow_flat(APORTE)    # caixa parado durante r2
    raise ValueError(variant)


def incumbent(r1, r2, variant):
    """Valor final do incumbente (comecou com US$ 90.000 na ancora)."""
    p1 = P0 * (1.0 + r1)
    e1 = NAV0 * (1.0 - r1)
    q_old_usd = p1
    if variant == "fungivel":
        agg_e = e1 + APORTE
        agg_q = q_old_usd + APORTE
        end = epoch_end(agg_e, agg_q, r2)
        return grow_flat(end * e1 / agg_e)
    # transitoria/lote/vintage: entrada alheia nao toca o incumbente
    return grow_flat(epoch_end(e1, q_old_usd, r2))


def l_eff(r1):
    e1 = NAV0 * (1.0 - r1)
    return (P0 * (1.0 + r1) + APORTE) / (e1 + APORTE)


SCENARIOS = [
    ("T37-A", "Entra plano, depois -10%", 0.0, -0.10),
    ("T37-B", "Entra apos +50%, continua +50%", 0.50, 0.50),
    ("T37-C", "Entra apos +50%, reverte -33,3%", 0.50, -1.0 / 3.0),
    ("T37-D", "Entra apos -50%, continua -50%", -0.50, -0.50),
    ("T37-E", "Entra apos -50%, rebote +90%", -0.50, 0.90),
    ("T37-F", "Entra apos +10%, emboscada +90%", 0.10, 0.90),
    ("T37-G", "Entra apos -10%, continua -10%", -0.10, -0.10),
    ("T37-H", "Entra apos +10%, reverte -9,09%", 0.10, -0.10 / 1.10),
    ("T37-I", "Entra apos +50%, depois plano", 0.50, 0.0),
    ("T37-J", "Entra apos -30%, rebote +42,9%", -0.30, 0.30 / 0.70),
]


def main():
    # Self-checks: entrada plana -> fungivel = vintage (L_eff = 1);
    # L_eff nos extremos; aritmetica manual dos casos B e E antes
    # do crescimento plano; lote nao depende de r1/r2.
    assert abs(l_eff(0.0) - 1.0) < 1e-12
    assert abs(l_eff(0.50) - 225_000.0 / 135_000.0) < 1e-12   # 1,667x
    assert abs(l_eff(-0.50) - 135_000.0 / 225_000.0) < 1e-12  # 0,6x
    assert abs(run(0.0, -0.10, "fungivel")
               - run(0.0, -0.10, "vintage")) < 0.01
    # B: agregado 135 mil, nocional 225 mil, +50% -> 22,5 mil;
    # entrante tem 2/3 -> 15 mil no fim da epoca (antes do plano).
    assert abs(epoch_end(135_000.0, 225_000.0, 0.50)
               - (22_500.0 * 0.9997 + 225_000.0 * 0.056 / 52)) < 0.01
    assert abs(run(0.50, 0.50, "lote") - run(-0.50, 0.90, "lote")) < 0.01
    assert run(0.50, 0.50, "fungivel") < run(0.50, 0.50, "vintage")
    assert run(-0.50, 0.90, "fungivel") > run(-0.50, 0.90, "vintage")

    rows = []
    print(f"{'cenario (entrante US$ 90 mil)':<38} | "
          + " | ".join(f"{v:>11}" for v in VARIANTS)
          + f" | {'L_eff':>6}")
    print("-" * 104)
    for key, label, r1, r2 in SCENARIOS:
        vals = {v: run(r1, r2, v) for v in VARIANTS}
        rows.append({
            "key": key, "scenario": label,
            **{f"{v}_usd": f"{vals[v]:.2f}" for v in VARIANTS},
            "l_eff": f"{l_eff(r1):.4f}",
            "incumbente_fungivel_usd": f"{incumbent(r1, r2, 'fungivel'):.2f}",
            "incumbente_intocado_usd": f"{incumbent(r1, r2, 'lote'):.2f}",
        })
        print(f"{label:<38} | "
              + " | ".join(f"{vals[v]:>11,.2f}" for v in VARIANTS)
              + f" | {l_eff(r1):>6.3f}")
    print("\nIncumbente (US$ 90 mil na ancora): fungivel vs intocado")
    for key, label, r1, r2 in SCENARIOS:
        print(f"{label:<38} | {incumbent(r1, r2, 'fungivel'):>11,.2f} | "
              f"{incumbent(r1, r2, 'lote'):>11,.2f}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResultados em {RESULTS_PATH}")


if __name__ == "__main__":
    main()
