#!/usr/bin/env python3
"""Tese 76 -- short de DOWN: long alavancado que coleta o decay.

As teses anteriores trataram o DOWN sempre do lado long (T68 loop,
T74 reserva, T75 colateral de CDP). Ninguem mediu o lado oposto:
tomar DOWN emprestado, vender e comprar BTC com o produto. Com
capital E0 e emprestimo de b*E0 em DOWN, o ativo e (1+b)*E0 em BTC
e o passivo e b*E0 em DOWN; o delta inicial e 1+2b (b=0,5 -> +2x,
b=1 -> +3x). Num dia o payoff e exatamente L*r. No caminho, nao:
o patrimonio e E/E0 = (1+b)*F - b*D, onde F e o fator acumulado do
BTC e D o fator acumulado do DOWN (produto de 1-r_i). Como D
derrete no lateral volatil (decay da T72), o short COLETA o decay
que o long paga -- e como a posicao nao rebalanceia, a alavancagem
efetiva cai na alta (autodesalavancagem) e sobe na queda ate a
liquidacao. Comparacao: token alavancado +2x com reset diario
(fator produto de 1+2*r_i), que nunca zera mas sangra no lateral.

Grades ilustrativas sem fonte (medir e M4/M8): LT de 75% sobre o
ativo, taxa de emprestimo de equilibrio derivada da T72
(E[log DOWN] ~ -mu - sigma^2 + 2f por dia). DOWN bruto alem do
funding na formula; custos internos, desconto T40/T62, taxas de
mint e impostos fora, salvo onde dito. Sem serie real (M9), sem
deploy, sem dinheiro real.
"""
import csv
import math
import os

E0 = 90_000.0
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def equity(b, f_btc, d_down):
    return E0 * ((1 + b) * f_btc - b * d_down)


# A -- um dia: payoff exato L*r e fronteira de morte -1/L
for i, (b, label) in enumerate([(0.5, "+2x"), (1.0, "+3x")], 1):
    lev = 1 + 2 * b
    add(f"T76-A{i}", f"{label} (b={b}): patrimonio BTC +50% 1d US$ (extra=retorno)",
        equity(b, 1.5, 0.5), equity(b, 1.5, 0.5) / E0 - 1)
    add(f"T76-A{i}b", f"{label}: queda 1d que zera o patrimonio (extra=BTC US$)",
        -1 / lev, 90_000.0 * (1 - 1 / lev))

# B -- tendencia de alta +10%/dia x10: autodesalavancagem
f_up, d_up = 1.1 ** 10, 0.9 ** 10
eq_up = equity(0.5, f_up, d_up)
add("T76-B1", "alta +10%/d x10: patrimonio +2x estatico US$ (extra=retorno)",
    eq_up, eq_up / E0 - 1)
add("T76-B2", "alta +10%/d x10: token +2x reset diario US$ (extra=retorno)",
    E0 * 1.2 ** 10, 1.2 ** 10 - 1)
lev_eff_up = (1.5 * f_up + 0.5 * d_up) / (eq_up / E0)
add("T76-B3", "alta +10%/d x10: alavancagem efetiva final (extra=passivo US$)",
    lev_eff_up, 0.5 * E0 * d_up)

# C -- tendencia de queda -10%/dia: liquidacao antes do zero
# LT 75%: passivo/ativo = (0,5*1,1^n)/(1,5*0,9^n) = 0,75
n_liq = math.log(0.75 * 3) / math.log(1.1 / 0.9)
add("T76-C1", "queda -10%/d: dias ate LT 75% (extra=BTC acumulado %)",
    n_liq, 0.9 ** n_liq - 1)
# patrimonio zero: 1,5*0,9^n = 0,5*1,1^n
n_zero = math.log(3) / math.log(1.1 / 0.9)
add("T76-C2", "queda -10%/d: dias ate patrimonio zero (extra=BTC acumulado %)",
    n_zero, 0.9 ** n_zero - 1)
# fronteira de LT num dia: 0,5(1-r) = 0,75*1,5(1+r)
r_lt_1d = (0.5 - 1.125) / (0.5 + 1.125)
add("T76-C3", "LT 75% num dia: queda que liquida (extra=patrimonio US$)",
    r_lt_1d, equity(0.5, 1 + r_lt_1d, 1 - r_lt_1d))
add("T76-C4", "queda -10%/d x10: token +2x reset diario US$ (extra=retorno)",
    E0 * 0.8 ** 10, 0.8 ** 10 - 1)

# D -- lateral volatil: o short coleta o decay (BTC termina igual)
for i, (label, cycle) in enumerate(
        [("+-10%", 0.9 * 12 / 11), ("+-5%", 0.95 * (2 - 1 / 1.05)),
         ("+-2%", 0.98 * (2 - 1 / 1.02))], 1):
    d30 = cycle ** 15
    eq = equity(0.5, 1.0, d30)
    add(f"T76-D{i}", f"lateral {label} 30d: patrimonio +2x estatico US$ (extra=retorno)",
        eq, eq / E0 - 1)
    # token +2x reset: fator por ciclo de 2 dias (1+2a)(1-2a/(1+a))... usar
    # retornos diarios explicitos: +a depois -a/(1+a)
    a = [0.10, 0.05, 0.02][i - 1]
    reset_cycle = (1 + 2 * a) * (1 - 2 * a / (1 + a))
    add(f"T76-D{i}b", f"lateral {label} 30d: token +2x reset US$ (extra=retorno)",
        E0 * reset_cycle ** 15, reset_cycle ** 15 - 1)

# E -- taxa de emprestimo de equilibrio (T72): o passivo derrete a
# sigma^2 - 2f por dia (mu=0); acima disso o short paga p/ coletar.
for i, (sigma, f_bps) in enumerate([(0.02, 0.0), (0.03, 0.0),
                                    (0.02, 3.0), (0.03, 3.0)], 1):
    be_day = sigma ** 2 - 2 * f_bps / 10_000.0
    add(f"T76-E{i}", f"equilibrio borrow sigma={sigma:.0%} f={f_bps}bps: %/ano simples (extra=bps/dia)",
        be_day * 365, be_day * 10_000.0)

# F -- squeeze limitado pelo mint elastico: recomprar o passivo
# (US$ 45.000) com premio secundario de 10% custa 5% do capital;
# mintar DOWN novo p/ devolver custa a taxa de mint (grade 10 bps).
add("T76-F1", "squeeze premio 10% s/ passivo: custo US$ (extra=% do capital)",
    0.10 * 45_000.0, 0.10 * 45_000.0 / E0)
add("T76-F2", "devolver via mint 10bps s/ passivo: custo US$ (extra=% do capital)",
    0.0010 * 45_000.0, 0.0010 * 45_000.0 / E0)

# self-checks
assert abs(equity(0.5, 1.5, 0.5) - 180_000.0) < 1e-9
assert abs(equity(0.5, 0.5, 1.5)) < 1e-9          # -50% num dia zera o +2x
assert abs(equity(1.0, 2 / 3, 4 / 3)) < 1e-6      # -33,33% zera o +3x
assert abs(eq_up - 334_464.70) < 0.01
assert abs(n_zero - 5.4747) < 1e-3
assert abs(r_lt_1d - (-0.384615)) < 1e-6
# lateral +-10% 30d: ganho = metade do decay do DOWN (T75: fator 0,7594)
assert abs(equity(0.5, 1.0, (0.9 * 12 / 11) ** 15) / E0 - 1 - 0.1203) < 1e-3
assert abs(lev_eff_up - 1.0939) < 1e-3

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t76_short_down.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao", "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
