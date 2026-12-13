#!/usr/bin/env python3
"""Tese 88 -- DOWN + iron condor: a versao de risco definido
da T87 (strangle vendido) devolve o crash alem das asas,
mas cobra um terco do premio e ainda deixa patrimonio
negativo na alta extrema.

A T87 vendeu o strangle +-10% (call US$ 99.000, put
US$ 81.000), recebeu US$ 4.904,97, capou qualquer queda
de um dia alem de -10% em US$ 13.904,97 e descapou a
perda de alta (patrimonio zero a +55% num dia). A correcao
classica e comprar as asas: put US$ 72.000 (-20%) e call
US$ 108.000 (+20%), formando um iron condor sobre o DOWN.
As asas custam US$ 1.618,74 (33,00% do premio vendido) e o
premio liquido cai para US$ 3.286,23. Fora das asas o combo
volta a ser o DOWN sozinho menos US$ 5.713,77 (largura do
spread US$ 9.000 menos o premio liquido): o crash de -50%
rende US$ 39.286,23 contra US$ 45.000,00 do DOWN sozinho e
US$ 13.904,97 da T87, e a alta de +100% perde
US$ 95.713,77 -- perda com teto, mas maior que o capital
liquido de US$ 86.713,77, ou seja patrimonio de
-US$ 9.000,00: risco definido nas opcoes nao e piso zero
no combo, porque o DOWN zera e o spread ainda deve
US$ 9.000,00. Dentro dos strikes o premio financia menos
decay que a T87 (15,18% do lateral +-10%/dia contra
22,65%; 3,12x o lateral +-2%/dia contra 4,66x).

Premios por Black-Scholes, r=0, sem skew/smile nem spread,
sigma diario de 3% (mesma grade da T81/T83/T84/T85/T86/T87).
Grades ilustrativas sem fonte (M4). Caminhos a mao, sem
serie real (M9). Opcoes europeias exercidas so no
vencimento (dia 30), sem margem/liquidacao intradiaria
modelada; DOWN bruto de custos internos/funding do vault.
Sem deploy, sem dinheiro real.
"""
import csv
import math
import os

S = 90_000.0          # nocional / preco inicial
K_CALL = 99_000.0     # strike vendido +10%
K_PUT = 81_000.0      # strike vendido -10%
K_CALL_WING = 108_000.0  # asa comprada +20%
K_PUT_WING = 72_000.0    # asa comprada -20%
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
PREM_CALL_WING = option_premium(K_CALL_WING, "call")
PREM_PUT_WING = option_premium(K_PUT_WING, "put")
SOLD = PREM_CALL + PREM_PUT
WINGS = PREM_CALL_WING + PREM_PUT_WING
NET = SOLD - WINGS
CAPITAL = S - NET  # premio liquido abate o capital
WIDTH = K_CALL_WING - K_CALL  # 9.000, igual nos dois lados
MAX_CONDOR_LOSS = WIDTH - NET


def combo_pnl(rets):
    """P&L: DOWN - strangle vendido + asas compradas,
    menos o capital liquido (90.000 - premio liquido)."""
    p = btc_end(rets)
    payoff = (down_value(rets) - max(p - K_CALL, 0.0)
              - max(K_PUT - p, 0.0) + max(p - K_CALL_WING, 0.0)
              + max(K_PUT_WING - p, 0.0))
    return payoff - CAPITAL


def down_pnl(rets):
    return down_value(rets) - S


def t87_pnl(rets):
    """Combo da T87, mesma grade (sem asas)."""
    p = btc_end(rets)
    payoff = (down_value(rets) - max(p - K_CALL, 0.0)
              - max(K_PUT - p, 0.0))
    return payoff - (S - SOLD)


# A -- premios e capital (extra = % do nocional).
add("T88-A1", "premio liquido iron condor US$ "
    "(extra=% nocional)", NET, NET / S)
add("T88-A2", "capital liquido combo US$ (extra=% nocional)",
    CAPITAL, CAPITAL / S)
add("T88-A3", "custo das asas +-20% US$ "
    "(extra=% do premio vendido)", WINGS, WINGS / SOLD)
add("T88-A4", "premio liquido anualizado 12x/ano US$ "
    "(extra=% nocional)", 12.0 * NET, 12.0 * NET / S)
add("T88-A5", "perda maxima do condor (largura-premio) US$ "
    "(extra=largura do spread US$)", MAX_CONDOR_LOSS, WIDTH)

# B -- um dia (extra = P&L do DOWN sozinho).
add("T88-B1", "combo 1 dia BTC -50%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([-0.50]), down_pnl([-0.50]))
add("T88-B2", "combo 1 dia BTC +50%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([0.50]), down_pnl([0.50]))
add("T88-B3", "combo 1 dia BTC parado: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([0.0]), down_pnl([0.0]))
add("T88-B4", "combo 1 dia BTC +100%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([1.00]), down_pnl([1.00]))
add("T88-B5", "combo 1 dia BTC +200%: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([2.00]), down_pnl([2.00]))

# C -- plato, equilibrio e patrimonio na alta extrema
# (extra = P&L do combo da T87 no mesmo ponto).
add("T88-C1", "plato 1 dia queda -10% a -20% US$ "
    "(extra=P&L T87 no crash -50% US$)",
    combo_pnl([-0.10]), t87_pnl([-0.50]))
add("T88-C2", "equilibrio lado alta: alta % "
    "(extra=patrimonio apos 1 dia +100% US$)",
    NET / S, CAPITAL + combo_pnl([1.00]))
add("T88-C3", "combo 1 dia BTC +50% US$ "
    "(extra=P&L T87 em +50% US$)",
    combo_pnl([0.50]), t87_pnl([0.50]))

# D -- 30 dias (extra = P&L do DOWN sozinho).
add("T88-D1", "combo queda -2%/dia 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([-0.02] * DAYS), down_pnl([-0.02] * DAYS))
add("T88-D2", "combo alta +2%/dia 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl([0.02] * DAYS), down_pnl([0.02] * DAYS))
side10 = []
for _ in range(DAYS // 2):
    side10 += [0.10, -0.10 / 1.10]
add("T88-D3", "combo lateral +-10% 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl(side10), down_pnl(side10))
side2 = []
for _ in range(DAYS // 2):
    side2 += [0.02, -0.02 / 1.02]
add("T88-D4", "combo lateral +-2% 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    combo_pnl(side2), down_pnl(side2))
add("T88-D5", "premio liquido / decay lateral +-10% 30d "
    "(extra=premio liquido / decay lateral +-2%)",
    NET / -down_pnl(side10), NET / -down_pnl(side2))

# self-checks
assert abs(SOLD - 4_904.97) < 0.01
assert abs(PREM_CALL_WING - 1_088.34) < 0.01, PREM_CALL_WING
assert abs(PREM_PUT_WING - 530.40) < 0.01, PREM_PUT_WING
assert abs(WINGS - 1_618.74) < 0.01
assert abs(NET - 3_286.23) < 0.01
assert abs(CAPITAL - 86_713.77) < 0.01
assert abs(MAX_CONDOR_LOSS - 5_713.77) < 0.01
# plato entre -10% e -20% num dia
for r in (-0.10, -0.15, -0.20):
    assert abs(combo_pnl([r]) - 12_286.23) < 0.01, r
# fora das asas: combo = DOWN sozinho - perda maxima do condor
for rets in ([-0.50], [0.50], [-0.02] * DAYS, [0.02] * DAYS):
    assert abs(combo_pnl(rets) - down_pnl(rets)
               + MAX_CONDOR_LOSS) < 0.01, rets
assert abs(combo_pnl([0.0]) - NET) < 0.01
assert abs(combo_pnl([1.00]) - (-95_713.77)) < 0.01
assert abs(combo_pnl([2.00]) - combo_pnl([1.00])) < 0.01
# patrimonio negativo de exatamente a largura na alta extrema
assert abs(CAPITAL + combo_pnl([1.00]) + WIDTH) < 0.01
# equilibrio em +3,65% de alta num dia
assert abs(combo_pnl([NET / S])) < 0.01

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t88_iron_condor.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
