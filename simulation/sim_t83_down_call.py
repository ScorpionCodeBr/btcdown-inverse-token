#!/usr/bin/env python3
"""Tese 83 -- DOWN + call comprada: put sintetica com reset.

A T81 comparou o DOWN com a put comprada e a T82 com o short
perp direto; nenhuma tese mediu combinar o DOWN com uma call
ATM comprada sobre o mesmo nocional (1 BTC, strike US$ 90.000,
30 dias). Num dia o payoff e identico ao da put (paridade):
DOWN = 90.000*(2-x) e call = 90.000*max(x-1,0), com
x = P/90.000, somam 90.000 + 90.000*max(1-x,0) para x <= 2 --
a perda na alta fica travada no premio, como na put; acima
de +100% num dia o piso zero do NAV quebra a paridade a
favor do combo, que vira so a call. A
diferenca aparece no caminho de 30 dias: o DOWN reseta todo
dia (compõe na tendencia, sangra decay sigma^2/dia no lateral,
T72) e a call paga so o preco final. Na tendencia o combo
ganha dos dois lados (convexidade do reset + intrinseco da
call na alta); no lateral paga premio E decay. O preco e o
capital: o combo compromete 90.000 + premio (106,55% do
nocional na grade) contra so o premio da put (6,55%).

Premio por Black-Scholes, r=0, sem skew/smile, sigma diario de
3% (mesma grade da T81; premio da call ATM = premio da put
ATM por paridade). Grades ilustrativas sem fonte (M4).
Caminhos a mao, sem serie real (M9). Call europeia exercida so
no vencimento (dia 30), sem venda antecipada do valor
temporal; DOWN bruto de custos internos/funding do vault.
Sem deploy, sem dinheiro real.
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


def call_premium(sigma_d, days=DAYS, spot=S, strike=S):
    vol = sigma_d * math.sqrt(days)
    d1 = (math.log(spot / strike) + 0.5 * vol * vol) / vol
    d2 = d1 - vol
    return spot * norm_cdf(d1) - strike * norm_cdf(d2)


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


PREM = call_premium(SIGMA)
COMMITTED = S + PREM


def combo_pnl(rets):
    """P&L do combo: DOWN + intrinseco da call no vencimento
    menos o capital comprometido (90.000 + premio)."""
    return down_value(rets) + max(btc_end(rets) - S, 0.0) - COMMITTED


def put_pnl(rets):
    return max(S - btc_end(rets), 0.0) - PREM


# A -- premio e capital comprometido (extra = % do nocional).
add("T83-A1", "premio call ATM 30d sigma 3%/dia US$ "
    "(extra=% nocional)", PREM, PREM / S)
add("T83-A2", "capital comprometido combo US$ "
    "(extra=% nocional; put compromete so o premio)",
    COMMITTED, COMMITTED / S)

# B -- um dia: paridade exata com a put (extra = P&L da put).
for j, r in enumerate([-0.50, 0.50, 1.00, 2.00], 1):
    add(f"T83-B{j}", f"1 dia BTC {r:+.0%}: P&L combo US$ "
        f"(extra=P&L put US$)", combo_pnl([r]), put_pnl([r]))

# C -- tendencia 30 dias: o reset compoe e a call paga na
# alta; o combo ganha dos dois lados (extra = P&L da put).
for j, r in enumerate([-0.02, 0.02], 1):
    add(f"T83-C{j}", f"tendencia {r:+.0%}/dia 30d: P&L combo "
        f"US$ (extra=P&L put US$)", combo_pnl([r] * DAYS),
        put_pnl([r] * DAYS))

# D -- lateral com BTC parado: combo paga premio E decay
# (extra = P&L da put, que perde so o premio).
for j, amp in enumerate([0.10, 0.02], 1):
    path = []
    for _ in range(DAYS // 2):
        path += [amp, -amp / (1.0 + amp)]
    add(f"T83-D{j}", f"lateral +-{amp:.0%} 30d BTC parado: "
        f"P&L combo US$ (extra=P&L put US$)", combo_pnl(path),
        put_pnl(path))

# E -- alta gradual extrema e rolagem: +10%/dia por 10 dias
# (call vence no dia 30; aqui intrinseco no dia 10 so p/
# comparar com a T82) e custo de rolar a call 1 ano.
add("T83-E1", "alta +10%/dia 10d: DOWN+intrinseco US$ "
    "(extra=BTC final US$)",
    down_value([0.10] * 10) + max(btc_end([0.10] * 10) - S, 0.0),
    btc_end([0.10] * 10))
add("T83-E2", "rolar call ATM 12x/ano US$ (extra=% nocional)",
    12 * PREM, 12 * PREM / S)
add("T83-E3", "decay DOWN 30d sigma 3%/dia US$ "
    "(extra=% nocional; custo extra do combo vs put no lateral)",
    S * (1.0 - math.exp(-SIGMA * SIGMA * DAYS)),
    1.0 - math.exp(-SIGMA * SIGMA * DAYS))

# self-checks
assert abs(PREM - 5_893.13) < 0.01, PREM
for r in (-0.50, -0.10, 0.0, 0.50, 1.00):
    assert abs(combo_pnl([r]) - put_pnl([r])) < 1e-9, r
assert abs(combo_pnl([-0.02] * 30) - 67_129.41) < 0.01
assert abs(combo_pnl([0.02] * 30) - 26_223.00) < 0.01
path = []
for _ in range(15):
    path += [0.10, -0.10 / 1.10]
assert abs(combo_pnl(path) - (-27_547.85)) < 0.01
assert abs(put_pnl(path) + PREM) < 1e-9

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t83_down_call.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
