#!/usr/bin/env python3
"""Tese 82 -- DOWN vs short perp direto do detentor.

A T81 comparou o DOWN com a put comprada; nenhuma tese mediu a
alternativa obvia de quem tem acesso a derivativos: abrir o
short de BTC direto num perp, com o mesmo capital de US$ 90.000
e nocional de US$ 90.000 (1x). Num dia os dois payoffs sao
identicos (-1x linear); a diferenca e o caminho: o DOWN reseta
todo dia (compõe na tendencia, sangra decay sigma^2/dia no
lateral, T72) e o perp nao reseta (payoff linear no preco
final, sem decay, mas com funding, taxa taker e liquidacao se
a margem for menor que o capital). Margem isolada de 20% libera
80% do capital e derruba a fronteira de liquidacao de +100%
para +20% de alta; margem cheia (100%) iguala a fronteira do
dia, mas trava o mesmo capital do DOWN. O funding de equilibrio
do perp 1x e sigma^2/dia -- o dobro do f* = sigma^2/2 do vault
(T72), porque o vault recebe funding sobre o short 2x e o
detentor direto so sobre 1x.

Grades ilustrativas sem fonte (M4): margens 10/20/50/100%,
funding +-3 bps/dia, taker 4,5 bps/lado (grade ja usada nos
cenarios centrais), taxa mint/resgate 10 bps (ponta do
invariante). Caminhos a mao, sem serie real (M9). Liquidacao
grossa, antes de margem de manutencao/taxa de liquidacao (a
real vem antes). Sem deploy, sem dinheiro real.
"""
import csv
import math
import os

S = 90_000.0          # capital / nocional / preco inicial
DAYS = 30
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def down_value(rets, start=S):
    v = start
    for r in rets:
        v *= (1.0 - r)
    return v


def perp_value(rets, funding_bps=0.0, start=S):
    """Short perp 1x, margem cheia: linear no preco final mais
    funding diario sobre o nocional a mercado (short recebe se
    funding > 0). Sem liquidacao (margem cheia ate +100%)."""
    ratio = 1.0
    funding = 0.0
    for r in rets:
        funding += funding_bps / 10_000.0 * start * ratio
        ratio *= (1.0 + r)
    return start * (2.0 - ratio) + funding, funding


# A -- fronteira de liquidacao por margem isolada (extra =
# alta que zera a margem, antes de manutencao).
for j, m in enumerate([0.10, 0.20, 0.50, 1.00], 1):
    add(f"T82-A{j}", f"margem isolada {m:.0%}: margem US$ "
        f"(extra=alta que zera a margem)", m * S, m)

# B -- um dia: payoff identico; diferenca e a taxa de ida e
# volta (perp taker 4,5 bps/lado; DOWN mint/resgate 10 bps).
add("T82-B1", "crash -50% 1 dia: DOWN e perp margem cheia US$ "
    "(extra=diferenca US$)", down_value([-0.50]),
    down_value([-0.50]) - perp_value([-0.50])[0])
add("T82-B2", "alta +50% 1 dia: DOWN e perp margem cheia US$ "
    "(extra=diferenca US$)", down_value([0.50]),
    down_value([0.50]) - perp_value([0.50])[0])
add("T82-B3", "ida e volta perp taker 4,5bps/lado US$ "
    "(extra=DOWN mint/resgate 10bps US$)",
    2 * 0.00045 * S, 2 * 0.0010 * S)

# C -- tendencia 30 dias: o reset compoe nos dois sentidos;
# o perp linear ganha menos na queda e perde mais na alta.
for j, r in enumerate([-0.02, 0.02], 1):
    rets = [r] * DAYS
    add(f"T82-C{j}", f"tendencia {r:+.0%}/dia 30d: DOWN US$ "
        f"(extra=perp US$)", down_value(rets),
        perp_value(rets)[0])

# D -- lateral com BTC parado: perp sem decay, DOWN sangra.
for j, amp in enumerate([0.10, 0.02], 1):
    path = []
    for _ in range(DAYS // 2):
        path += [amp, -amp / (1.0 + amp)]
    add(f"T82-D{j}", f"lateral +-{amp:.0%} 30d BTC parado: "
        f"DOWN US$ (extra=perp US$)", down_value(path),
        perp_value(path)[0])

# E -- funding 30 dias com BTC parado (perp) e funding de
# equilibrio contra o decay do DOWN: f* = sigma^2 (1x), o
# dobro do vault 2x da T72. Extra = funding US$ / arrasto ano.
for j, f in enumerate([3.0, -3.0], 1):
    v, fund = perp_value([0.0] * DAYS, funding_bps=f)
    add(f"T82-E{j}", f"BTC parado 30d funding {f:+.0f}bps/dia: "
        f"perp US$ (extra=funding US$)", v, fund)
for j, s in enumerate([0.02, 0.03, 0.05], 3):
    add(f"T82-E{j}", f"funding equilibrio sigma {s:.0%}/dia "
        f"bps/dia (extra=arrasto DOWN/ano)",
        s * s * 10_000.0, 1.0 - math.exp(-s * s * 365))

# F -- capital liberado e sobrevivencia na alta gradual:
# margem 20% libera 80% mas liquida no dia 2 de +10%/dia
# (1,21 > 1,20); margem cheia liquida a +100% acumulado
# (dia 7,27); o DOWN gradual nunca zera em prazo finito.
add("T82-F1", "margem 20%: capital liberado US$ "
    "(extra=% do capital)", 0.80 * S, 0.80)
add("T82-F2", "alta +10%/dia: dia que zera margem 20% "
    "(extra=dia que zera margem cheia)",
    math.log(1.20) / math.log(1.10),
    math.log(2.00) / math.log(1.10))
add("T82-F3", "alta +10%/dia 10d: DOWN US$ (extra=BTC final "
    "US$)", down_value([0.10] * 10), S * 1.10 ** 10)

# self-checks
assert abs(down_value([-0.50]) - perp_value([-0.50])[0]) < 1e-9
assert abs(down_value([0.50]) - perp_value([0.50])[0]) < 1e-9
assert abs(down_value([-0.02] * 30) - 163_022.54) < 0.01
assert abs(perp_value([-0.02] * 30)[0] - 130_906.41) < 0.01
assert abs(perp_value([0.02] * 30)[0] - 16_977.46) < 0.01
path = []
for _ in range(15):
    path += [0.10, -0.10 / 1.10]
assert abs(down_value(path) - 68_345.29) < 0.01
assert abs(perp_value(path)[0] - S) < 1e-6
assert abs(perp_value([0.0] * 30, 3.0)[1] - 810.0) < 1e-9

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t82_down_vs_perp.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
