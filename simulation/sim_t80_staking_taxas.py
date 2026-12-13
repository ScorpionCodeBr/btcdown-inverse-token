#!/usr/bin/env python3
"""Tese 80 -- staking das taxas de mint/resgate: rendimento ou reciclagem?

Nenhuma tese mediu distribuir as taxas de fluxo do desenho
(0,05%-0,1% por mint/resgate, invariante) a quem trava DOWN
(staking), o "rendimento" que produtos vizinhos anunciam. A
conta e de fluxo contra estoque: rendimento diario por DOWN
travado = taxa * turnover / fracao travada, onde turnover =
volume diario de mint+resgate / NAV. Para esse rendimento
pagar o arrasto de variancia da T72 (sigma^2 ao dia em log,
mu=0, sem funding), o turnover precisa ser sigma^2/(taxa) --
dezenas a centenas de por cento do NAV por dia. E a taxa nao
vem de fora: quem paga e o fluxo de entrada/saida, ou seja,
os proprios detentores presentes e futuros; desviar a taxa
ao staking tambem a tira do fundo de seguro e do keeper.

NAV de referencia US$ 90.000. Taxas 5 e 10 bps sao as pontas
do invariante do desenho; turnovers de 1%/5%/10% ao dia e
fracoes travadas sao grades ilustrativas sem fonte (M4).
Caminhos a mao, sem serie real (M9). Sem deploy, sem
dinheiro real.
"""
import csv
import math
import os

NAV = 90_000.0
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def yield_day(fee, turnover, staked=1.0):
    """Rendimento diario por US$ travado: taxa*turnover/fracao."""
    return fee * turnover / staked


# A -- rendimento anual (composto) por turnover, taxa de 10 bps,
# todos travados (fracao=1): o teto honesto do anuncio.
for j, t in enumerate([0.01, 0.05, 0.10, 0.40], 1):
    y = yield_day(0.0010, t)
    add(f"T80-A{j}", f"rendimento/ano taxa 10bps turnover {t:.0%}/dia "
        f"(extra=rendimento/dia)", (1.0 + y) ** 365 - 1.0, y)

# B -- turnover de equilibrio p/ pagar o arrasto sigma^2/dia
# (T72, mu=0, sem funding), todos travados; extra = volume
# diario em US$ sobre o NAV de referencia.
for j, (s, fee) in enumerate([(0.02, 0.0010), (0.02, 0.0005),
                              (0.03, 0.0010), (0.05, 0.0010)], 1):
    t = s * s / fee
    add(f"T80-B{j}", f"turnover equilibrio sigma {s:.0%} taxa "
        f"{fee*1e4:.0f}bps (extra=volume US$/dia)", t, t * NAV)

# C -- se so uma fracao trava, o rendimento por travado sobe
# na mesma proporcao -- mas quem nao trava paga a taxa sem
# receber, e o travado nao sai no dia mau (ver E).
for j, frac in enumerate([0.50, 0.25, 0.10], 1):
    y = yield_day(0.0010, 0.05, frac)
    add(f"T80-C{j}", f"rendimento/ano turnover 5%/dia fracao travada "
        f"{frac:.0%} (extra=rendimento/dia)", (1.0 + y) ** 365 - 1.0, y)

# D -- reciclagem: um detentor que entra e sai paga 2*taxa;
# quantos dias de rendimento (turnover 5%/dia, todos travados)
# p/ recuperar o proprio round-trip. E o volume anual que o
# equilibrio de B1 exige, em multiplos do NAV.
for j, fee in enumerate([0.0010, 0.0005], 1):
    days = 2.0 * fee / yield_day(fee, 0.05)
    add(f"T80-D{j}", f"dias de rendimento p/ recuperar round-trip "
        f"taxa {fee*1e4:.0f}bps (extra=custo round-trip)",
        days, 2.0 * fee)
t_eq = 0.02 ** 2 / 0.0010
add("T80-D3", "volume anual no equilibrio sigma 2% taxa 10bps "
    "(extra=x NAV/ano)", t_eq * 365 * NAV, t_eq * 365)

# E -- trava contra cauda: dias de rendimento no equilibrio
# (sigma 2%, 4 bps/dia) p/ pagar a perda de um dia de BTC
# +50% sem poder sair (-50% do travado), e de +90% (-90%).
for j, r in enumerate([0.50, 0.90], 1):
    days = -math.log(1.0 - r) / 0.02 ** 2
    add(f"T80-E{j}", f"dias de rendimento equilibrio p/ pagar dia "
        f"BTC +{r:.0%} travado (extra=perda)", days, r)

# F -- a taxa desviada e a que financiaria seguro/keeper:
# receita diaria da taxa a turnover de 5%/dia sobre o NAV de
# referencia, e quantas semanas dela somam 1% do NAV.
rev_day = 0.0010 * 0.05 * NAV
add("T80-F1", "receita diaria da taxa 10bps turnover 5%/dia US$ "
    "(extra=% NAV/dia)", rev_day, rev_day / NAV)
add("T80-F2", "semanas de receita p/ somar 1% do NAV "
    "(extra=1% do NAV US$)", 0.01 * NAV / rev_day / 7.0, 0.01 * NAV)

# self-checks
assert abs(yield_day(0.0010, 0.40) - 0.02 ** 2) < 1e-12  # B1 fecha
assert abs((1.0 + yield_day(0.0010, 0.01)) ** 365 - 1 - 0.003656) < 1e-5
assert abs(0.05 ** 2 / 0.0010 - 2.5) < 1e-12  # sigma 5%: 250%/dia
assert abs(yield_day(0.0010, 0.05, 0.10)
           - 10 * yield_day(0.0010, 0.05)) < 1e-15
assert abs(2.0 * 0.0010 / yield_day(0.0010, 0.05) - 40.0) < 1e-9
assert rev_day == 4.50

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t80_staking_taxas.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
