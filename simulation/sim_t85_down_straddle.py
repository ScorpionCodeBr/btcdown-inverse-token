#!/usr/bin/env python3
"""Tese 85 -- DOWN + straddle comprado: volatilidade de um lado so.

A T81 mediu a put, a T83 o DOWN+call (put sintetica) e a T84
o collar. Falta o straddle: comprar call e put ATM ao mesmo
tempo (premio US$ 11.786,26 na grade sigma=3%/dia, 30 dias)
junto com o DOWN, esperando ganhar com movimento grande nos
dois sentidos. Num dia, nao ganha: por paridade, DOWN +
straddle = 2 puts exatamente (crash -50%: P&L US$ 78.213,74
nos dois; alta +50%: -US$ 11.786,26 nos dois) -- o DOWN mata
o lado de alta do straddle e dobra o de queda. So acima de
+100% num dia o piso zero do NAV devolve o lado de alta
(+200%: +US$ 78.213,74). Em 30 dias o reset separa do par
de puts pela mesma convexidade da T84: tendencia +-2%/dia
soma US$ 32.116,13 sobre as 2 puts e o lateral +-10%/dia
subtrai o decay de US$ 21.654,71. O preco e o capital:
US$ 101.786,26 comprometidos (113,10% do nocional, 8,64x o
premio do straddle sozinho) e rolagem de US$ 141.435,14/ano
(157,15% do nocional) na grade.

Premios por Black-Scholes, r=0, sem skew/smile nem spread,
sigma diario de 3% (mesma grade da T81/T83/T84). Grades
ilustrativas sem fonte (M4). Caminhos a mao, sem serie real
(M9). Opcoes europeias exercidas so no vencimento (dia 30),
sem venda de valor temporal nem ajuste de delta; DOWN bruto
de custos internos/funding do vault. Sem deploy, sem
dinheiro real.
"""
import csv
import math
import os

S = 90_000.0          # nocional / preco inicial / strike
DAYS = 30
SIGMA = 0.03
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def option_premium(strike, kind):
    vol = SIGMA * math.sqrt(DAYS)
    d1 = (math.log(S / strike) + 0.5 * vol * vol) / vol
    d2 = d1 - vol
    if kind == "call":
        return S * norm_cdf(d1) - strike * norm_cdf(d2)
    return strike * norm_cdf(-d2) - S * norm_cdf(-d1)


def down_value(rets, start=S):
    v = start
    for r in rets:
        v = max(v * (1.0 - r), 0.0)  # NAV tem piso zero
    return v


def btc_end(rets, start=S):
    p = start
    for r in rets:
        p *= (1.0 + r)
    return p


PREM = option_premium(S, "call")          # = put ATM (r=0)
STRADDLE = 2.0 * PREM
CAPITAL = S + STRADDLE


def combo_pnl(rets):
    """P&L: DOWN + call ATM + put ATM, menos o capital
    comprometido (90.000 + premio do straddle)."""
    p = btc_end(rets)
    payoff = down_value(rets) + abs(p - S)
    return payoff - CAPITAL


def two_puts_pnl(rets):
    p = btc_end(rets)
    return 2.0 * (max(S - p, 0.0) - PREM)


def straddle_pnl(rets):
    p = btc_end(rets)
    return abs(p - S) - STRADDLE


# A -- o straddle e o capital (extra = % do nocional;
# A3 extra = multiplo do premio do straddle sozinho).
add("T85-A1", "premio straddle ATM 30d sigma 3%/dia US$ "
    "(extra=% nocional)", STRADDLE, STRADDLE / S)
add("T85-A2", "capital comprometido combo US$ "
    "(extra=% nocional)", CAPITAL, CAPITAL / S)
add("T85-A3", "rolagem straddle 12x/ano US$ "
    "(extra=% nocional)", 12.0 * STRADDLE,
    12.0 * STRADDLE / S)

# B -- um dia: paridade exata com 2 puts ate +100%
# (extra = P&L de 2 puts).
add("T85-B1", "combo 1 dia BTC -50%: P&L US$ "
    "(extra=P&L 2 puts US$)",
    combo_pnl([-0.50]), two_puts_pnl([-0.50]))
add("T85-B2", "combo 1 dia BTC +50%: P&L US$ "
    "(extra=P&L 2 puts US$)",
    combo_pnl([0.50]), two_puts_pnl([0.50]))
add("T85-B3", "combo 1 dia BTC +200%: P&L US$ "
    "(extra=P&L 2 puts US$)",
    combo_pnl([2.00]), two_puts_pnl([2.00]))
add("T85-B4", "straddle sozinho 1 dia BTC +50%: P&L US$ "
    "(extra=P&L combo US$)",
    straddle_pnl([0.50]), combo_pnl([0.50]))

# C -- pontos de equilibrio de um dia / salto no vencimento
# (extra = retorno do BTC necessario).
add("T85-C1", "equilibrio lado queda: queda % "
    "(extra=premio straddle US$)",
    -STRADDLE / (2.0 * S), STRADDLE)
add("T85-C2", "equilibrio lado alta: alta % "
    "(extra=piso zero do NAV %)",
    1.0 + STRADDLE / S, 1.0)

# D -- 30 dias: o reset separa das 2 puts pela convexidade
# da T84 (extra = P&L de 2 puts).
add("T85-D1", "combo queda -2%/dia 30d: P&L US$ "
    "(extra=P&L 2 puts US$)",
    combo_pnl([-0.02] * DAYS), two_puts_pnl([-0.02] * DAYS))
add("T85-D2", "combo alta +2%/dia 30d: P&L US$ "
    "(extra=P&L 2 puts US$)",
    combo_pnl([0.02] * DAYS), two_puts_pnl([0.02] * DAYS))
side10 = []
for _ in range(DAYS // 2):
    side10 += [0.10, -0.10 / 1.10]
add("T85-D3", "combo lateral +-10% 30d: P&L US$ "
    "(extra=P&L 2 puts US$)",
    combo_pnl(side10), two_puts_pnl(side10))
side2 = []
for _ in range(DAYS // 2):
    side2 += [0.02, -0.02 / 1.02]
add("T85-D4", "combo lateral +-2% 30d: P&L US$ "
    "(extra=P&L 2 puts US$)",
    combo_pnl(side2), two_puts_pnl(side2))

# self-checks
assert abs(PREM - 5_893.13) < 0.01, PREM
assert abs(STRADDLE - 11_786.26) < 0.01
assert abs(CAPITAL - 101_786.26) < 0.01
for r in (-0.50, -0.10, 0.0, 0.50, 1.00):
    assert abs(combo_pnl([r]) - two_puts_pnl([r])) < 1e-9, r
assert abs(combo_pnl([-0.50]) - 78_213.74) < 0.01
assert abs(combo_pnl([0.50]) - (-11_786.26)) < 0.01
assert abs(combo_pnl([2.00]) - 78_213.74) < 0.01
assert abs(combo_pnl([-0.02] * 30)
           - two_puts_pnl([-0.02] * 30) - 32_116.13) < 0.01
assert abs(combo_pnl([0.02] * 30)
           - two_puts_pnl([0.02] * 30) - 32_116.13) < 0.01
assert abs(combo_pnl(side10)
           - two_puts_pnl(side10) - (-21_654.71)) < 0.01

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t85_down_straddle.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
