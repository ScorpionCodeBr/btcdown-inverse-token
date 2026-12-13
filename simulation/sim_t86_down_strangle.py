#!/usr/bin/env python3
"""Tese 86 -- DOWN + strangle comprado: o desconto vira zona morta.

A T85 mediu o straddle ATM junto com o DOWN (premio
US$ 11.786,26 na grade sigma=3%/dia, 30 dias) e achou
2 puts por paridade. A pergunta seguinte e a versao barata:
strangle com strikes +-10% (call US$ 99.000 a US$ 2.697,25,
put US$ 81.000 a US$ 2.207,71; premio total US$ 4.904,97,
58,38% mais barato). O desconto nao e gratis: entre +10% e
+100% num dia o combo perde US$ 13.904,97 constantes -- mais
que os US$ 11.786,26 do combo da T85 -- porque a call so
comeca a pagar depois que o DOWN ja perdeu os primeiros 10%.
O equilibrio piora nos dois lados (-7,72% na queda contra
-6,55%; +115,45% na alta contra +113,10%) e o crash de -50%
rende US$ 76.095,03 contra US$ 78.213,74. Onde o strangle
ganha e onde as opcoes expiram sem valor: BTC parado ou
lateral, a economia de premio de US$ 6.881,30 aparece
inteira (lateral +-10%/dia: -US$ 26.559,68 contra
-US$ 33.440,98). Em tendencia de 30 dias o combo fica
US$ 2.118,70 atras do da T85 nos dois sentidos. Capital
US$ 94.904,97 (105,45% do nocional) e rolagem de
US$ 58.859,59/ano (65,40%) na grade.

Premios por Black-Scholes, r=0, sem skew/smile nem spread,
sigma diario de 3% (mesma grade da T81/T83/T84/T85). Grades
ilustrativas sem fonte (M4). Caminhos a mao, sem serie real
(M9). Opcoes europeias exercidas so no vencimento (dia 30),
sem venda de valor temporal nem ajuste de delta; DOWN bruto
de custos internos/funding do vault. Sem deploy, sem
dinheiro real.
"""
import csv
import math
import os

S = 90_000.0          # nocional / preco inicial
K_CALL = 99_000.0     # strike +10%
K_PUT = 81_000.0      # strike -10%
DAYS = 30
SIGMA = 0.03
STRADDLE = 11_786.2620  # premio ATM da T85, mesma grade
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


PREM_CALL = option_premium(K_CALL, "call")
PREM_PUT = option_premium(K_PUT, "put")
STRANGLE = PREM_CALL + PREM_PUT
CAPITAL = S + STRANGLE


def combo_pnl(rets):
    """P&L: DOWN + call 99k + put 81k, menos o capital
    comprometido (90.000 + premio do strangle)."""
    p = btc_end(rets)
    payoff = (down_value(rets) + max(p - K_CALL, 0.0)
              + max(K_PUT - p, 0.0))
    return payoff - CAPITAL


def straddle_combo_pnl(rets):
    """Combo da T85 (DOWN + straddle ATM), mesma grade."""
    p = btc_end(rets)
    return down_value(rets) + abs(p - S) - (S + STRADDLE)


def strangle_pnl(rets):
    p = btc_end(rets)
    return (max(p - K_CALL, 0.0) + max(K_PUT - p, 0.0)
            - STRANGLE)


# A -- o strangle e o capital (extra = % do nocional;
# A4 extra = economia contra o straddle da T85 em US$).
add("T86-A1", "premio strangle +-10% 30d sigma 3%/dia US$ "
    "(extra=% nocional)", STRANGLE, STRANGLE / S)
add("T86-A2", "capital comprometido combo US$ "
    "(extra=% nocional)", CAPITAL, CAPITAL / S)
add("T86-A3", "rolagem strangle 12x/ano US$ "
    "(extra=% nocional)", 12.0 * STRANGLE,
    12.0 * STRANGLE / S)
add("T86-A4", "premio call 99k US$ "
    "(extra=premio put 81k US$)", PREM_CALL, PREM_PUT)

# B -- um dia (extra = P&L do combo da T85).
add("T86-B1", "combo 1 dia BTC -50%: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl([-0.50]), straddle_combo_pnl([-0.50]))
add("T86-B2", "combo 1 dia BTC +50%: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl([0.50]), straddle_combo_pnl([0.50]))
add("T86-B3", "combo 1 dia BTC parado: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl([0.0]), straddle_combo_pnl([0.0]))
add("T86-B4", "combo 1 dia BTC +200%: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl([2.00]), straddle_combo_pnl([2.00]))
add("T86-B5", "strangle sozinho 1 dia BTC +50%: P&L US$ "
    "(extra=P&L combo US$)",
    strangle_pnl([0.50]), combo_pnl([0.50]))

# C -- pontos de equilibrio de um dia / salto no vencimento
# (extra = equilibrio do combo da T85).
add("T86-C1", "equilibrio lado queda: queda % "
    "(extra=equilibrio T85 %)",
    -(9_000.0 + STRANGLE) / (2.0 * S), -STRADDLE / (2.0 * S))
add("T86-C2", "equilibrio lado alta: alta % "
    "(extra=equilibrio T85 %)",
    1.10 + STRANGLE / S, 1.0 + STRADDLE / S)
add("T86-C3", "perda na zona morta +10% a +100% US$ "
    "(extra=perda combo T85 US$)",
    combo_pnl([0.50]), -STRADDLE)

# D -- 30 dias (extra = P&L do combo da T85).
add("T86-D1", "combo queda -2%/dia 30d: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl([-0.02] * DAYS),
    straddle_combo_pnl([-0.02] * DAYS))
add("T86-D2", "combo alta +2%/dia 30d: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl([0.02] * DAYS),
    straddle_combo_pnl([0.02] * DAYS))
side10 = []
for _ in range(DAYS // 2):
    side10 += [0.10, -0.10 / 1.10]
add("T86-D3", "combo lateral +-10% 30d: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl(side10), straddle_combo_pnl(side10))
side2 = []
for _ in range(DAYS // 2):
    side2 += [0.02, -0.02 / 1.02]
add("T86-D4", "combo lateral +-2% 30d: P&L US$ "
    "(extra=P&L combo T85 US$)",
    combo_pnl(side2), straddle_combo_pnl(side2))

# self-checks
assert abs(PREM_CALL - 2_697.25) < 0.01, PREM_CALL
assert abs(PREM_PUT - 2_207.71) < 0.01, PREM_PUT
assert abs(STRANGLE - 4_904.97) < 0.01
assert abs(CAPITAL - 94_904.97) < 0.01
assert abs(combo_pnl([-0.50]) - 76_095.03) < 0.01
assert abs(combo_pnl([0.50]) - (-13_904.97)) < 0.01
assert abs(combo_pnl([0.0]) - (-4_904.97)) < 0.01
# zona morta: perda constante de +10% a +100%
for r in (0.10, 0.50, 1.00):
    assert abs(combo_pnl([r]) - (-13_904.97)) < 0.01, r
assert abs(combo_pnl([2.00]) - 76_095.03) < 0.01
# tendencia: US$ 2.118,70 atras da T85; lateral: economia
# de premio inteira, US$ 6.881,30 a frente
assert abs(combo_pnl([-0.02] * 30)
           - straddle_combo_pnl([-0.02] * 30)
           - (-2_118.70)) < 0.01
assert abs(combo_pnl([0.02] * 30)
           - straddle_combo_pnl([0.02] * 30)
           - (-2_118.70)) < 0.01
assert abs(combo_pnl(side10)
           - straddle_combo_pnl(side10) - 6_881.30) < 0.01
assert abs(combo_pnl(side2)
           - straddle_combo_pnl(side2) - 6_881.30) < 0.01

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t86_down_strangle.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
