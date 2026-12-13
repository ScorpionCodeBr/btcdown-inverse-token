#!/usr/bin/env python3
"""Tese 89 -- DOWN + asas assimetricas: comprar so uma asa
do iron condor da T88.

A T88 comprou as duas asas +-20% (put US$ 72.000 por
US$ 530,40; call US$ 108.000 por US$ 1.088,34) sobre o
strangle vendido +-10% da T87. As asas nao custam o mesmo:
a call custa 2,05x a put, porque +-20% aritmetico nao e
simetrico em log (ln 1,2 = 0,182 contra |ln 0,8| = 0,223;
a put esta mais longe). E nao entregam o mesmo: a asa put
devolve o crash (o produto), a asa call so poe teto numa
perda que ja passa do capital (patrimonio -US$ 9.000,00
na alta extrema, piso nao restaurado). Comprar so a asa
put mantem premio liquido maior, devolve o crash com
desconto menor que o condor inteiro e financia mais decay;
o preco e a call vendida nua: alta sem teto, patrimonio
zero a +55% num dia, igual a T87. Comprar so a asa call
faz o inverso: paga o dobro para continuar com o crash
capado. Sensibilidade: com asa put log-simetrica
(US$ 75.000 = 90.000/1,2) a assimetria de preco encolhe,
mas a largura menor ate melhora o desconto do crash --
parte da vantagem e convencao de strike, nao almoco gratis,
e com skew real de queda a put encarece e a call barateia.

Premios por Black-Scholes, r=0, sem skew/smile nem spread,
sigma diario de 3% (mesma grade da T81-T88). Grades
ilustrativas sem fonte (M4). Caminhos a mao, sem serie
real (M9). Opcoes europeias exercidas so no vencimento
(dia 30), sem margem/liquidacao intradiaria modelada;
DOWN bruto de custos internos/funding do vault.
Sem deploy, sem dinheiro real.
"""
import csv
import math
import os

S = 90_000.0
K_CALL = 99_000.0
K_PUT = 81_000.0
K_CALL_WING = 108_000.0
K_PUT_WING = 72_000.0
K_PUT_WING_LOG = 75_000.0  # 90.000/1,2, log-simetrica a call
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
        v = max(v * (1.0 - r), 0.0)
    return v


def btc_end(rets, start=S):
    p = start
    for r in rets:
        p *= (1.0 + r)
    return p


PREM_CALL = option_premium(K_CALL, "call")
PREM_PUT = option_premium(K_PUT, "put")
WING_CALL = option_premium(K_CALL_WING, "call")
WING_PUT = option_premium(K_PUT_WING, "put")
WING_PUT_LOG = option_premium(K_PUT_WING_LOG, "put")
SOLD = PREM_CALL + PREM_PUT
NET_PUT = SOLD - WING_PUT          # so asa put
NET_CALL = SOLD - WING_CALL        # so asa call
NET_BOTH = SOLD - WING_PUT - WING_CALL  # T88
NET_PUT_LOG = SOLD - WING_PUT_LOG


def combo_pnl(rets, put_wing=None, call_wing=False):
    net = SOLD
    if put_wing is not None:
        net -= option_premium(put_wing, "put")
    if call_wing:
        net -= WING_CALL
    p = btc_end(rets)
    payoff = (down_value(rets) - max(p - K_CALL, 0.0)
              - max(K_PUT - p, 0.0))
    if put_wing is not None:
        payoff += max(put_wing - p, 0.0)
    if call_wing:
        payoff += max(p - K_CALL_WING, 0.0)
    return payoff - (S - net)


def put_only(rets):
    return combo_pnl(rets, put_wing=K_PUT_WING)


def call_only(rets):
    return combo_pnl(rets, call_wing=True)


def both(rets):
    return combo_pnl(rets, put_wing=K_PUT_WING, call_wing=True)


def down_pnl(rets):
    return down_value(rets) - S


# A -- premios (extra = % do nocional, salvo dito).
add("T89-A1", "premio liquido so asa put US$ "
    "(extra=% nocional)", NET_PUT, NET_PUT / S)
add("T89-A2", "premio liquido so asa call US$ "
    "(extra=% nocional)", NET_CALL, NET_CALL / S)
add("T89-A3", "custo asa put US$ (extra=% premio vendido)",
    WING_PUT, WING_PUT / SOLD)
add("T89-A4", "custo asa call US$ (extra=razao call/put)",
    WING_CALL, WING_CALL / WING_PUT)
add("T89-A5", "premio so asa put anualizado 12x US$ "
    "(extra=% nocional)", 12.0 * NET_PUT, 12.0 * NET_PUT / S)

# B -- um dia (extra = combo T88 no mesmo ponto, salvo dito).
add("T89-B1", "so asa put 1 dia BTC -50%: P&L US$ "
    "(extra=P&L T88 US$)", put_only([-0.50]), both([-0.50]))
add("T89-B2", "so asa put 1 dia BTC +50%: P&L US$ "
    "(extra=P&L T88 US$)", put_only([0.50]), both([0.50]))
add("T89-B3", "so asa put 1 dia BTC +100%: P&L US$ "
    "(extra=P&L so asa call US$)",
    put_only([1.00]), call_only([1.00]))
add("T89-B4", "so asa call 1 dia BTC -50%: P&L US$ "
    "(extra=P&L T88 US$)", call_only([-0.50]), both([-0.50]))
add("T89-B5", "so asa call 1 dia BTC +100%: P&L US$ "
    "(extra=patrimonio restante US$)",
    call_only([1.00]), (S - NET_CALL) + call_only([1.00]))

# C -- 30 dias (extra = P&L DOWN sozinho, salvo dito).
add("T89-C1", "so asa put queda -2%/dia 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    put_only([-0.02] * DAYS), down_pnl([-0.02] * DAYS))
add("T89-C2", "so asa put alta +2%/dia 30d: P&L US$ "
    "(extra=P&L DOWN sozinho US$)",
    put_only([0.02] * DAYS), down_pnl([0.02] * DAYS))
side10 = []
for _ in range(DAYS // 2):
    side10 += [0.10, -0.10 / 1.10]
add("T89-C3", "so asa put lateral +-10% 30d: P&L US$ "
    "(extra=P&L T88 US$)", put_only(side10), both(side10))
side2 = []
for _ in range(DAYS // 2):
    side2 += [0.02, -0.02 / 1.02]
add("T89-C4", "so asa put lateral +-2% 30d: P&L US$ "
    "(extra=P&L T88 US$)", put_only(side2), both(side2))

# D -- financiamento, equilibrio, cauda nua.
add("T89-D1", "premio so asa put / decay lateral +-10% "
    "(extra=/ decay lateral +-2%)",
    NET_PUT / -down_pnl(side10), NET_PUT / -down_pnl(side2))
add("T89-D2", "equilibrio alta so asa put % "
    "(extra=equilibrio so asa call %)",
    NET_PUT / S, NET_CALL / S)
add("T89-D3", "alta 1 dia patrimonio zero so asa put % "
    "(extra=patrimonio apos +100% US$)",
    0.55, (S - NET_PUT) + put_only([1.00]))

# E -- sensibilidade log-simetrica da asa put.
add("T89-E1", "custo asa put log-simetrica 75k US$ "
    "(extra=premio liquido US$)", WING_PUT_LOG, NET_PUT_LOG)
add("T89-E2", "asa put 75k crash -50% 1 dia: P&L US$ "
    "(extra=P&L so asa put 72k US$)",
    combo_pnl([-0.50], put_wing=K_PUT_WING_LOG),
    put_only([-0.50]))

# self-checks
assert abs(SOLD - 4_904.97) < 0.01
assert abs(WING_PUT - 530.40) < 0.01
assert abs(WING_CALL - 1_088.34) < 0.01
assert abs(NET_BOTH - 3_286.23) < 0.01
assert abs(NET_PUT - 4_374.57) < 0.05, NET_PUT
assert abs(NET_CALL - 3_816.63) < 0.05, NET_CALL
# crash: so asa put = DOWN sozinho - (largura - premio liquido)
width = K_PUT - K_PUT_WING
assert abs(put_only([-0.50]) - down_pnl([-0.50])
           + (width - NET_PUT)) < 0.01
assert abs(put_only([-0.02] * DAYS) - down_pnl([-0.02] * DAYS)
           + (width - NET_PUT)) < 0.01
# alta: asa put expira sem valor, combo = T87 - custo da asa
assert abs(put_only([0.50]) - (-76_095.03) + WING_PUT) < 0.05
# patrimonio zero a +55% num dia (call vendida nua)
assert abs((S - NET_PUT) + put_only([0.55])) < 0.01
# so asa call: crash continua capado, patrimonio -largura
assert abs(call_only([-0.50]) - 12_816.63) < 0.05
assert abs((S - NET_CALL) + call_only([1.00]) + width) < 0.01
# equilibrio em alta de um dia = premio liquido / nocional
assert abs(put_only([NET_PUT / S])) < 0.01
assert abs(call_only([NET_CALL / S])) < 0.01
# lateral: opcoes expiram sem valor, diferenca p/ T88 = asa call
assert abs(put_only(side10) - both(side10) - WING_CALL) < 0.01
assert abs(put_only(side2) - both(side2) - WING_CALL) < 0.01

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t89_asas_assimetricas.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
