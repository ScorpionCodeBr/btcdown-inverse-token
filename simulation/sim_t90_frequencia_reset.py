#!/usr/bin/env python3
"""Tese 90 -- frequencia do reset: horario x diario x semanal.

Todas as teses anteriores aceitaram o reset diario do desenho
base (a T17 alongou o alvo para mensal, a T26 trocou o
calendario por banda de preco, o pacote da secao 10 usa lote
semanal). Ninguem isolou a frequencia do reset sobre o MESMO
caminho de preco: o reset so enxerga os precos nos instantes
em que acontece, entao mudar a frequencia muda o produto sem
mudar o mercado. Tres efeitos, em direcoes opostas:

1. Variancia intradiaria: ida e volta dentro do dia (+10% e
   retorno ao preco inicial) e invisivel para o reset diario
   (NAV parado), mas o reset de 12h cobra o decay da ida e
   volta: fator 0,981818 por dia. Reset frequente transforma
   variancia que o diario ignora em decay do detentor.
2. Tendencia suave: o reset frequente compoe a favor nos DOIS
   sentidos -- na queda de -2%/dia ganha mais que o diario e
   na alta de +2%/dia perde menos; o semanal e o pior nos
   dois. No limite continuo o fator por dia tende a 1/(1+r),
   o inverso puro do preco: frequencia aproxima o 1/P que o
   desenho declara impossivel de lastrear com BTC finito --
   ao preco dos itens 1 e do custo abaixo.
3. Fronteira: alta suave de +60% num dia liquida o short do
   reset diario (fronteira C1 de +50% por periodo) e zera o
   semanal, mas o reset horario atravessa com NAV positivo,
   porque nenhum intervalo de 1h chega perto da fronteira.
   O que a frequencia NAO muda: salto (gap) de +50% dentro de
   um unico intervalo liquida qualquer frequencia, e +100%
   zera o NAV bruto de todas.

Custo: o ajuste de delta de um reset apos movimento r negocia
4|r| do NAV (short alvo 2V(1-r) contra 2V(1+r) marcados), logo
o custo de execucao por dia cresce com a raiz da frequencia
para a mesma volatilidade diaria: reset horario custa
sqrt(24) = 4,90x o diario na mesma grade de taxa.

Caminhos a mao, sem serie real (M9); grades de taxa sao as do
projeto (maker 1,5 bps/lado, taker 4,5 bps/lado, sem venue
cotada nesta rodada, M4). NAV bruto de funding/custos internos
salvo a linha de custo de execucao. Sem deploy, sem dinheiro
real.
"""
import csv
import math
import os

S = 90_000.0
DAYS = 30
SIGMA_DAILY = 0.03
FEE_MAKER_BPS = 1.5
FEE_TAKER_BPS = 4.5
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def nav_path(prices, start=S):
    """NAV com reset em cada preco da lista (recorrencia base)."""
    v = start
    for p0, p1 in zip(prices, prices[1:], strict=False):
        v = max(v * (2.0 - p1 / p0), 0.0)
    return v


def sampled(prices, step):
    """Precos vistos por um reset a cada `step` amostras."""
    out = prices[::step]
    if out[-1] != prices[-1]:
        out.append(prices[-1])
    return out


# A -- ida e volta intradiaria: +x% e retorno, todo dia, 30 dias.
# Amostras a cada 12h; reset diario ve so os fechamentos (parado).
for tag, x in (("A1", 0.10), ("A2", 0.02)):
    prices = [S]
    for _ in range(DAYS):
        prices.append(S * (1.0 + x))
        prices.append(S)
    daily = nav_path(sampled(prices, 2))
    half = nav_path(prices)
    add(f"T90-{tag}", f"ida-e-volta +{x:.0%} intradiaria 30d: "
        "NAV reset 12h US$ (extra=NAV reset diario US$)",
        half, daily)

# B -- tendencia suave -2%/dia e +2%/dia, amostras a cada 12h.
for tag, r in (("B1", -0.02), ("B2", 0.02)):
    prices = [S * (1.0 + r) ** (i / 2.0) for i in range(2 * DAYS + 1)]
    half = nav_path(prices)
    daily = nav_path(sampled(prices, 2))
    weekly = nav_path(sampled(prices, 14))
    add(f"T90-{tag}", f"tendencia {r:+.0%}/dia 30d: NAV reset "
        "12h US$ (extra=NAV reset diario US$)", half, daily)
    add(f"T90-{tag}W", f"tendencia {r:+.0%}/dia 30d: NAV reset "
        "semanal US$ (extra=razao semanal/diario)",
        weekly, weekly / daily)

# B3/B4 -- limite continuo (reset infinitamente frequente):
# NAV -> S/(1+r)^30, o inverso puro do preco no periodo.
for tag, r in (("B3", -0.02), ("B4", 0.02)):
    prices = [S * (1.0 + r) ** (i / 2.0) for i in range(2 * DAYS + 1)]
    add(f"T90-{tag}", f"tendencia {r:+.0%}/dia 30d: NAV limite "
        "continuo US$ (extra=NAV reset 12h US$)",
        S / (1.0 + r) ** DAYS, nav_path(prices))

# C -- fronteira: alta suave de +60% e +100% num dia, amostras
# horarias. Diario cruza a fronteira C1 (+50%/periodo, liquidado);
# o NAV bruto diario e o da formula, o liquidado e zero.
for tag, total in (("C1", 1.60), ("C2", 2.00)):
    prices = [S * total ** (i / 24.0) for i in range(25)]
    hourly = nav_path(prices)
    daily_gross = nav_path([prices[0], prices[-1]])
    add(f"T90-{tag}", f"alta suave {total - 1:+.0%} em 1 dia: NAV "
        "reset horario US$ (extra=NAV bruto reset diario US$)",
        hourly, daily_gross)

# D -- gap: salto unico de +50% / +100% dentro de um intervalo
# liquida/zera qualquer frequencia (o reset nao ve o caminho).
add("T90-D1", "gap +50% num intervalo: NAV bruto US$ "
    "(extra=NAV liquidado C1 US$)", nav_path([S, 1.5 * S]), 0.0)
add("T90-D2", "gap +100% num intervalo: NAV bruto US$ "
    "(extra=NAV liquidado C1 US$)", nav_path([S, 2.0 * S]), 0.0)

# E -- custo de execucao do reset: ajuste negocia 4|r| do NAV;
# E|r| = sigma_intervalo * sqrt(2/pi), sigma escala com
# 1/sqrt(n). Custo/dia = n * 4 * E|r| * taxa.
def cost_per_day(n_resets, fee_bps):
    sigma_i = SIGMA_DAILY / math.sqrt(n_resets)
    e_abs_r = sigma_i * math.sqrt(2.0 / math.pi)
    return n_resets * 4.0 * e_abs_r * fee_bps / 10_000.0


for tag, n, label in (("E1", 24, "horario"), ("E2", 1, "diario"),
                      ("E3", 1.0 / 7.0, "semanal")):
    c = cost_per_day(n, FEE_MAKER_BPS)
    add(f"T90-{tag}", f"custo execucao reset {label} maker "
        "% NAV/dia (extra=% NAV/ano composto)",
        100.0 * c, 100.0 * (1.0 - (1.0 - c) ** 365))
add("T90-E4", "razao custo horario/diario (extra=custo horario "
    "taker % NAV/dia)", cost_per_day(24, FEE_MAKER_BPS)
    / cost_per_day(1, FEE_MAKER_BPS),
    100.0 * cost_per_day(24, FEE_TAKER_BPS))

# F -- resets por ano (operacao/keeper).
add("T90-F1", "resets/ano horario (extra=resets/ano diario)",
    24 * 365, 365)

# self-checks
# ida e volta: diario parado; 12h = (0,9 x 1,090909)^30 na grade 10%
prices = [S]
for _ in range(DAYS):
    prices += [S * 1.10, S]
assert abs(nav_path(sampled(prices, 2)) - S) < 0.01
assert abs(nav_path(prices)
           - S * (0.9 * (2.0 - 1.0 / 1.10)) ** DAYS) < 0.01
# tendencia: diario = (1-r)^30 fechado; 12h compoe a favor nos
# dois sentidos (ganha mais na queda, perde menos na alta)
for r in (-0.02, 0.02):
    prices = [S * (1.0 + r) ** (i / 2.0) for i in range(2 * DAYS + 1)]
    assert abs(nav_path(sampled(prices, 2))
               - S * (1.0 - r) ** DAYS) < 0.01
    if r < 0:
        assert nav_path(prices) > nav_path(sampled(prices, 2)) \
            > nav_path(sampled(prices, 14))
    else:
        # frequente perde menos na alta; semanal, o pior nos dois
        assert nav_path(prices) > nav_path(sampled(prices, 2)) \
            > nav_path(sampled(prices, 14))
# fronteira suave: horario positivo onde o diario bruto e 40%
# (+60%) ou zero (+100%)
prices = [S * 1.60 ** (i / 24.0) for i in range(25)]
assert abs(nav_path([prices[0], prices[-1]]) - 0.40 * S) < 0.01
assert nav_path(prices) > 0.40 * S
prices = [S * 2.00 ** (i / 24.0) for i in range(25)]
assert nav_path([prices[0], prices[-1]]) == 0.0
assert nav_path(prices) > 0.0
# gap nao depende de frequencia
assert abs(nav_path([S, 1.5 * S]) - 0.5 * S) < 0.01
assert nav_path([S, 2.0 * S]) == 0.0
# limite continuo: fator diario (2-(1+r)^(1/n))^n -> 1/(1+r)
for r in (-0.02, 0.02):
    assert abs((2.0 - (1.0 + r) ** (1.0 / 10000)) ** 10000
               - 1.0 / (1.0 + r)) < 1e-4
# custo escala com sqrt(frequencia)
assert abs(cost_per_day(24, FEE_MAKER_BPS)
           / cost_per_day(1, FEE_MAKER_BPS) - math.sqrt(24)) < 1e-9
assert abs(cost_per_day(1.0 / 7.0, FEE_MAKER_BPS)
           / cost_per_day(1, FEE_MAKER_BPS)
           - 1.0 / math.sqrt(7)) < 1e-9

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t90_frequencia_reset.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
