#!/usr/bin/env python3
"""Tese 69 — DOWN como hedge de receita futura em BTC (fluxo, nao estoque).

Quem vai RECEBER 1 BTC no futuro (minerador, prestador pago em BTC)
e tem custos em USD quer travar o valor em USD da receita. A T39
tratou o estoque (BTC ja detido); aqui e o fluxo ainda nao recebido.
Comprar DOWN no valor nocional da receita (US$ 90.000) da delta -1
no primeiro dia, mas exige capital igual a 100% do nocional, e o
hedge estatico e long gamma: ganha nas tendencias dos dois lados e
sangra no lateral volatil (decay). Grades ilustrativas sem fonte
(margem de perp, custo de oportunidade); medir e M4. Sem deploy.
"""
import csv
import os

P0 = 90_000.0        # BTC inicial; receita futura = 1 BTC
NOTIONAL = 90_000.0  # DOWN comprado = nocional da receita
FEE = 0.0010         # mint/resgate 10 bps/lado (teto do desenho)
PERP_MARGIN = 0.20   # margem de perp curto (grade ilustrativa)
OPP_RATE = 0.05      # custo de oportunidade a.a. (grade)

rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def down_factor(returns):
    f = 1.0
    for r in returns:
        f *= max(0.0, 1.0 - r)
    return f


def btc_factor(returns):
    f = 1.0
    for r in returns:
        f *= 1.0 + r
    return f


def net_wealth(returns):
    """Receita + DOWN - capital inicial gasto no DOWN."""
    return P0 * btc_factor(returns) + NOTIONAL * down_factor(returns) - NOTIONAL


# A — um dia: hedge perfeito nos dois sentidos (antes de taxas)
for i, r in enumerate([-0.50, 0.50], 1):
    add(f"T69-A{i}", f"1 dia BTC {r:+.0%}: patrimonio liquido US$ (extra=sem hedge)",
        net_wealth([r]), P0 * (1 + r))
add("T69-A3", "taxas montar+desmontar hedge US$ (extra=frac nocional)",
    2 * FEE * NOTIONAL, 2 * FEE)

# B — tendencia multi-dia: hedge estatico e long gamma (ganha dos 2 lados)
for i, (r, n) in enumerate([(0.10, 7), (-0.10, 10), (0.10, 10)], 1):
    rets = [r] * n
    add(f"T69-B{i}", f"tendencia {r:+.0%}/dia x{n}: patrimonio US$ (extra=sem hedge)",
        net_wealth(rets), P0 * btc_factor(rets))

# C — lateral volatil: o preco do gamma e o decay (cenario 3: +-10%, 10d)
rets = []
for _ in range(5):
    rets += [0.10, -1 / 11]
add("T69-C1", "lateral volatil 10d: patrimonio US$ (extra=sangria)",
    net_wealth(rets), P0 - net_wealth(rets))
rets30 = rets * 3
add("T69-C2", "lateral volatil 30d: patrimonio US$ (extra=sangria)",
    net_wealth(rets30), P0 - net_wealth(rets30))

# D — capital: DOWN exige 100% do nocional; perp curto, so a margem
add("T69-D1", "capital p/ hedge via DOWN US$ (extra=frac nocional)",
    NOTIONAL, 1.0)
add("T69-D2", "margem perp curto 20% US$ (extra=capital extra DOWN)",
    PERP_MARGIN * NOTIONAL, NOTIONAL * (1 - PERP_MARGIN))
add("T69-D3", "custo oportunidade capital extra 5%/ano US$ (extra=frac nocional)",
    OPP_RATE * NOTIONAL * (1 - PERP_MARGIN),
    OPP_RATE * (1 - PERP_MARGIN))
# hedge parcial com metade do capital: delta -0,5
add("T69-D4", "hedge 50% capital, BTC -50% 1d: patrimonio US$ (extra=sem hedge)",
    P0 * 0.5 + 0.5 * NOTIONAL * 1.5 - 0.5 * NOTIONAL, P0 * 0.5)

# E — fronteira: dia de +100% zera o DOWN e o hedge morre com a receita dobrada
add("T69-E1", "BTC +100% 1d: patrimonio US$ (extra=sem hedge)",
    net_wealth([1.0]), P0 * 2)
# receita incerta: recebe so 0,5 BTC (hashrate/dificuldade) com hedge cheio
add("T69-E2", "recebe 0,5 BTC, BTC -50%: patrimonio US$ (extra=alvo)",
    0.5 * P0 * 0.5 + NOTIONAL * 1.5 - NOTIONAL, P0)
add("T69-E3", "recebe 0,5 BTC, BTC +50%: patrimonio US$ (extra=alvo)",
    0.5 * P0 * 1.5 + NOTIONAL * 0.5 - NOTIONAL, P0)

# self-checks
assert abs(net_wealth([-0.5]) - P0) < 1e-9
assert abs(net_wealth([0.5]) - P0) < 1e-9
assert net_wealth([0.10] * 7) > P0 and net_wealth([-0.10] * 10) > P0
assert net_wealth(rets) < P0
assert abs(net_wealth([1.0]) - P0) < 1e-9  # receita dobra, hedge zera: alvo exato, sem folga

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t69_hedge_receita.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
