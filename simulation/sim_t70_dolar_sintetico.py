#!/usr/bin/env python3
"""Tese 70 -- BTC + DOWN 50/50 rebalanceado: um dolar sintetico?

A T39 rebalanceava so a perna DOWN contra 1 BTC fixo (hedge, exige
buffer de caixa). Aqui as DUAS pernas negociam: capital dividido
50/50 entre BTC e DOWN, rebalanceado de volta a 50/50 a cada dia
vendendo o vencedor e comprando o perdedor. Como o DOWN rende -r
no dia em que o BTC rende +r, o retorno bruto diario da carteira
e zero por construcao -- um caixa sintetico sem emissor de fiat.
A pergunta e o preco dessa estabilidade: taxas do ajuste diario,
funding da perna DOWN, o que acontece sem rebalancear, na
fronteira de +100% e no depeg do wrapper (as duas pernas sao
wBTC: a perna BTC direta e o lastro do DOWN). Grades ilustrativas
sem fonte (taxa spot BTC); medir e M4. Sem deploy, sem dinheiro
real.
"""
import csv
import os

CAPITAL = 90_000.0   # carteira inicial, 50/50 BTC/DOWN
FEE_DOWN = 0.0010    # mint/resgate 10 bps (teto do desenho)
FEE_BTC = 0.0010     # trade spot BTC 10 bps (grade ilustrativa)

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


def static_value(returns):
    """50/50 sem rebalancear: pesos derivam."""
    return 0.5 * CAPITAL * (btc_factor(returns) + down_factor(returns))


def rebalanced_value(returns, fee_down=FEE_DOWN, fee_btc=FEE_BTC,
                     funding_bps_day=0.0):
    """50/50 rebalanceado a cada dia, vendendo o vencedor.

    Ajuste diario A = total*|r|/2 (metade da diferenca entre as
    pernas); custo = A*(fee_down+fee_btc). Funding: bps/dia sobre
    o short 2x dentro da perna DOWN (convencao dos cenarios
    12-13: +3 bps/dia = short recebe), ou seja 2*bps sobre a
    perna DOWN, bps sobre a carteira inteira.
    """
    total = CAPITAL
    for r in returns:
        gross = total  # (1+r)/2 + (1-r)/2 = 1, se r <= 1
        if r > 1.0:
            # DOWN zerado (piso em 0): so a perna BTC resta
            gross = 0.5 * total * (1.0 + r)
        adjust = total * abs(r) / 2.0
        cost = adjust * (fee_down + fee_btc)
        funding = total * funding_bps_day / 10_000.0
        total = gross - cost + funding
    return total


# A -- um dia, bruto: zero exato nos dois sentidos e na fronteira
for i, r in enumerate([-0.50, 0.50, 0.99, 1.00], 1):
    add(f"T70-A{i}", f"1 dia BTC {r:+.0%}: carteira 50/50 bruta US$ (extra=perna BTC)",
        static_value([r]), 0.5 * CAPITAL * (1 + r))
# alem da fronteira o DOWN nao vai negativo: a carteira ganha,
# mas o vault morre e nao ha DOWN novo para recomprar no ajuste
add("T70-A5", "1 dia BTC +150%: carteira bruta US$ (extra=perna DOWN)",
    static_value([1.50]), 0.0)

# B -- custo do rebalanceamento diario: ajuste = |r|/2 da carteira
for i, r in enumerate([0.02, 0.05, 0.10], 1):
    rets = [r, -r / (1 + r)] * 182 + [r]  # 365 dias, BTC termina igual
    val = rebalanced_value(rets)
    add(f"T70-B{i}", f"rebal diario |r|={r:.0%} x365d: carteira US$ (extra=arrasto frac/ano)",
        val, 1.0 - val / CAPITAL)
add("T70-B4", "ajuste diario a |r|=2%: US$ (extra=custo/dia US$)",
    CAPITAL * 0.02 / 2, CAPITAL * 0.02 / 2 * (FEE_DOWN + FEE_BTC))

# C -- sem rebalancear a estabilidade some (decay entra pela metade)
rets = []
for _ in range(5):
    rets += [0.10, -1 / 11]
add("T70-C1", "estatico lateral volatil 10d: carteira US$ (extra=perda frac)",
    static_value(rets), 1.0 - static_value(rets) / CAPITAL)
add("T70-C2", "rebal diario mesmo caminho, liquido taxas: US$ (extra=perda frac)",
    rebalanced_value(rets), 1.0 - rebalanced_value(rets) / CAPITAL)
for i, r in enumerate([0.10, -0.10], 3):
    add(f"T70-C{i}", f"estatico tendencia {r:+.0%}/dia x10: carteira US$ (extra=BTC sozinho)",
        static_value([r] * 10), CAPITAL * btc_factor([r] * 10))

# D -- funding decide o sinal do carry (sensibilidade, nao previsao)
rets_flat = [0.0] * 365
for i, bps in enumerate([3.0, -3.0, -10.0], 1):
    val = rebalanced_value(rets_flat, funding_bps_day=bps)
    add(f"T70-D{i}", f"BTC parado 365d, funding {bps:+.0f} bps/dia: carteira US$ (extra=carry frac/ano)",
        val, val / CAPITAL - 1.0)
# funding que empata o arrasto de taxas a |r|=2%/dia
drag_day = 0.02 / 2 * (FEE_DOWN + FEE_BTC)
add("T70-D4", "funding de equilibrio a |r|=2%: bps/dia (extra=arrasto bps/dia carteira)",
    drag_day * 10_000, drag_day * 10_000)

# E -- wrapper: as duas pernas sao wBTC (direta + lastro do DOWN)
for i, depeg in enumerate([0.13, 1.00], 1):
    val = CAPITAL * (1.0 - depeg)
    add(f"T70-E{i}", f"depeg wBTC {depeg:.0%}, BTC parado: carteira US$ (extra=perda frac)",
        val, depeg)

# self-checks
assert abs(static_value([-0.5]) - CAPITAL) < 1e-9
assert abs(static_value([0.5]) - CAPITAL) < 1e-9
assert abs(static_value([1.0]) - CAPITAL) < 1e-9
assert static_value([1.5]) > CAPITAL  # piso do DOWN em zero
assert abs(rebalanced_value([0.10, -1 / 11], 0.0, 0.0) - CAPITAL) < 1e-9
assert rebalanced_value(rets) > static_value(rets)
assert abs(static_value([0.10] * 10) - static_value([-0.10] * 10)) < 1e-6

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t70_dolar_sintetico.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
