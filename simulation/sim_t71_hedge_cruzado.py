#!/usr/bin/env python3
"""Tese 71 -- hedge cruzado: DOWN (-1x BTC) protegendo altcoin.

A T39/T69 protegiam exposicao em BTC. E quem tem ETH (ou outra
altcoin) e so tem o DOWN como instrumento inverso? Modelo de um
fator, grade ilustrativa (sem fonte -- medir beta/correlacao reais
e trabalho de dados, nao desta simulacao):

    r_alt = beta * r_btc + eps      (eps = choque idiossincratico)
    r_down = -r_btc                 (bruto, dentro do dia, r_btc < 1)

Carteira: US$ 90.000 em altcoin + h * US$ 90.000 em DOWN
(h = razao de hedge). O DOWN e comprado/mintado com capital
proprio -- nao ha margem -- entao o capital total e
90.000 * (1 + h), e e sobre ele que o retorno honesto se mede.

Perguntas: (A) qual h zera a exposicao ao fator BTC e quanto
capital isso imobiliza; (B) quanto da variancia some e quanto
resta (eps); (C) o que acontece nos dias de cauda, inclusive
quando eps vai contra (alt cai com BTC parado/subindo) e na
fronteira r_btc >= +100%; (D) o custo de carregar o hedge num
lateral volatil (decay do DOWN) e o funding que empataria;
(E) erro de beta: h calibrado para beta=1,2 quando o beta real
do dia e outro.

Sem deploy, sem dinheiro real. Numeros de grade, nao previsao.
"""
import csv
import math
import os

ALT = 90_000.0        # exposicao em altcoin (US$)
BETA = 1.2            # grade ilustrativa: alt amplifica o BTC
SIGMA_BTC = 0.02      # vol diaria do BTC (grade, cf. cenario 18)
SIGMA_EPS = 0.02      # vol idiossincratica diaria (grade)
FEE = 0.0010          # mint/resgate 10 bps (teto do desenho)

rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def portfolio(r_btc, eps, h=BETA, beta=BETA):
    """Valor final (US$) de ALT em altcoin + h*ALT em DOWN, 1 dia."""
    r_alt = beta * r_btc + eps
    r_down = -r_btc if r_btc < 1.0 else -1.0  # piso em zero
    return ALT * (1 + r_alt) + h * ALT * (1 + r_down)


def capital(h=BETA):
    return ALT * (1 + h)


# A -- razao de hedge e capital imobilizado
# exposicao liquida ao fator: beta - h = 0  =>  h = beta
for i, beta in enumerate([0.8, 1.0, 1.2, 1.5], 1):
    add(f"T71-A{i}", f"beta={beta}: DOWN necessario US$ (extra=capital total US$)",
        beta * ALT, capital(beta))
# retorno sobre o capital TOTAL quando o hedge funciona perfeito
# (eps=0, r_btc=-50%): a carteira nao perde, mas tambem nao rende
# sobre 2,2x o capital -- a protecao dilui qualquer ganho do eps
add("T71-A5", "beta=1.2, BTC -50%, eps=0: carteira US$ (extra=retorno s/ capital total)",
    portfolio(-0.50, 0.0), portfolio(-0.50, 0.0) / capital() - 1.0)

# B -- variancia: o que o hedge remove e o que resta
var_unhedged = (BETA * SIGMA_BTC) ** 2 + SIGMA_EPS ** 2
var_hedged = SIGMA_EPS ** 2  # h=beta, eps nao correlacionado
add("T71-B1", "vol diaria alt sem hedge (extra=vol com hedge h=beta)",
    math.sqrt(var_unhedged), math.sqrt(var_hedged))
add("T71-B2", "fracao da variancia removida (extra=correlacao implicita)",
    1 - var_hedged / var_unhedged,
    BETA * SIGMA_BTC / math.sqrt(var_unhedged))
# se eps for maior que o fator, o hedge protege a minoria do risco
for i, s_eps in enumerate([0.01, 0.03], 3):
    v_u = (BETA * SIGMA_BTC) ** 2 + s_eps ** 2
    add(f"T71-B{i}", f"sigma_eps={s_eps:.0%}: fracao variancia removida (extra=vol residual)",
        1 - s_eps ** 2 / v_u, s_eps)

# C -- dias de cauda (h=beta=1.2, capital total US$ 198.000)
cases = [
    (-0.50, 0.0),    # crash limpo: hedge exato
    (-0.50, -0.10),  # crash + choque proprio: eps atravessa inteiro
    (0.0, -0.30),    # alt desaba sozinha: DOWN nao paga nada
    (0.50, 0.0),     # alta limpa: ganho da alt paga a perda do DOWN
    (0.50, -0.30),   # BTC sobe, alt fica p/ tras: DOWN perde mais que a alt ganha
    (1.00, 0.0),     # fronteira: DOWN zera, vault morre
]
for i, (r, eps) in enumerate(cases, 1):
    val = portfolio(r, eps)
    add(f"T71-C{i}", f"BTC {r:+.0%}, eps {eps:+.0%}: carteira US$ (extra=retorno s/ capital)",
        val, val / capital() - 1.0)
# comparacao sem hedge nos mesmos dias (so a perna alt, US$ 90.000)
for i, (r, eps) in enumerate([(-0.50, -0.10), (0.50, -0.30)], 7):
    val = ALT * (1 + BETA * r + eps)
    add(f"T71-C{i}", f"sem hedge BTC {r:+.0%}, eps {eps:+.0%}: alt US$ (extra=retorno)",
        val, val / ALT - 1.0)

# D -- custo de carregar: lateral volatil 10 dias (+-10% BTC,
# eps=0, beta=1.2). A alt volta ao inicio; o DOWN decai (cenario 3)
# e o decay entra multiplicado por h.
rets = []
for _ in range(5):
    rets += [0.10, -1 / 11]
alt_f = 1.0
down_f = 1.0
for r in rets:
    alt_f *= 1 + BETA * r
    down_f *= 1 - r
val = ALT * alt_f + BETA * ALT * down_f
add("T71-D1", "lateral +-10% 10d: carteira US$ (extra=perda s/ capital total)",
    val, 1 - val / capital())
add("T71-D2", "idem: perna alt US$ (extra=perna DOWN US$)",
    ALT * alt_f, BETA * ALT * down_f)
# funding que empataria o decay: short 2x dentro do DOWN recebe
# 2*bps sobre a perna DOWN; perda de 10 dias / (2*h*ALT*10 dias)
loss = capital() - val
add("T71-D3", "funding de equilibrio no lateral: bps/dia (extra=perda 10d US$)",
    loss / (2 * BETA * ALT * 10) * 10_000, loss)
# taxas de montar/desmontar o hedge (10 bps na perna DOWN, 2 lados)
add("T71-D4", "taxas ida e volta do hedge US$ (extra=bps s/ capital total)",
    2 * FEE * BETA * ALT, 2 * FEE * BETA * ALT / capital() * 10_000)

# E -- erro de beta: h=1.2 fixo, beta real do dia diferente
for i, beta_real in enumerate([0.8, 1.6], 1):
    val = portfolio(-0.50, 0.0, h=BETA, beta=beta_real)
    add(f"T71-E{i}", f"beta real {beta_real}, BTC -50%: carteira US$ (extra=exposicao liquida beta-h)",
        val, beta_real - BETA)
# beta que salta no crash (correlacao -> 1 na cauda): beta 1.2 -> 1.8
val = portfolio(-0.50, 0.0, h=BETA, beta=1.8)
add("T71-E3", "beta salta p/ 1.8 no crash BTC -50%: carteira US$ (extra=perda s/ capital)",
    val, 1 - val / capital())

# self-checks
assert abs(portfolio(-0.50, 0.0) - capital()) < 1e-9      # hedge exato
assert abs(portfolio(0.50, 0.0) - capital()) < 1e-9
assert abs(portfolio(0.0, -0.30) - (capital() - 0.30 * ALT)) < 1e-9
assert portfolio(0.50, -0.30) < capital() - 0.30 * ALT     # DOWN perde mais
assert abs(down_f - 0.9123) < 1e-3                        # decay 10d (cenario 3)
assert var_hedged < var_unhedged

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t71_hedge_cruzado.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
