#!/usr/bin/env python3
"""Tese 81 -- DOWN vs put comprada: o hedge de perda limitada.

A T15 mediu puts como mecanismo do vault; nenhuma tese mediu a
escolha do detentor entre comprar DOWN e comprar uma put de BTC
de 30 dias strike no preco (ATM) sobre o mesmo nocional de
US$ 90.000. Os dois pagam igual num crash de um dia (a put
entrega o intrinseco, o DOWN dobra o ganho de -1x), mas o preco
da assimetria difere: a put cobra premio a vista e perde no
maximo o premio na alta; o DOWN nao cobra premio, mas perde
sem teto na alta e sangra decay (sigma^2/dia, T72) no lateral.
Em queda em tendencia o reset diario compoe e o DOWN paga mais
que o intrinseco da put; no lateral volatil os dois sangram,
um por theta, outro por decay -- a comparacao e premio contra
sigma^2 * dias.

Premio por Black-Scholes, r=0, sem skew/smile, sigma diario de
2%/3%/5% (grades ilustrativas sem fonte, M4; vol anualizada =
sigma*sqrt(365)). Caminhos a mao, sem serie real (M9), funding
zero, DOWN bruto alem da taxa onde dita. Sem deploy, sem
dinheiro real.
"""
import csv
import math
import os

S = 90_000.0          # nocional / preco inicial do BTC
DAYS = 30
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def put_premium(sigma_d, days=DAYS, spot=S, strike=S):
    """Put europeia ATM, r=0: P = K*N(-d2) - S*N(-d1)."""
    vol = sigma_d * math.sqrt(days)
    d1 = (math.log(spot / strike) + 0.5 * vol * vol) / vol
    d2 = d1 - vol
    return strike * ncdf(-d2) - spot * ncdf(-d1)


def down_value(rets, start=S):
    """Valor de US$ start em DOWN apos retornos diarios do BTC."""
    v = start
    for r in rets:
        v *= (1.0 - r)
    return v


# A -- premio da put ATM de 30 dias por sigma (extra = % do
# nocional; vol anualizada na descricao).
for j, s in enumerate([0.02, 0.03, 0.05], 1):
    p = put_premium(s)
    add(f"T81-A{j}", f"premio put ATM 30d sigma {s:.0%}/dia "
        f"(vol anual {s*math.sqrt(365):.1%}, extra=% nocional)",
        p, p / S)

# B -- crash de um dia -50% e BTC parado ate o vencimento:
# put paga intrinseco menos premio (sigma 3%); DOWN paga o
# ganho -1x cheio. Extra = ganho liquido do hedge.
prem = put_premium(0.03)
add("T81-B1", "crash -50% 1 dia: put recebe US$ (extra=ganho "
    "liquido do hedge)", 45_000.0, 45_000.0 - prem)
add("T81-B2", "crash -50% 1 dia: DOWN vale US$ (extra=ganho "
    "do hedge)", down_value([-0.50]), down_value([-0.50]) - S)

# C -- alta de um dia +50%: a put perde so o premio; o DOWN
# perde metade do nocional. Extra = perda do hedge.
add("T81-C1", "alta +50% 1 dia: put perde US$ (extra=perda "
    "% nocional)", prem, prem / S)
add("T81-C2", "alta +50% 1 dia: DOWN vale US$ (extra=perda "
    "US$)", down_value([0.50]), S - down_value([0.50]))

# D -- queda em tendencia -2%/dia x 30: o reset compoe no DOWN
# e paga alem do intrinseco da put. Extra = preco final do BTC.
rets = [-0.02] * DAYS
btc_end = S * 0.98 ** DAYS
add("T81-D1", "queda -2%/dia 30d: DOWN vale US$ (extra=BTC "
    "final US$)", down_value(rets), btc_end)
add("T81-D2", "queda -2%/dia 30d: put recebe US$ (extra=ganho "
    "liquido)", S - btc_end, S - btc_end - prem)

# E -- lateral volatil com BTC parado no fim: put vence zero
# (perde o premio), DOWN sangra decay. Extra = perda US$.
for j, amp in enumerate([0.10, 0.02], 1):
    path = []
    for _ in range(DAYS // 2):
        path += [amp, -amp / (1.0 + amp)]  # volta ao preco
    v = down_value(path)
    add(f"T81-E{j}", f"lateral +-{amp:.0%} 30d BTC parado: DOWN "
        f"vale US$ (extra=perda US$)", v, S - v)
add("T81-E3", "lateral 30d BTC parado: put perde o premio US$ "
    "(extra=% nocional)", prem, prem / S)

# F -- custo de carregar o hedge por um ano: rolar a put ATM
# de 30 dias 12,17x (sigma 3%) contra o arrasto sigma^2 do
# DOWN (T72, mu=0, sem funding) e dias de decay que igualam
# um premio. Extra = % ao ano / premio.
roll = prem * 365.0 / DAYS
add("T81-F1", "rolar put 30d por 1 ano US$ (extra=% nocional/"
    "ano)", roll, roll / S)
drag = 1.0 - math.exp(-0.03 ** 2 * 365)
add("T81-F2", "arrasto DOWN 1 ano sigma 3%/dia US$ (extra=% "
    "nocional/ano)", drag * S, drag)
add("T81-F3", "dias de decay sigma 3% p/ igualar 1 premio "
    "(extra=premio US$)", -math.log(1.0 - prem / S) / 0.03 ** 2,
    prem)

# self-checks
assert abs(down_value([-0.50]) - 135_000.0) < 1e-9
assert abs(down_value([0.50]) - 45_000.0) < 1e-9
# premio ATM ~ 0,4 * S * sigma * sqrt(dias) (aprox. conhecida)
approx = 0.4 * S * 0.03 * math.sqrt(DAYS)
assert abs(prem - approx) / prem < 0.02
# put-call parity com r=0 e S=K: put == call; d1 = vol/2
vol = 0.03 * math.sqrt(DAYS)
assert abs(prem - S * (2 * ncdf(vol / 2) - 1)) < 1e-6
# lateral +-10% 30d reproduz o decay conhecido (-24,06%)
path = []
for _ in range(15):
    path += [0.10, -0.10 / 1.10]
assert abs(down_value(path) - 68_345.36) < 1.0

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t81_down_vs_put.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
