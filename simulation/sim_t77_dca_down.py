#!/usr/bin/env python3
"""Tese 77 -- DCA em DOWN: aportes periodicos contra aporte unico.

Nenhuma tese mediu como o detentor comum entraria: nao de uma vez,
mas com aportes periodicos (DCA, dollar-cost averaging). Com
orcamento total de US$ 90.000 em 30 dias, comparamos aporte unico
no dia 0, 3 aportes de US$ 30.000 (dias 0/10/20) e 30 aportes
diarios de US$ 3.000 (dias 0..29), avaliados no dia 30. Cada lote
comprado no dia t vale aporte * D_30/D_t, com D o indice de preco
do DOWN (retorno diario -r do BTC, desenho base). O DCA nao muda o
retorno esperado por lote (T72/T73): muda a distribuicao de idade
(idade media 15,5 dias contra 30) e o momento da exposicao -- o
crash que o hedge deveria pegar pode acontecer antes de o dinheiro
entrar, e o decay lateral e pago so pelos lotes ja dentro.

Grades ilustrativas sem fonte (medir e M4/M8): taxa de mint de
10 bps, custo fixo de US$ 5 por aporte, funding constante de
+3 bps/dia onde dito (soma 2f = 6 bps/dia ao retorno do DOWN).
DOWN bruto alem disso: custos internos do vault, desconto
T40/T62 e impostos fora. Caminhos a mao, sem serie real (M9),
sem deploy, sem dinheiro real.
"""
import csv
import os

TOTAL = 90_000.0
DAYS = 30
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def down_index(returns, funding_bps=0.0):
    """Indice D_0..D_30 do DOWN: retorno diario -r (+2f de funding)."""
    idx = [1.0]
    for r in returns:
        idx.append(idx[-1] * (1.0 - r + 2.0 * funding_bps / 10_000.0))
    return idx


def value(idx, schedule):
    """Valor final de aportes [(dia, US$)] avaliados no dia 30."""
    return sum(amount * idx[DAYS] / idx[day] for day, amount in schedule)


LUMP = [(0, TOTAL)]
THREE = [(d, TOTAL / 3) for d in (0, 10, 20)]
DCA = [(d, TOTAL / DAYS) for d in range(DAYS)]


def sideways(a):
    """Ciclo de 2 dias: +a depois -a/(1+a); BTC termina igual."""
    return [a, -a / (1.0 + a)] * (DAYS // 2)


PATHS = {
    "queda": [-0.02] * DAYS,          # BTC -2%/dia x30
    "alta": [0.02] * DAYS,            # BTC +2%/dia x30
    "lat10": sideways(0.10),          # lateral +-10%, BTC parado
    "lat2": sideways(0.02),           # lateral +-2%, BTC parado
    "crash_cedo": [-0.50] + [0.0] * 29,
    "crash_tarde": [0.0] * 29 + [-0.50],
    "alta_cedo": [0.50] + [0.0] * 29,
    "alta_tarde": [0.0] * 29 + [0.50],
}

# A/B/C/D -- tendencias e laterais: unico vs 3 aportes vs DCA diario
for i, name in enumerate(["queda", "alta", "lat10", "lat2"], 1):
    idx = down_index(PATHS[name])
    for j, (label, sched) in enumerate(
            [("unico", LUMP), ("3aportes", THREE), ("dca30", DCA)], 1):
        v = value(idx, sched)
        add(f"T77-{chr(64 + i)}{j}", f"{name} {label}: valor final US$ (extra=retorno)",
            v, v / TOTAL - 1)

# E/F/G/H -- o momento do choque decide: mesmo BTC final, DCA oposto
for i, name in enumerate(["crash_cedo", "crash_tarde",
                          "alta_cedo", "alta_tarde"], 1):
    idx = down_index(PATHS[name])
    v_dca, v_lump = value(idx, DCA), value(idx, LUMP)
    add(f"T77-E{i}", f"{name}: DCA final US$ (extra=unico US$)", v_dca, v_lump)

# I -- funding +3 bps/dia no lateral +-2%: lote velho coleta mais
idx_f = down_index(PATHS["lat2"], funding_bps=3.0)
for j, (label, sched) in enumerate([("unico", LUMP), ("dca30", DCA)], 1):
    v = value(idx_f, sched)
    add(f"T77-I{j}", f"lat2 funding+3bps {label}: valor final US$ (extra=retorno)",
        v, v / TOTAL - 1)

# J -- custo medio do DCA no lateral +-10%: preco inicial US$ 100
idx10 = down_index(PATHS["lat10"])
tokens = sum(amount / (100.0 * idx10[day]) for day, amount in DCA)
add("T77-J1", "lat10 DCA: DOWN acumulado (extra=custo medio US$)",
    tokens, TOTAL / tokens)
add("T77-J2", "lat10: preco final do DOWN US$ (extra=preco inicial US$)",
    100.0 * idx10[DAYS], 100.0)

# K -- custos de entrada: mint % e igual; custo fixo por aporte nao
add("T77-K1", "mint 10bps sobre US$ 90 mil: custo US$ (extra=% orcamento)",
    0.0010 * TOTAL, 0.0010)
add("T77-K2", "fixo US$ 5/aporte: DCA 30 aportes US$ (extra=% orcamento)",
    5.0 * 30, 5.0 * 30 / TOTAL)
add("T77-K3", "fixo US$ 5/aporte: DCA de US$ 9 mil total US$ (extra=% orcamento)",
    5.0 * 30, 5.0 * 30 / 9_000.0)

# M -- fase do ciclo (T61): lateral comecando em queda do BTC
# inverte quais aportes compram barato; o unico nao percebe.
for i, a in enumerate([0.10, 0.02], 1):
    idx_flip = down_index([-a / (1.0 + a), a] * (DAYS // 2))
    v = value(idx_flip, DCA)
    add(f"T77-M{i}", f"lat{int(a * 100)} fase invertida DCA: valor final US$ (extra=retorno)",
        v, v / TOTAL - 1)

# L -- idade media e exposicao media durante a acumulacao
avg_age = sum(DAYS - d for d in range(DAYS)) / DAYS
add("T77-L1", "idade media do lote DCA dias (extra=unico dias)", avg_age, DAYS)
# fracao media do orcamento exposta: aporte do dia d fica (30-d)/30
avg_exposed = sum((DAYS - d) / DAYS for d in range(DAYS)) / DAYS
add("T77-L2", "fracao media do orcamento exposta (extra=1o dia)",
    avg_exposed, 1.0 / DAYS)

# self-checks
assert abs(value(down_index(PATHS["crash_cedo"]), DCA) - 91_500.0) < 1e-9
assert abs(value(down_index(PATHS["crash_tarde"]), DCA) - 135_000.0) < 1e-9
assert abs(value(down_index(PATHS["alta_cedo"]), DCA) - 88_500.0) < 1e-9
assert abs(value(down_index(PATHS["alta_tarde"]), DCA) - 45_000.0) < 1e-9
assert abs(value(down_index(PATHS["lat10"]), LUMP) - 68_345.29) < 0.01
assert abs(value(down_index(PATHS["queda"]), LUMP)
           - TOTAL * 1.02 ** 30) < 1e-6
assert abs(avg_age - 15.5) < 1e-12
# DCA fica entre caixa (US$ 90 mil) e unico nas tendencias monotonas
# (no lateral a fase pode por o DCA acima do caixa: secao M)
for name in ["queda", "alta"]:
    idx = down_index(PATHS[name])
    lo, hi = sorted([TOTAL, value(idx, LUMP)])
    assert lo - 1e-9 <= value(idx, DCA) <= hi + 1e-9

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t77_dca_down.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao", "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
