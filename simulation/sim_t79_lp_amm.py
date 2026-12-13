#!/usr/bin/env python3
"""Tese 79 -- LP em AMM: fornecer liquidez ao DOWN e vender o hedge.

A T62 mediu quem paga a saida no AMM (o vendedor); ninguem mediu o
outro lado: quem fornece liquidez (LP) num pool de produto constante
DOWN/USDC ou DOWN/BTC. Pool inicial de US$ 90.000 (50/50), DOWN a
US$ 100, BTC a US$ 90.000. Regua honesta: segurar as duas pernas
50/50 sem pool (hold), nao o caixa.

O ponto: (1) LP DOWN/USDC e meio DOWN mais short de volatilidade --
valor = 90.000*sqrt(k), k = preco final/inicial do DOWN; o dia de
BTC +100% (DOWN a zero) zera o LP inteiro, nao so a metade DOWN,
porque a arbitragem drena o USDC. (2) LP DOWN/BTC destroi o hedge
da T70: as pernas se movem em sentidos opostos, a razao de precos
se move o dobro, e o LP perde nos dois sentidos (BTC -50% ou +50%
num dia: US$ 77.942,29 contra US$ 90.000 do hold). (3) A perda
para arbitragem (LVR ~ sigma^2/8 ao dia sobre o pool) exige volume
diario minimo a taxa de 30 bps (grade) so para empatar.

Caminhos a mao, sem serie real (M9), DOWN bruto: custos internos do
vault, desconto T40, funding, incentivos/emissoes e impostos fora.
Taxa de pool de 30 bps e grade ilustrativa sem fonte (M4). Sem
deploy, sem dinheiro real.
"""
import csv
import math
import os

TOTAL = 90_000.0
FEE = 0.0030  # 30 bps, grade ilustrativa sem fonte (M4)
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def lp_usdc(k):
    """LP DOWN/USDC: 90.000*sqrt(k); hold 50/50: 45.000*(1+k)."""
    return TOTAL * math.sqrt(k), TOTAL / 2 * (1.0 + k)


def lp_btc(r):
    """LP DOWN/BTC num dia de retorno r do BTC (DOWN rende -r).

    V = 2*sqrt(K*P_btc*P_down); P_btc*P_down escala (1+r)(1-r).
    Hold 50/50: 45.000*(1+r) + 45.000*(1-r) = 90.000 (hedge T70).
    """
    return TOTAL * math.sqrt(max(0.0, 1.0 - r * r)), TOTAL


# A -- LP DOWN/USDC por movimento de um dia do BTC (k = 1 - r)
for j, r in enumerate([-0.50, -0.10, 0.10, 0.50, 0.90, 1.00], 1):
    lp, hold = lp_usdc(1.0 - r)
    add(f"T79-A{j}", f"LP DOWN/USDC BTC {r:+.0%} 1d US$ "
        f"(extra=hold US$)", lp, hold)

# B -- impermanent loss vs hold nos mesmos pontos (extra=k)
for j, r in enumerate([-0.50, 0.50, 0.90], 1):
    lp, hold = lp_usdc(1.0 - r)
    add(f"T79-B{j}", f"IL DOWN/USDC BTC {r:+.0%} (extra=k)",
        lp / hold - 1.0, 1.0 - r)

# C -- LP DOWN/BTC: perde nos dois sentidos; hold e o hedge exato
for j, r in enumerate([-0.50, -0.10, 0.10, 0.50, 0.90], 1):
    lp, hold = lp_btc(r)
    add(f"T79-C{j}", f"LP DOWN/BTC BTC {r:+.0%} 1d US$ "
        f"(extra=hold US$)", lp, hold)

# D -- lateral volatil 30 dias: BTC volta ao inicio, DOWN decai (T72)
for j, a in enumerate([0.02, 0.05, 0.10], 1):
    cycle = (1.0 - a) * (1.0 + a / (1.0 + a))  # DOWN por ciclo de 2d
    k = cycle ** 15
    lp, hold = lp_usdc(k)
    add(f"T79-D{j}", f"lateral +-{a:.0%} 30d LP DOWN/USDC US$ "
        f"(extra=hold US$)", lp, hold)
    lp2 = TOTAL * math.sqrt(k)  # DOWN/BTC: BTC parado no fim, idem
    add(f"T79-D{j}b", f"lateral +-{a:.0%} 30d LP DOWN/BTC US$ "
        f"(extra=hold US$)", lp2, TOTAL / 2 + TOTAL / 2 * k)

# E -- LVR (perda p/ arbitragem) ~ sigma^2/8 ao dia sobre o pool;
# volume diario de equilibrio a 30 bps: turnover = LVR / taxa.
for j, s in enumerate([0.02, 0.05, 0.10], 1):
    lvr_day = s * s / 8.0
    add(f"T79-E{j}", f"sigma {s:.0%}/d: LVR %/ano do pool "
        f"(extra=turnover diario equilibrio)", lvr_day * 365,
        lvr_day / FEE)

# E2 -- no par DOWN/BTC a volatilidade relativa dobra (pernas opostas):
# LVR ~ (2*sigma)^2/8 = sigma^2/2, 4x o par com USDC.
for j, s in enumerate([0.02, 0.05], 1):
    lvr_day = s * s / 2.0
    add(f"T79-E{j}b", f"DOWN/BTC sigma {s:.0%}/d: LVR %/ano do pool "
        f"(extra=turnover diario equilibrio)", lvr_day * 365,
        lvr_day / FEE)

# F -- volume acumulado p/ taxas pagarem o IL de um dia (30 bps)
for j, r in enumerate([-0.50, 0.50], 1):
    lp, hold = lp_usdc(1.0 - r)
    add(f"T79-F{j}", f"volume p/ pagar IL BTC {r:+.0%} US$ "
        f"(extra=x pool)", (hold - lp) / FEE, (hold - lp) / FEE / TOTAL)
lp, hold = lp_btc(0.50)
add("T79-F3", "volume p/ pagar IL DOWN/BTC BTC +50% US$ (extra=x pool)",
    (hold - lp) / FEE, (hold - lp) / FEE / TOTAL)

# G -- delta efetivo do LP DOWN/USDC: retorno do LP por dia de BTC
for j, r in enumerate([-0.50, 0.50], 1):
    lp, _ = lp_usdc(1.0 - r)
    add(f"T79-G{j}", f"retorno LP DOWN/USDC BTC {r:+.0%} "
        f"(extra=retorno DOWN)", lp / TOTAL - 1.0, -r)

# self-checks
assert abs(lp_usdc(1.5)[0] - TOTAL * math.sqrt(1.5)) < 1e-9
assert lp_usdc(0.0)[0] == 0.0 and lp_usdc(0.0)[1] == 45_000.0
assert abs(lp_btc(0.50)[0] - lp_btc(-0.50)[0]) < 1e-9  # simetrico
assert abs(lp_btc(0.50)[0] - 77_942.2863) < 0.01
assert lp_btc(0.10)[0] < TOTAL  # hedge destruido ate em dia pequeno
# IL classico: k=0.5 -> 2*sqrt(0.5)/1.5 - 1 = -5,72%
assert abs(lp_usdc(0.5)[0] / lp_usdc(0.5)[1] - 1
           - (2 * math.sqrt(0.5) / 1.5 - 1)) < 1e-12

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t79_lp_amm.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
