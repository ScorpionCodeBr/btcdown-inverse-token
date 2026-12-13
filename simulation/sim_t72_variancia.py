#!/usr/bin/env python3
"""Tese 72 -- DOWN como venda de variancia: o premio implicito.

O decay do reset diario ja aparece nos cenarios 3/18/23, mas
nenhum documento o precifica como o que ele e: quem segura DOWN
esta vendido em variancia realizada do BTC. O funding recebido
pelo short 2x e o premio dessa venda; a volatilidade realizada
e o sinistro.

Modelo (bruto, dentro do dia): fator DOWN = 1 - r, r = retorno
simples diario do BTC. Com retorno log do BTC x (media mu,
variancia sigma^2 por dia), Taylor de log(1 - r) = log(2 - e^x)
da, para x pequeno:

    E[log fator DOWN] ~= -mu - sigma^2   por dia

Ou seja: com BTC sem deriva log (mu=0), o detentor perde
sigma^2 por dia em log -- a variancia inteira, nao metade.
Conferencia exata: ciclo de 2 dias que volta ao preco inicial
(+a, depois -a/(1+a)) multiplica o DOWN por
(1-a)(1+a/(1+a)), cujo log/dia tende a -a^2 (cenarios 3/18/23).

O short interno e 2x o NAV, entao funding f (sobre o nocional)
rende 2f por dia sobre o NAV. Equilibrio:

    2f = sigma^2   =>   f* = sigma^2/2,
    sigma_implicita = sqrt(2f)

Grades ilustrativas de sigma/funding (baseline +3 bps/dia e a
sensibilidade de 2025 do projeto; ~+1,5 bps/dia e a ordem de
2026 citada no README). Sem serie real (M9), sem deploy, sem
dinheiro real. Numeros de grade, nao previsao.
"""
import csv
import math
import os

NAV0 = 90_000.0
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


# A -- conferencia exata: ciclo de 2 dias volta ao preco inicial
for i, a in enumerate([0.02, 0.05, 0.10], 1):
    factor = (1 - a) * (1 + a / (1 + a))     # DOWN em 2 dias
    drag_bps_day = -math.log(factor) / 2 * 10_000
    add(f"T72-A{i}", f"ciclo +-{a:.0%} volta ao inicio: fator DOWN 2d (extra=arrasto bps/dia)",
        factor, drag_bps_day)

# B -- arrasto anual com mu=0: exp(-365 sigma^2); o mesmo numero
# e a queda anual do BTC necessaria so para empatar (mu=-sigma^2)
for i, s in enumerate([0.015, 0.02, 0.03, 0.04], 1):
    nav = NAV0 * math.exp(-365 * s * s)
    add(f"T72-B{i}", f"sigma={s:.1%}/dia mu=0: NAV apos 365d US$ (extra=arrasto anual)",
        nav, 1 - nav / NAV0)

# C -- funding de equilibrio e volatilidade implicita do premio
for i, s in enumerate([0.02, 0.03, 0.04, 0.05], 1):
    add(f"T72-C{i}", f"sigma={s:.0%}/dia: funding de equilibrio bps/dia (extra=arrasto bps/dia)",
        s * s / 2 * 10_000, s * s * 10_000)
for i, f_bps in enumerate([1.5, 3.0, 10.0], 5):
    add(f"T72-C{i}", f"funding +{f_bps} bps/dia: sigma implicita/dia (extra=renda bps/dia s/ NAV)",
        math.sqrt(2 * f_bps / 10_000), 2 * f_bps)
# liquido anual (log) com funding constante: -sigma^2 + 2f por dia
for i, (s, f_bps) in enumerate([(0.02, 3.0), (0.03, 3.0), (0.04, 3.0), (0.02, 1.5)], 9):
    nav = NAV0 * math.exp(365 * (-s * s + 2 * f_bps / 10_000))
    add(f"T72-C{i}", f"sigma={s:.0%} funding +{f_bps} bps/dia: NAV 365d US$ (extra=retorno anual)",
        nav, nav / NAV0 - 1)

# D -- leitura variance-swap: realizado acima do implicito e
# sinistro; abaixo, o premio sobra. Grade: f=+3 bps (implicita
# 2,45%/dia) contra realizado 2%/3%/4%.
f = 3.0 / 10_000
for i, s in enumerate([0.02, 0.03, 0.04], 1):
    excess_var_day = s * s - 2 * f           # >0: detentor paga
    add(f"T72-D{i}", f"realizado sigma={s:.0%} vs implicito f=3bps: excesso var/dia (extra=efeito anual log)",
        excess_var_day, -365 * excess_var_day)

# E -- o que publicar: sigma de equilibrio diaria/anualizada
# para o funding corrente (grade), ao lado do NAV.
for i, f_bps in enumerate([1.5, 3.0], 1):
    s_day = math.sqrt(2 * f_bps / 10_000)
    add(f"T72-E{i}", f"funding +{f_bps} bps/dia: sigma equilibrio/dia (extra=anualizada)",
        s_day, s_day * math.sqrt(365))

# self-checks
# cenario 18: +-2% voltando ao inicio, 30 dias -> fator 0,9883
f18 = ((1 - 0.02) * (1 + 0.02 / 1.02)) ** 15
assert abs(f18 - 0.9883) < 1e-3, f18
# cenario 3: +-10% voltando ao inicio, 10 dias -> fator 0,9123
f3 = ((1 - 0.10) * (1 + 0.10 / 1.10)) ** 5
assert abs(f3 - 0.9123) < 1e-3, f3
# equilibrio: sigma=2% pede f=2 bps; f=3 bps implica sigma>2%
assert abs(0.02 ** 2 / 2 * 10_000 - 2.0) < 1e-9
assert math.sqrt(2 * 3 / 10_000) > 0.02
# Taylor confere com o ciclo exato a 2% (3,92 vs 4,00 bps, erro < 2,5%)
exact = -math.log((1 - 0.02) * (1 + 0.02 / 1.02)) / 2
assert abs(exact / 0.02 ** 2 - 1) < 0.025, exact

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t72_variancia.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
