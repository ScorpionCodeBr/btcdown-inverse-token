#!/usr/bin/env python3
"""Tese 74 -- DOWN como reserva anti-liquidacao de emprestimo BTC.

Quem tomou USD emprestado contra BTC nao teme o retorno medio:
teme o preco de liquidacao. A T39 mediu hedge de carteira, a T68
o DOWN como colateral de loop; ninguem mediu a reserva de
emergencia de um tomador: capital extra C guardado para, no
estresse, pagar a divida e afastar a liquidacao. Tres formas de
guardar C: caixa, mais BTC de colateral, ou DOWN vendido no
estresse para repagar.

Setup (grades ilustrativas, sem fonte -- medir e M4): 1 BTC a
US$ 90.000 de colateral, divida L = US$ 45.000 (LTV 50%),
limiar de liquidacao LT = 75% (sem reserva, liquida a
US$ 60.000, -33,3%). Choque de um dia para P, reserva deployada
repagando divida (caixa/DOWN) ou ja dentro do colateral (BTC):

    caixa:  P* = (L - C) / LT
    +BTC:   P* = L / (LT * (1 + C/P0))
    DOWN:   reserva vale C*(2 - P/P0); P* = (L - 2C)/(LT - C/P0)

Com C = L/2 a reserva em DOWN vale L quando P -> 0 num dia: o
preco de liquidacao vai a zero com metade do capital que o
caixa precisaria para repagar tudo. O preco desse seguro e o
arrasto na alta e o decay no lateral (T72/T73), e a reserva
FORA do protocolo nao entra no LTV: sem keeper/escrow que
repague sozinho, o bot de liquidacao pode agir antes (bonus de
liquidacao grade 5% sobre a divida). DOWN bruto (funding,
custos internos, desconto T40/T62 fora). Sem serie real (M9),
sem deploy, sem dinheiro real.
"""
import csv
import os

P0 = 90_000.0
L = 45_000.0
LT = 0.75
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def p_star_cash(c, debt=L):
    return max(debt - c, 0.0) / LT


def p_star_btc(c, debt=L):
    return debt / (LT * (1 + c / P0))


def p_star_down(c, debt=L):
    if debt - 2 * c <= 0:
        return 0.0
    return (debt - 2 * c) / (LT - c / P0)


# A -- preco de liquidacao apos deploy da reserva, choque de 1 dia
for i, c in enumerate([11_250.0, 18_000.0, 22_500.0], 1):
    add(f"T74-A{i}", f"C=US${c:,.0f} caixa: preco liquidacao US$ (extra=queda %)",
        p_star_cash(c), p_star_cash(c) / P0 - 1)
    add(f"T74-A{i}b", f"C=US${c:,.0f} +BTC colateral: preco liquidacao US$ (extra=queda %)",
        p_star_btc(c), p_star_btc(c) / P0 - 1)
    add(f"T74-A{i}c", f"C=US${c:,.0f} DOWN: preco liquidacao US$ (extra=queda %)",
        p_star_down(c), p_star_down(c) / P0 - 1)

# B -- patrimonio (equity) em caminhos, C = US$ 22.500 (= L/2)
C = 22_500.0
paths = {
    "queda -50% 1d": [-0.50],
    "alta +50% 1d": [0.50],
    "crash -10%/d x10": [-0.10] * 10,
    "rally +10%/d x10": [0.10] * 10,
    "lateral volatil 30d": [0.10, -1 / 11] * 15,
}
for i, (name, rs) in enumerate(paths.items(), 1):
    p = P0
    factor = 1.0
    p_min = P0
    for r in rs:
        p *= 1 + r
        factor *= 1 - r
        p_min = min(p_min, p)
    eq_cash = p - L + C
    eq_down = p - L + C * factor
    eq_btc = (1 + C / P0) * p - L
    add(f"T74-B{i}", f"{name}: equity reserva DOWN US$ (extra=fator DOWN)",
        eq_down, factor)
    add(f"T74-B{i}b", f"{name}: equity reserva caixa US$ (extra=BTC final US$)",
        eq_cash, p)
    add(f"T74-B{i}c", f"{name}: equity +BTC US$ (extra=BTC minimo US$)",
        eq_btc, p_min)

# C -- decay da reserva antes do choque: lateral volatil, depois -50% 1d
for i, days in enumerate([30, 90], 1):
    factor = (0.9 * (1 + 1 / 11)) ** (days / 2)  # +10% / -9,09%
    reserve = C * factor
    after = reserve * 1.5          # dia de -50%: DOWN rende +50%
    debt_after = max(L - after, 0.0)
    ltv_after = debt_after / (P0 / 2)
    add(f"T74-C{i}", f"lateral {days}d: reserva DOWN US$ (extra=fator)",
        reserve, factor)
    add(f"T74-C{i}b", f"lateral {days}d + choque -50%: divida apos repagar US$ (extra=LTV apos)",
        debt_after, ltv_after)

# D -- juros da divida comem a cobertura: L cresce 8%/ano (grade), 1 ano
l1 = L * 1.08
add("T74-D1", "divida apos 1 ano a 8% US$ (extra=C necessario = L/2 US$)",
    l1, l1 / 2)
add("T74-D2", "C=22.500 DOWN apos 1 ano de juros: preco liquidacao US$ (extra=queda %)",
    p_star_down(C, l1), p_star_down(C, l1) / P0 - 1)
add("T74-D3", "C=22.500 caixa apos 1 ano de juros: preco liquidacao US$ (extra=queda %)",
    p_star_cash(C, l1), p_star_cash(C, l1) / P0 - 1)

# E -- a reserva fora do protocolo nao entra no LTV: corrida com o bot
# BTC -40% num dia: P=54.000, LTV do protocolo 83,3% > LT, mas a
# reserva DOWN vale 22.500*1,4 = 31.500. Repagar antes: equity
# 54.000-45.000+31.500. Liquidado antes (bonus grade 5% da divida
# sai do colateral): residual 54.000-47.250 + reserva.
p = P0 * 0.6
reserve = C * (2 - p / P0)
eq_deploy = p - L + reserve
eq_liquidated = max(p - L * 1.05, 0.0) + reserve
add("T74-E1", "BTC -40% 1d: LTV protocolo sem deploy (extra=reserva DOWN US$)",
    L / p, reserve)
add("T74-E2", "BTC -40%: equity repagando antes US$ (extra=LTV apos repagar)",
    eq_deploy, (L - reserve) / p)
add("T74-E3", "BTC -40%: equity liquidado antes US$ (extra=custo da corrida US$)",
    eq_liquidated, eq_deploy - eq_liquidated)

# self-checks
assert p_star_down(L / 2) == 0.0                      # C = L/2 cobre tudo
assert abs(p_star_cash(22_500.0) - 30_000.0) < 1e-9
assert abs(p_star_down(11_250.0) - 36_000.0) < 1e-9
assert abs(p_star_btc(22_500.0) - 48_000.0) < 1e-9
# crash -10%x10: fator DOWN 1,1^10 e equity confere a mao
f = 1.1 ** 10
assert abs((P0 * 0.9 ** 10 - L + C * f) - 44_739.35) < 1.0
# lateral 30d: fator (0,9*12/11)^15
assert abs((0.9 * 12 / 11) ** 15 - 0.7590) < 1e-3
# corrida: custo = bonus de 5% sobre a divida
assert abs((eq_deploy - eq_liquidated) - 0.05 * L) < 1e-9

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t74_reserva_antiliquidacao.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao", "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
