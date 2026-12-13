#!/usr/bin/env python3
"""Tese 75 -- DOWN como colateral de CDP (mintar dolar contra DOWN).

A T68 mediu o loop (tomar BTC contra DOWN e mintar mais DOWN) e a
T74 a reserva do tomador contra BTC. Ninguem mediu o CDP simples:
depositar DOWN e mintar/tomar dolar (stablecoin) contra ele --
o "dolar alavancado na queda" que um protocolo de emprestimo
aceitaria se listasse o DOWN como colateral.

Setup (grades ilustrativas sem fonte -- medir e M4): colateral
US$ 90.000 em DOWN, divida D = US$ 45.000 (LTV 50%), limiar de
liquidacao LT = 75% (liquida quando o colateral vale US$ 60.000).
Comparacao: o mesmo CDP com colateral em BTC (1 BTC a US$ 90.000).

Num dia, o DOWN vale 90.000*(2 - P/P0): liquida com BTC a
+33,33% (P = US$ 120.000), espelho exato do CDP de BTC, que
liquida a -33,33% (US$ 60.000). A simetria quebra no caminho:
(1) tendencia: o colateral DOWN compoe a favor na queda
(1,1^n) e contra na alta (0,9^n) -- liquida em ~3,85 dias de
+10%/dia, quando o BTC so subiu +44,3%, nao +33% num dia;
(2) lateral volatil: o BTC termina igual e o CDP de BTC nao
muda, mas o colateral DOWN derrete pelo decay (T72) -- a
liquidacao chega sem o BTC ir a lugar nenhum;
(3) juros da divida sobem o D e antecipam tudo.
E a cascata tem sinal trocado: liquidar CDP de DOWN vende DOWN
(resgate compra BTC para fechar short, T66) empurrando o BTC
PARA CIMA, o que liquida o proximo CDP de DOWN -- realimentacao
positiva na alta, o espelho da cascata classica de CDP de BTC
na queda. DOWN bruto (funding, custos internos, desconto
T40/T62 fora). Sem serie real (M9), sem deploy, sem dinheiro real.
"""
import csv
import math
import os

P0 = 90_000.0
COLL = 90_000.0
D = 45_000.0
LT = 0.75
LIQ_VALUE = D / LT          # 60.000
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


# A -- fronteira de liquidacao num dia (espelho exato)
# DOWN: 90.000*(2-P/P0)=60.000 -> P/P0=4/3. BTC: P=60.000.
p_liq_down = P0 * (2 - LIQ_VALUE / COLL)
p_liq_btc = LIQ_VALUE
add("T75-A1", "CDP DOWN: BTC de liquidacao 1 dia US$ (extra=alta %)",
    p_liq_down, p_liq_down / P0 - 1)
add("T75-A2", "CDP BTC: BTC de liquidacao 1 dia US$ (extra=queda %)",
    p_liq_btc, p_liq_btc / P0 - 1)
# LTVs iniciais mais agressivos: D=58.500 (65%), D=67.500 (75%=LT)
for i, d in enumerate([58_500.0, 63_000.0], 3):
    lv = d / LT
    p = P0 * (2 - lv / COLL)
    add(f"T75-A{i}", f"CDP DOWN divida US${d:,.0f}: BTC liquidacao US$ (extra=alta %)",
        p, p / P0 - 1)

# B -- tendencia: dias ate liquidar / folga
# Alta +10%/dia: colateral 90.000*0,9^n = 60.000 -> n=ln(2/3)/ln(0,9)
n_rally = math.log(LIQ_VALUE / COLL) / math.log(0.9)
add("T75-B1", "rally +10%/d: dias ate liquidar CDP DOWN (extra=BTC acumulado %)",
    n_rally, 1.1 ** n_rally - 1)
# Alta +2%/dia: 0,98^n=2/3
n_slow = math.log(LIQ_VALUE / COLL) / math.log(0.98)
add("T75-B2", "rally +2%/d: dias ate liquidar CDP DOWN (extra=BTC acumulado %)",
    n_slow, 1.02 ** n_slow - 1)
# Queda -10%/dia x10: colateral e LTV (CDP BTC liquidaria no dia ~3,85)
coll_crash = COLL * 1.1 ** 10
add("T75-B3", "crash -10%/d x10: colateral DOWN US$ (extra=LTV)",
    coll_crash, D / coll_crash)
n_btc_crash = math.log(LIQ_VALUE / COLL) / math.log(0.9)
add("T75-B4", "crash -10%/d: dias ate liquidar CDP BTC (extra=BTC acumulado %)",
    n_btc_crash, 0.9 ** n_btc_crash - 1)

# C -- lateral volatil: liquidacao sem o BTC sair do lugar
for i, (label, cycle) in enumerate(
        [("+-10%", 0.9 * 12 / 11), ("+-5%", 0.95 * (2 - 1 / 1.05)),
         ("+-2%", 0.98 * (2 - 1 / 1.02))], 1):
    # ciclos de 2 dias ate colateral = 60.000
    cycles = math.log(LIQ_VALUE / COLL) / math.log(cycle)
    add(f"T75-C{i}", f"lateral {label}: dias ate liquidar CDP DOWN (extra=fator/ciclo)",
        2 * cycles, cycle)
    coll30 = COLL * cycle ** 15
    add(f"T75-C{i}b", f"lateral {label} 30d: colateral DOWN US$ (extra=LTV)",
        coll30, D / coll30)

# D -- juros da divida (grade 8%/ano) com BTC parado e sem decay:
# D(t)=60.000*0,75... liquida quando D(t)/90.000=LT -> D=67.500
t_int = math.log(LT * COLL / D) / math.log(1.08)
add("T75-D1", "juros 8%/ano BTC parado: anos ate liquidar (extra=divida US$)",
    t_int, D * 1.08 ** t_int)
# juros + lateral +-2% juntos: colateral cai e divida sobe
# resolver numericamente por dia
coll, debt, day = COLL, D, 0
cycle_day = math.sqrt(0.98 * (2 - 1 / 1.02))
while debt / coll < LT and day < 3650:
    coll *= cycle_day
    debt *= 1.08 ** (1 / 365)
    day += 1
add("T75-D2", "juros 8% + lateral +-2%: dias ate liquidar (extra=colateral US$)",
    float(day), coll)

# E -- cascata de sinal trocado (grade T66): liquidar X de DOWN
# resgata e compra BTC p/ fechar short: fluxo = 2*X empurrando
# BTC p/ cima; impacto grade 1% por US$ 10 mi de fluxo (ilustrativo)
for i, x in enumerate([1_000_000.0, 10_000_000.0], 1):
    flow = 2 * x
    impact = flow / 10_000_000.0 * 0.01
    add(f"T75-E{i}", f"liquidar US${x:,.0f} DOWN: compra BTC US$ (extra=impacto grade %)",
        flow, impact)

# F -- quanto de haircut/LTV inicial sobrevive a 90d lateral +-5%?
factor90 = (0.95 * (2 - 1 / 1.05)) ** 45
max_debt = LT * COLL * factor90
add("T75-F1", "sobreviver 90d lateral +-5%: divida max US$ (extra=LTV inicial max)",
    max_debt, max_debt / COLL)
factor90_10 = (0.9 * 12 / 11) ** 45
add("T75-F2", "sobreviver 90d lateral +-10%: divida max US$ (extra=LTV inicial max)",
    LT * COLL * factor90_10, LT * factor90_10)

# self-checks
assert abs(p_liq_down - 120_000.0) < 1e-9
assert abs(p_liq_btc - 60_000.0) < 1e-9
assert abs(n_rally - 3.8484) < 1e-3
assert abs(COLL * 0.9 ** n_rally - LIQ_VALUE) < 1e-6
assert abs(coll_crash - 233_436.82) < 0.01
# lateral +-10% 30d reproduz o fator da T74 (0,7594)
assert abs((0.9 * 12 / 11) ** 15 - 0.7594) < 1e-3
assert abs(D * 1.08 ** t_int - 67_500.0) < 1e-6

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t75_down_cdp.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao", "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
