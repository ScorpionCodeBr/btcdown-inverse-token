#!/usr/bin/env python3
"""
T28 — short via emprestimo on-chain com loop: a Tese 6 reaberta
sob o pacote secao 10 (colateral USDC).

A Tese 6 foi arquivada com razao no desenho original: com colateral
em BTC (long 1x), -1x exige short 2x, e um pool de emprestimo com
LTV ~80% so empresta 0,8x — net +0,2x, nao inverte (cenarios
16-17). A premissa que a T28 questiona e a do colateral: no pacote
secao 10 o colateral ja e USDC e o short e 1x o NAV. Nesse desenho
o emprestimo precisa ser so b = 1x o NAV (divida em BTC vendida por
USDC; NAV(P) = E*(1 + b - b*P/P0), delta -b). E o loop fecha a
conta de LTV: suprir E, tomar b*E em BTC, vender e suprir o produto
deixa colateral (1+b)*E contra divida b*E. O teto do loop e
Dmax = E*LTV/(1-LTV) (4x o NAV a LTV 80%, grade ilustrativa) —
b = 1 cabe com folga de LTV; quem morde e o limiar de liquidacao.

Mecanica modelada (semanal, NAV0 = US$ 90.000, 52 semanas, mesma
convencao das T20-T27): pacote = short perp 1x, maker 0,03%/semana,
funding +5,6%/ano sobre o NAV da ancora (plano US$ 93.708,98).
Variantes EMP-b: divida b em {1,0; 0,8; 0,5} reancorada toda semana
(custo de ajuste ilustrativo 0,03% do NAV, igual ao pacote), carry
liquido = rendimento do colateral suprido (1+b)*y_s menos custo da
divida b*y_b, pro-rata sobre o NAV da ancora. Grades ilustrativas,
NAO cotacoes: y_b = 5%/ano, y_s = 3%/ano; EMP-1.0-S0 zera y_s
(conservador: colateral sem rendimento). Liquidacao quando
P/P0 >= (1+b)*LT/b com LT = 80% ilustrativo (b=1: +60%; b=0,8:
+80%; b=0,5: +140% — contra +100% do pacote perp 1x). Ao liquidar,
a posicao fecha na fronteira (otimista: gap piora) menos bonus de
liquidacao ilustrativo de 5% sobre a divida, e o residual fica em
caixa sem reentrar (knock-out nomeado, primo da T22). Gap alem do
zero do NAV (P/P0 >= (1+b)/b) deixa residual zero (bad debt do
pool, nao do token).

Caminho extra: choque de taxa — y_b salta a 30%/ano por 4 semanas
(utilizacao no teto; grade ilustrativa) no plano. O pacote perp nao
sente; o EMP paga. O simetrico (funding virando contra o short, M8)
ja esta nas T20-T27 e nao e repetido aqui.

Ressalvas: caminhos a mao, sem historia real (M9); y_b/y_s/LT/bonus
sao grades ilustrativas sem fonte (nenhum pool cotado — LTV real de
USDC->wBTC, teto de emprestimo de wBTC disponivel e profundidade do
pool decidem a escala e nao estao medidos); fronteira otimista
(fechamento semanal, carry nao empurra a fronteira no modelo,
liquidacao parcial/close factor nao modelados); reancora semanal
exige recomprar/vender BTC toda semana (slippage nao modelado alem
dos 0,03%); resgate com divida aberta (desfazer loop pro-rata) nao
desenhado; risco de contrato/oraculo do pool e depeg do colateral
sao os da T22/T27 somados.
"""

import csv
import os

NAV0 = 90_000.0
SETTLE = 0.0003
FUNDING_ANNUAL = 0.056
LT = 0.80            # limiar de liquidacao ilustrativo
LIQ_BONUS = 0.05     # bonus do liquidante ilustrativo
BORROW_APY = 0.05    # grade ilustrativa, nao cotacao
SUPPLY_APY = 0.03    # grade ilustrativa, nao cotacao
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t28_emprestimo.csv")


def liq_boundary(b):
    """P/P0 em que o health factor cruza 1 (fronteira otimista)."""
    return (1.0 + b) * LT / b


def run_package(weekly):
    nav = NAV0
    for r in weekly:
        if 1.0 + r >= 2.0:
            return 0.0
        nav = nav * (1.0 - r) * (1.0 - SETTLE) \
            + nav * FUNDING_ANNUAL / 52.0
    return max(nav, 0.0)


def run_emp(weekly, b=1.0, borrow=BORROW_APY, supply=SUPPLY_APY,
            spike_weeks=None, spike_borrow=0.30):
    """NAV final do EMP-b; liquidacao fecha e o residual fica em caixa."""
    spike_weeks = spike_weeks or set()
    nav = NAV0
    for wk, r in enumerate(weekly, start=1):
        x = 1.0 + r
        if x >= liq_boundary(b):
            # Fecha na fronteira (otimista), nao no preco do gap;
            # se o gap passou do zero do NAV, residual e zero.
            xb = min(x, liq_boundary(b)) if x < (1.0 + b) / b else x
            residual = nav * (1.0 + b - b * xb - LIQ_BONUS * b * xb)
            return max(residual, 0.0)
        yb = spike_borrow if wk in spike_weeks else borrow
        carry = (supply * (1.0 + b) - yb * b) / 52.0
        nav = nav * (1.0 - b * r) * (1.0 - SETTLE) + nav * carry
        if nav <= 0.0:
            return 0.0
    return max(nav, 0.0)


def paths():
    flat = [0.0] * 52
    crash = [-0.10] * 13 + [0.0] * 39
    rally = [0.05] * 13 + [0.0] * 39
    volatile = [0.10, -0.10 / 1.10] * 26
    return [
        ("T28-A", "Flat 52w", flat, {}),
        ("T28-B", "Volatile +10%/-9.09% 52w", volatile, {}),
        ("T28-C", "Crash -10%/wk x13, flat", crash, {}),
        ("T28-D", "Rally +5%/wk x13, flat", rally, {}),
        ("T28-E", "Ambush +70% wk1, flat", [0.70] + [0.0] * 51, {}),
        ("T28-F", "Ambush +100% wk1, flat", [1.00] + [0.0] * 51, {}),
        ("T28-G", "Fast rally +10%/wk x7, flat",
         [0.10] * 7 + [0.0] * 45, {}),
        ("T28-H", "Flat, borrow spike 30% wk1-4", flat,
         {"spike_weeks": {1, 2, 3, 4}}),
        ("T28-I", "Slide -2%/wk x52", [-0.02] * 52, {}),
        ("T28-J", "Rally +2%/wk x52", [0.02] * 52, {}),
    ]


VARIANTS = [
    ("pacote", None),
    ("emp10", {"b": 1.0}),
    ("emp10_s0", {"b": 1.0, "supply": 0.0}),
    ("emp08", {"b": 0.8}),
    ("emp05", {"b": 0.5}),
]


def self_checks():
    flat = [0.0] * 52
    # Pacote conhecido das T20-T27.
    assert abs(run_package(flat) - 93_708.98) < 0.01
    # Referencia bruta do EMP-1.0 sem custos: -50% => 135k, +50% => 45k
    # (mesmo payoff do pacote; a Tese 6 nao alcancava porque o
    # colateral era BTC e o short precisava ser 2x).
    gross = dict(borrow=0.0, supply=0.0)
    global SETTLE
    saved, SETTLE = SETTLE, 0.0
    try:
        assert abs(run_emp([-0.50], b=1.0, **gross) - 135_000.0) < 0.01
        assert abs(run_emp([0.50], b=1.0, **gross) - 45_000.0) < 0.01
    finally:
        SETTLE = saved
    # Teto do loop a LTV 80%: Dmax = 4x o NAV — b=1 cabe.
    assert abs(0.80 / (1 - 0.80) - 4.0) < 1e-9
    # Fronteiras: EMP-1.0 liquida antes do pacote (+60% < +100%);
    # EMP-0.5 depois (+140%), mas com delta -0,5x.
    assert abs(liq_boundary(1.0) - 1.60) < 1e-9
    assert abs(liq_boundary(0.8) - 1.80) < 1e-9
    assert abs(liq_boundary(0.5) - 2.40) < 1e-9
    # Emboscada +70%: EMP-1.0 liquida na fronteira e guarda o
    # residual 0,32*NAV0 = 28.800 (knock-out com piso); gap +100%
    # zera o residual. EMP-0.5 nem liquida no +70%.
    assert abs(run_emp([0.70] + [0.0] * 51, b=1.0) - 28_800.0) < 0.01
    assert run_emp([1.00] + [0.0] * 51, b=1.0) == 0.0
    assert run_emp([0.70] + [0.0] * 51, b=0.5) > 28_800.0
    # Carry: sem rendimento do colateral, EMP-1.0 perde do pacote no
    # plano; choque de taxa piora o EMP e nao toca o pacote.
    assert run_emp(flat, b=1.0, supply=0.0) < run_emp(flat, b=1.0) \
        < run_package(flat)
    assert run_emp(flat, b=1.0, spike_weeks={1, 2, 3, 4}) \
        < run_emp(flat, b=1.0)


def main():
    self_checks()
    rows = []
    print(f"{'path':<38} | {'pacote':>11} | {'emp10':>11} | "
          f"{'emp10_s0':>11} | {'emp08':>11} | {'emp05':>11}")
    print("-" * 104)
    for key, label, weekly, kw in paths():
        out = {}
        for name, params in VARIANTS:
            out[name] = run_package(weekly) if params is None \
                else run_emp(weekly, **params, **kw)
        rows.append({"key": key, "path": label,
                     **{f"{name}_usd": f"{out[name]:.2f}"
                        for name, _ in VARIANTS}})
        print(f"{label:<38} | {out['pacote']:>11,.2f} | "
              f"{out['emp10']:>11,.2f} | {out['emp10_s0']:>11,.2f} | "
              f"{out['emp08']:>11,.2f} | {out['emp05']:>11,.2f}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved to {RESULTS_PATH}")
    print("\nFronteira de liquidacao (LT=80% ilustrativo): "
          "emp10 +60%, emp08 +80%, emp05 +140%, pacote +100%")
    print("Sensibilidade do plano ao carry (emp10, 52 sem):")
    for yb, ys in [(0.02, 0.01), (0.05, 0.03), (0.05, 0.0),
                   (0.10, 0.05), (0.10, 0.0)]:
        print(f"  borrow {yb:.0%}/ano, supply {ys:.0%}/ano: "
              f"US$ {run_emp([0.0] * 52, b=1.0, borrow=yb, supply=ys):,.2f}"
              f"  (pacote US$ {run_package([0.0] * 52):,.2f})")
    print("\nSelf-checks: OK (package flat US$ 93,708.98; EMP-1.0 gross "
          "-50%=>135k/+50%=>45k; loop cap 4x NAV at LTV 80%; "
          "boundaries +60/+80/+140% vs package +100%; +70% ambush "
          "residual 28,800, +100% gap zero; carry and rate spike drag)")


if __name__ == "__main__":
    main()
