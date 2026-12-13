#!/usr/bin/env python3
"""Tese 91 -- reset parcial (lambda): suavizar o rebalanceamento.

Todas as teses anteriores aceitaram que, no reset, o vault
ajusta o delta INTEIRO de volta ao alvo -1x (a T90 variou a
frequencia, a T26 trocou o calendario por banda, a T36
reancora assimetricamente -- mas quem ajusta, ajusta tudo).
Ninguem mediu o ajuste parcial: a cada reset, mover so uma
fracao lambda do gap de delta ate o alvo.

Modelo (estado NAV N, delta liquido D em US$ ao preco atual;
comeca N = 90.000, D = -N, o -1x do desenho base). Num dia
com retorno r do BTC: N' = N + D*r; sem trade, o delta escala
com o preco, D_pre = D*(1+r) (quantidades fixas); o alvo e
-N'; o reset parcial negocia lambda*(-N' - D_pre). lambda=1
e o desenho base; lambda=0 nunca rebalanceia (NAV linear no
preco, N0*(2 - P/P0), morre no 2x acumulado).

Tres efeitos, em direcoes opostas:

1. Lateral: lambda pequeno corta o decay -- e o decay E o
   reset. Ida e volta (+10%, -9,09%) por 30 dias: lambda=1
   termina US$ 68.345,29 (-24,06%), lambda=0,5 US$ 81.807,09
   (-9,10%), lambda=0,25 US$ 86.157,99 (-4,27%), lambda=0
   parado em US$ 90.000,00.
2. Tendencia: lambda pequeno entrega a composicao nos DOIS
   sentidos. Queda -2%/dia por 30 dias: lambda=1
   US$ 163.022,54, lambda=0,5 US$ 159.722,92, lambda=0
   US$ 130.906,41. Alta +2%/dia: lambda=1 US$ 49.093,59,
   lambda=0,5 US$ 47.891,89, lambda=0 US$ 16.977,46. E o
   beta deixa de ser -1x: apos um dia de +10%, lambda=0,5
   fica com beta 1,1111 (sobre-hedgeado); apos -10%, 0,9091
   (sub-hedgeado); apos +50%, 2,0000; apos -50%, 0,6667.
   O produto vira uma aposta em reversao a media: sub-exposto
   depois da queda, sobre-exposto depois da alta.
3. Fronteira troca de lado conforme o caminho: crash -50%
   seguido de recuperacao +100% zera o lambda=1 (o reset no
   fundo rearma o -1x que a recuperacao mata), mas lambda=0,5
   termina US$ 45.000,00 e lambda=0 volta a US$ 90.000,00.
   Ja na alta suave de +10%/dia o parcial morre antes:
   lambda=0 zera no dia 8, lambda=0,25 no dia 12, lambda=0,5
   sobrevive 30 dias com US$ 1.216,11 contra US$ 3.815,20 do
   lambda=1. Gap unico de +100% zera qualquer lambda antes
   do reset (o parcial nao mexe na fronteira intraperiodo).

Custo: o giro nao cai com lambda na tendencia -- o gap nao
fechado acumula e o trade seguinte e maior. Na queda
-2%/dia, lambda=0,5 gira 91,43% do giro do lambda=1; na alta
+2%/dia gira 100,39% (mais que o reset cheio). So no lateral
o giro cai de verdade (lambda=0,5: 36,79% do cheio). Suavizar
nao e desconto de execucao; e troca de payoff.

Caminhos a mao, sem serie real (M9); grade maker 1,5 bps/lado
do projeto (sem venue cotada nesta rodada, M4), custo =
giro * taxa sem compor no NAV. NAV bruto de funding/custos
internos salvo a linha de custo. Sem deploy, sem dinheiro
real.
"""
import csv
import os

S = 90_000.0
FEE_MAKER_BPS = 1.5
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def run(returns, lam, start=S):
    """(NAV final, giro total, beta apos o ultimo reset, dia da morte)."""
    nav, delta, turnover = start, -start, 0.0
    for day, r in enumerate(returns, 1):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover, None, day
        delta_pre = delta * (1.0 + r)
        trade = lam * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new
    return nav, turnover, -delta / nav, None


ROUNDTRIP = [0.10, -1.0 / 11.0] * 15       # +10% / -9,09%, 30 dias
DOWN2 = [-0.02] * 30
UP2 = [0.02] * 30
CRASH_RECOVER = [-0.50, 1.00]
UP10 = [0.10] * 30

# A -- lateral: o decay e o reset.
for tag, lam in (("A1", 0.25), ("A2", 0.5), ("A3", 1.0)):
    nav, _, _, _ = run(ROUNDTRIP, lam)
    add(f"T91-{tag}", f"lateral ida-e-volta 30d NAV lambda={lam}",
        nav, nav / S - 1.0)
nav0, _, _, _ = run(ROUNDTRIP, 0.0)
add("T91-A0", "lateral ida-e-volta 30d NAV lambda=0", nav0, 0.0)

# B -- tendencia nos dois sentidos.
for tag, path in (("B1", DOWN2), ("B2", UP2)):
    nav_half, _, _, _ = run(path, 0.5)
    nav_full, _, _, _ = run(path, 1.0)
    nav_none, _, _, _ = run(path, 0.0)
    add(f"T91-{tag}", f"tendencia 30d NAV lambda=0,5 ({tag})",
        nav_half, nav_full)
    add(f"T91-{tag}0", f"tendencia 30d NAV lambda=0 ({tag})",
        nav_none, nav_half / nav_full)

# C -- beta defasado apos um dia (lambda=0,5).
for tag, r in (("C1", 0.10), ("C2", -0.10), ("C3", 0.50), ("C4", -0.50)):
    _, _, beta, _ = run([r], 0.5)
    add(f"T91-{tag}", f"beta apos dia {r:+.0%} lambda=0,5", beta, r)

# D -- fronteira: crash-recuperacao x alta suave.
for tag, lam in (("D0", 0.0), ("D1", 0.5), ("D2", 1.0)):
    nav, _, _, _ = run(CRASH_RECOVER, lam)
    add(f"T91-{tag}", f"crash -50% + recuperacao +100% NAV lambda={lam}",
        nav, lam)
for tag, lam in (("D3", 0.0), ("D4", 0.25)):
    _, _, _, death = run(UP10, lam)
    add(f"T91-{tag}", f"alta suave +10%/dia: dia da morte lambda={lam}",
        float(death), lam)
nav_half, _, _, _ = run(UP10, 0.5)
nav_full, _, _, _ = run(UP10, 1.0)
add("T91-D5", "alta suave +10%/dia 30d NAV lambda=0,5 (extra=lambda=1)",
    nav_half, nav_full)

# E -- giro e custo maker: o gap acumulado cobra o desconto.
for tag, path in (("E1", ROUNDTRIP), ("E2", DOWN2), ("E3", UP2)):
    _, turn_half, _, _ = run(path, 0.5)
    _, turn_full, _, _ = run(path, 1.0)
    add(f"T91-{tag}", f"giro lambda=0,5 / giro lambda=1 ({tag})",
        turn_half / turn_full, turn_half * FEE_MAKER_BPS / 10_000.0)

# Self-checks contra valores calculados a mao / exploracao.
def close(a, b, tol=0.01):
    assert abs(a - b) < tol, (a, b)


close(run(ROUNDTRIP, 1.0)[0], 68_345.29)
close(run(ROUNDTRIP, 0.5)[0], 81_807.09)
close(run(ROUNDTRIP, 0.25)[0], 86_157.99)
close(run(ROUNDTRIP, 0.0)[0], 90_000.00)
close(run(DOWN2, 1.0)[0], 163_022.54)
close(run(DOWN2, 0.5)[0], 159_722.92)
close(run(DOWN2, 0.0)[0], 130_906.41)
close(run(UP2, 1.0)[0], 49_093.59)
close(run(UP2, 0.5)[0], 47_891.89)
close(run(UP2, 0.0)[0], 16_977.46)
close(run([0.10], 0.5)[2], 1.1111, 1e-4)
close(run([-0.10], 0.5)[2], 0.9091, 1e-4)
close(run([0.50], 0.5)[2], 2.0000, 1e-9)
close(run([-0.50], 0.5)[2], 0.6667, 1e-4)
close(run(CRASH_RECOVER, 1.0)[0], 0.00)
close(run(CRASH_RECOVER, 0.5)[0], 45_000.00)
close(run(CRASH_RECOVER, 0.0)[0], 90_000.00)
assert run(UP10, 0.0)[3] == 8
assert run(UP10, 0.25)[3] == 12
close(run(UP10, 0.5)[0], 1_216.11)
close(run(UP10, 1.0)[0], 3_815.20)
close(run([1.00], 0.5)[0], 0.00)          # gap +100% zera qualquer lambda
_, t_half, _, _ = run(DOWN2, 0.5)
_, t_full, _, _ = run(DOWN2, 1.0)
close(t_half / t_full, 0.9143, 1e-4)
_, t_half, _, _ = run(UP2, 0.5)
_, t_full, _, _ = run(UP2, 1.0)
close(t_half / t_full, 1.0039, 1e-4)
_, t_half, _, _ = run(ROUNDTRIP, 0.5)
_, t_full, _, _ = run(ROUNDTRIP, 1.0)
close(t_half / t_full, 0.3679, 1e-4)
# lambda=1 reproduz a recorrencia base do desenho: N*(2 - P/P0) por dia.
close(run([0.10, -1.0 / 11.0], 1.0)[0], S * 0.90 * (2.0 - 1.0 / 1.10))

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t91_reset_parcial.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["key", "descricao",
                                      "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print(f"OK: {len(rows)} linhas, self-checks passaram -> {out}")
