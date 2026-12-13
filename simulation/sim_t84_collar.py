#!/usr/bin/env python3
"""Tese 84 -- collar sobre o DOWN: financiar o teto vendendo put.

A T83 montou o teto de perda comprando uma call ATM (premio
US$ 5.893,13 na grade sigma=3%/dia, 30 dias) e pagou premio +
decay + capital de 106,55% do nocional. A pergunta natural e
o collar: vender uma put para financiar a call, idealmente
custo zero. Na grade, a put fora do dinheiro vale pouco: o
strike -10% (US$ 81.000) paga US$ 2.207,71 (37,46% do
premio) e o -20% (US$ 72.000) paga US$ 530,40 (9,00%).
Custo zero exige vender a put ATM (US$ 90.000) -- e ai o
payoff de um dia e identicamente zero para BTC ate +100%:
DOWN + call ATM - put ATM = US$ 90.000 constantes. Ou seja,
o teto "gratis" entrega todo o ganho de crash de um dia; o
que sobra em 30 dias e so a convexidade do reset (tendencia
+-2%/dia: +US$ 32.116,13 nos dois sentidos; lateral
+-10%/dia: -US$ 21.654,71, o decay puro). Com strike
US$ 81.000 o ganho de um dia fica tetado em US$ 5.314,58
(payoff bruto maximo 2*90.000-81.000 = US$ 99.000) contra
US$ 39.106,87 do combo da T83, e a perda na alta cai para o
premio liquido de US$ 3.685,42. E a put vendida pede margem:
cash-secured, o capital total vai a US$ 174.685,42 (194,09%
do nocional) no strike 81.000, salvo margem de portfolio que
reconheca o DOWN como offset (nenhuma venue cotada, M4).

Premios por Black-Scholes, r=0, sem skew/smile nem spread,
sigma diario de 3% (mesma grade da T81/T83). Grades
ilustrativas sem fonte (M4). Caminhos a mao, sem serie real
(M9). Opcoes europeias exercidas so no vencimento (dia 30),
sem venda de valor temporal nem ajuste de delta; DOWN bruto
de custos internos/funding do vault. Sem deploy, sem
dinheiro real.
"""
import csv
import math
import os

S = 90_000.0          # nocional / preco inicial / strike call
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


PREM_CALL = option_premium(S, "call")


def collar_pnl(rets, put_strike):
    """P&L: DOWN + call ATM comprada - put vendida, menos o
    capital comprometido (90.000 + premio liquido)."""
    net = PREM_CALL - option_premium(put_strike, "put")
    p = btc_end(rets)
    payoff = (down_value(rets) + max(p - S, 0.0)
              - max(put_strike - p, 0.0))
    return payoff - (S + net)


def combo83_pnl(rets):
    p = btc_end(rets)
    return down_value(rets) + max(p - S, 0.0) - (S + PREM_CALL)


# A -- quanto a put vendida financia (extra = fracao do
# premio da call; A5 extra = queda ate o strike zero-cost).
add("T84-A1", "premio call ATM 30d sigma 3%/dia US$ "
    "(extra=% nocional)", PREM_CALL, PREM_CALL / S)
for j, k in enumerate([81_000.0, 72_000.0, 67_500.0], 2):
    prem_put = option_premium(k, "put")
    add(f"T84-A{j}", f"premio put vendida strike {k:,.0f} US$ "
        f"(extra=fracao do premio da call)",
        prem_put, prem_put / PREM_CALL)
add("T84-A5", "strike put custo zero US$ (extra=queda ate ele)",
    S, 0.0)

# B -- collar strike 81.000 (-10%): um dia, ganho tetado e
# perda = premio liquido (extra = P&L do combo T83).
add("T84-B1", "collar 81k premio liquido US$ "
    "(extra=capital comprometido US$)",
    PREM_CALL - option_premium(81_000.0, "put"),
    S + PREM_CALL - option_premium(81_000.0, "put"))
add("T84-B2", "collar 81k 1 dia BTC -50%: P&L US$ "
    "(extra=P&L combo T83 US$)",
    collar_pnl([-0.50], 81_000.0), combo83_pnl([-0.50]))
add("T84-B3", "collar 81k 1 dia BTC +50%: P&L US$ "
    "(extra=P&L combo T83 US$)",
    collar_pnl([0.50], 81_000.0), combo83_pnl([0.50]))

# C -- custo zero (put ATM vendida): um dia identicamente
# zero; em 30 dias sobra so a convexidade do reset.
add("T84-C1", "custo zero 1 dia BTC -50%: P&L US$ "
    "(extra=P&L 1 dia +50% US$)",
    collar_pnl([-0.50], S), collar_pnl([0.50], S))
add("T84-C2", "custo zero queda -2%/dia 30d: P&L US$ "
    "(extra=P&L alta +2%/dia US$)",
    collar_pnl([-0.02] * DAYS, S), collar_pnl([0.02] * DAYS, S))
side10 = []
for _ in range(DAYS // 2):
    side10 += [0.10, -0.10 / 1.10]
add("T84-C3", "custo zero lateral +-10% 30d: P&L US$ "
    "(extra=decay puro US$)",
    collar_pnl(side10, S), down_value(side10) - S)

# D -- collar 81k em 30 dias (extra = P&L combo T83).
add("T84-D1", "collar 81k queda -2%/dia 30d: P&L US$ "
    "(extra=P&L combo T83 US$)",
    collar_pnl([-0.02] * DAYS, 81_000.0),
    combo83_pnl([-0.02] * DAYS))
add("T84-D2", "collar 81k alta +2%/dia 30d: P&L US$ "
    "(extra=P&L combo T83 US$)",
    collar_pnl([0.02] * DAYS, 81_000.0),
    combo83_pnl([0.02] * DAYS))
add("T84-D3", "collar 81k lateral +-10% 30d: P&L US$ "
    "(extra=P&L combo T83 US$)",
    collar_pnl(side10, 81_000.0), combo83_pnl(side10))

# E -- margem da put vendida: cash-secured soma o strike ao
# capital (extra = % do nocional).
for j, k in enumerate([81_000.0, 72_000.0], 1):
    total = S + PREM_CALL - option_premium(k, "put") + k
    add(f"T84-E{j}", f"capital cash-secured strike {k:,.0f} US$ "
        f"(extra=% nocional)", total, total / S)

# self-checks
assert abs(PREM_CALL - 5_893.13) < 0.01, PREM_CALL
assert abs(option_premium(81_000.0, "put") - 2_207.71) < 0.01
assert abs(option_premium(72_000.0, "put") - 530.40) < 0.01
for r in (-0.50, -0.10, 0.0, 0.50, 1.00):
    assert abs(collar_pnl([r], S)) < 1e-9, r
assert abs(collar_pnl([-0.50], 81_000.0) - 5_314.58) < 0.01
assert abs(collar_pnl([0.50], 81_000.0) - (-3_685.42)) < 0.01
assert abs(collar_pnl([-0.02] * 30, S) - 32_116.13) < 0.01
assert abs(collar_pnl([0.02] * 30, S) - 32_116.13) < 0.01
assert abs(collar_pnl(side10, S) - (-21_654.71)) < 0.01
assert abs(collar_pnl([-0.02] * 30, 81_000.0) - 37_430.71) < 0.01

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t84_collar.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
