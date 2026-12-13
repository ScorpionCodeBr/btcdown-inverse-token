#!/usr/bin/env python3
"""Tese 87 -- DOWN + strangle VENDIDO: vender volatilidade
para financiar o decay capa o crash e descapa a alta.

A T85/T86 mediram COMPRAR volatilidade junto com o DOWN
(straddle ATM, strangle +-10%). A pergunta espelho: VENDER
o strangle da T86 (call US$ 99.000, put US$ 81.000, premio
recebido US$ 4.904,97 na mesma grade sigma=3%/dia, 30 dias)
para o premio financiar o decay do DOWN no lateral. O
premio cobre so uma fracao do decay lateral e o preco e
estrutural: em um dia, qualquer queda alem de -10% rende o
mesmo teto (a put vendida come o ganho do DOWN dolar a
dolar), enquanto a alta nao tem teto de perda -- o DOWN
perde ate o piso zero e a call vendida continua perdendo
sem limite, com patrimonio negativo a partir de +55% num
dia. Vender volatilidade sobre o DOWN vende justamente o
crash que o token existe para capturar.

Premios por Black-Scholes, r=0, sem skew/smile nem spread,
sigma diario de 3% (mesma grade da T81/T83/T84/T85/T86).
Grades ilustrativas sem fonte (M4). Caminhos a mao, sem
serie real (M9). Opcoes europeias exercidas so no
vencimento (dia 30), sem margem/liquidacao intradiaria
modelada (na pratica a corretora liquida antes do
patrimonio negativo), sem venda de valor temporal nem
ajuste de delta; DOWN bruto de custos internos/funding do
vault. Sem deploy, sem dinheiro real.
"""
import csv
import math
import os

S = 90_000.0          # nocional / preco inicial
K_CALL = 99_000.0     # strike +10%
K_PUT = 81_000.0      # strike -10%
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


PREM_CALL = option_premium(K_CALL, "call")
PREM_PUT = option_premium(K_PUT, "put")
STRANGLE = PREM_CALL + PREM_PUT
CAPITAL = S - STRANGLE  # premio recebido abate o capital


def combo_pnl(rets):
    """P&L: DOWN - call 99k - put 81k (vendidas), menos o
    capital liquido comprometido (90.000 - premio)."""
    p = btc_end(rets)
    payoff = (down_value(rets) - max(p - K_CALL, 0.0)
              - max(K_PUT - p, 0.0))
    return payoff - CAPITAL


def down_pnl(rets):
    return down_value(rets) - S


def bought_combo_pnl(rets):
    """Combo comprado da T86, mesma grade (espelho)."""
    p = btc_end(rets)
    payoff = (down_value(rets) + max(p - K_CALL, 0.0)
              + max(K_PUT - p, 0.0))
    return payoff - (S + STRANGLE)


# A -- o premio e o capital (extra = % do nocional).
add("T87-A1", "premio recebido strangle vendido +-10% 30d "
    "sigma 3%/dia US$ (extra=% nocional)",
    STRANGLE, STRANGLE / S)
add("T87-A2", "capital liquido combo US$ (extra=% nocional)",
    CAPITAL, CAPITAL / S)
add("T87-A3", "premio anualizado 12x/ano US$ "
    "(extra=% nocional)", 12.0 * STRANGLE,
    12.0 * STRANGLE / S)
add("T87-A4", "premio call 99k US$ (extra=premio put 81k US$)",
    PREM_CALL, PREM_PUT)

# B -- um dia (extra = P&L do DOWN sozinho).
add("T87-B1", "combo 1 dia BTC -50%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([-0.50]), down_pnl([-0.50]))
add("T87-B2", "combo 1 dia BTC +50%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([0.50]), down_pnl([0.50]))
add("T87-B3", "combo 1 dia BTC parado: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([0.0]), down_pnl([0.0]))
add("T87-B4", "combo 1 dia BTC +100%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([1.00]), down_pnl([1.00]))
add("T87-B5", "combo 1 dia BTC +200%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([2.00]), down_pnl([2.00]))

# C -- teto, equilibrio e patrimonio zero de um dia
# (extra = P&L do combo comprado da T86 no mesmo ponto).
add("T87-C1", "teto de ganho 1 dia (queda >=10%) US$ "
    "(extra=P&L T86 no crash -50% US$)",
    combo_pnl([-0.50]), bought_combo_pnl([-0.50]))
add("T87-C2", "equilibrio lado alta: alta % "
    "(extra=alta % patrimonio zero)",
    STRANGLE / S, (279_000.0 / 2.0 - S) / S)
add("T87-C3", "patrimonio restante apos 1 dia BTC +50% US$ "
    "(extra=perda DOWN sozinho US$)",
    CAPITAL + combo_pnl([0.50]), -down_pnl([0.50]))

# D -- 30 dias (extra = P&L do DOWN sozinho).
add("T87-D1", "combo queda -2%/dia 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([-0.02] * DAYS), down_pnl([-0.02] * DAYS))
add("T87-D2", "combo alta +2%/dia 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([0.02] * DAYS), down_pnl([0.02] * DAYS))
side10 = []
for _ in range(DAYS // 2):
    side10 += [0.10, -0.10 / 1.10]
add("T87-D3", "combo lateral +-10% 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl(side10), down_pnl(side10))
side2 = []
for _ in range(DAYS // 2):
    side2 += [0.02, -0.02 / 1.02]
add("T87-D4", "combo lateral +-2% 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl(side2), down_pnl(side2))
# fracao do decay lateral que o premio cobre
add("T87-D5", "premio / decay lateral +-10% 30d "
    "(extra=premio / decay lateral +-2%)",
    STRANGLE / -down_pnl(side10),
    STRANGLE / -down_pnl(side2))

# self-checks
assert abs(PREM_CALL - 2_697.25) < 0.01, PREM_CALL
assert abs(PREM_PUT - 2_207.71) < 0.01, PREM_PUT
assert abs(STRANGLE - 4_904.97) < 0.01
assert abs(CAPITAL - 85_095.03) < 0.01
# teto: qualquer queda de um dia alem de -10% rende igual
for r in (-0.10, -0.50, -0.90):
    assert abs(combo_pnl([r]) - 13_904.97) < 0.01, r
assert abs(combo_pnl([0.0]) - 4_904.97) < 0.01
assert abs(combo_pnl([0.50]) - (-76_095.03)) < 0.01
assert abs(combo_pnl([1.00]) - (-166_095.03)) < 0.01
assert abs(combo_pnl([2.00]) - (-256_095.03)) < 0.01
# patrimonio zero em +55% num dia; equilibrio em +5,45%
assert abs(combo_pnl([0.55]) + CAPITAL) < 0.01
assert abs(combo_pnl([STRANGLE / S])) < 0.01
# espelho da T86: vendido + comprado = 2x DOWN sozinho
for rets in ([-0.50], [0.50], side10, [0.02] * DAYS):
    assert abs(combo_pnl(rets) + bought_combo_pnl(rets)
               - 2.0 * down_pnl(rets)) < 0.01

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t87_down_strangle_vendido.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
