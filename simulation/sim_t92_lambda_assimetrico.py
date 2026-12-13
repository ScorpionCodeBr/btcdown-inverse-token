#!/usr/bin/env python3
"""Tese 92 -- lambda assimetrico / dependente de estado.

A T91 deixou a ressalva: lambda dependente de estado (maior
perto da fronteira) nao foi medido. Esta tese mede tres
regras sobre o mesmo modelo de delta da T91 (N comeca
90.000, D = -N; dia com retorno r: N' = N + D*r, delta
pre-reset D*(1+r), alvo -N', trade = lambda * gap):

1. CATRACA de seguranca: lambda=1 apos dia de alta (fecha o
   sobre-hedge que mata na alta suave), lambda=0,5 apos dia
   de queda (mantem parte do desconto de decay e a
   sobrevivencia ao V). Resultado: alta suave +10%/dia e
   alta +2%/dia terminam EXATAMENTE como o lambda=1
   (US$ 3.815,20 e US$ 49.093,59) e crash -50% +
   recuperacao +100% termina em US$ 45.000,00 como o
   lambda=0,5 -- as duas fronteiras boas ao mesmo tempo.
   O preco esta na queda: -2%/dia rende como o lambda=0,5
   (US$ 159.722,92 contra US$ 163.022,54) e -10%/dia por
   30 dias rende US$ 1.074.988,28 contra US$ 1.570.446,20
   do lambda=1 -- a catraca vende a composicao do crash
   para comprar as duas sobrevivencias. Lateral fica no
   meio: US$ 77.758,34 (-13,60%), entre 68.345,29 e
   81.807,09. Beta apos +10% volta a 1,0000; apos -10%
   segue 0,9091 (defasado so do lado da queda).
2. INVERSA (lambda=1 apos queda, 0,5 apos alta): o pior
   dos dois mundos -- crash+recuperacao zera como o
   lambda=1, alta suave rende como o lambda=0,5
   (US$ 1.216,11). Assimetria tem lado certo.
3. GATILHO DE BETA: lambda=1 se o beta pre-reset
   (1+r)/(1-r) >= 1,25, senao 0,5. Como o beta pre-reset
   e funcao so do retorno do dia, o gatilho e um gatilho
   de retorno disfarcado: 1,25 equivale a r >= +11,11%.
   No lateral +-10% ele nunca dispara (beta pre 1,2222) e
   o resultado e o lambda=0,5 puro (US$ 81.807,09); na
   alta suave de +10%/dia tambem nao dispara no dia 1,
   mas o gap acumulado empurra o beta pre acima de 1,25
   nos dias seguintes e o NAV fecha em US$ 3.166,59,
   perto dos US$ 3.815,20 do lambda=1. Ou seja: gatilho
   de estado compra quase toda a protecao da catraca sem
   pagar o decay extra do lateral -- mas so porque os
   caminhos a mao tem retornos limpos; com retornos
   mistos o gatilho vira parametro a calibrar (M9).

Giro da catraca no lateral: US$ 238.353 (55,03% do
lambda=1), entre os 36,79% do lambda=0,5 e o cheio.

Caminhos a mao, sem serie real (M9); NAV bruto de
funding/custos salvo giro; piso zero; liquidação C1 nao
modelada alem do zero do NAV bruto. Sem deploy, sem
dinheiro real.
"""
import csv
import os

S = 90_000.0
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def run(returns, lam_fn, start=S):
    """(NAV final, giro total, beta apos o ultimo reset, dia da morte)."""
    nav, delta, turnover = start, -start, 0.0
    for day, r in enumerate(returns, 1):
        nav_new = nav + delta * r
        if nav_new <= 0:
            return 0.0, turnover, None, day
        delta_pre = delta * (1.0 + r)
        beta_pre = -delta_pre / nav_new
        trade = lam_fn(r, beta_pre) * (-nav_new - delta_pre)
        turnover += abs(trade)
        delta = delta_pre + trade
        nav = nav_new
    return nav, turnover, -delta / nav, None


CATRACA = lambda r, b: 1.0 if r > 0 else 0.5       # noqa: E731
INVERSA = lambda r, b: 1.0 if r < 0 else 0.5       # noqa: E731
BETA125 = lambda r, b: 1.0 if b >= 1.25 else 0.5   # noqa: E731
FULL = lambda r, b: 1.0                            # noqa: E731
HALF = lambda r, b: 0.5                            # noqa: E731

ROUNDTRIP = [0.10, -1.0 / 11.0] * 15
DOWN2, UP2 = [-0.02] * 30, [0.02] * 30
DOWN10, UP10 = [-0.10] * 30, [0.10] * 30
CRASH_RECOVER = [-0.50, 1.00]

# A -- lateral: catraca no meio, gatilho = lambda 0,5 puro.
for tag, fn in (("A1", CATRACA), ("A2", BETA125), ("A3", INVERSA)):
    nav, turn, _, _ = run(ROUNDTRIP, fn)
    add(f"T92-{tag}", f"lateral 30d NAV ({tag})", nav, nav / S - 1.0)
    add(f"T92-{tag}T", f"lateral 30d giro ({tag})", turn,
        turn / run(ROUNDTRIP, FULL)[1])

# B -- fronteiras: catraca fica com as duas boas.
for tag, path in (("B1", UP10), ("B2", UP2), ("B3", CRASH_RECOVER)):
    nav, _, _, _ = run(path, CATRACA)
    add(f"T92-{tag}", f"catraca NAV ({tag}, extra=lambda=1)",
        nav, run(path, FULL)[0])
add("T92-B4", "inversa crash+recuperacao NAV (extra=catraca)",
    run(CRASH_RECOVER, INVERSA)[0], run(CRASH_RECOVER, CATRACA)[0])
add("T92-B5", "gatilho beta>=1,25 alta suave +10%/d NAV (extra=lambda=1)",
    run(UP10, BETA125)[0], run(UP10, FULL)[0])

# C -- o preco: composicao da queda vendida.
for tag, path in (("C1", DOWN2), ("C2", DOWN10)):
    nav, _, _, _ = run(path, CATRACA)
    add(f"T92-{tag}", f"catraca NAV queda ({tag}, extra=lambda=1)",
        nav, run(path, FULL)[0])

# D -- beta: defasado so do lado da queda.
add("T92-D1", "catraca beta apos +10%", run([0.10], CATRACA)[2], 0.10)
add("T92-D2", "catraca beta apos -10%", run([-0.10], CATRACA)[2], -0.10)
# beta pre-reset de um dia +10% partindo do -1x: (1+r)/(1-r).
add("T92-D3", "beta pre-reset dia +10% (extra=limiar r p/ 1,25)",
    1.10 / 0.90, 0.25 / 2.25)


def close(a, b, tol=0.01):
    assert abs(a - b) < tol, (a, b)


close(run(ROUNDTRIP, CATRACA)[0], 77_758.34)
close(run(ROUNDTRIP, BETA125)[0], 81_807.09)   # gatilho nao dispara
close(run(ROUNDTRIP, BETA125)[0], run(ROUNDTRIP, HALF)[0], 1e-9)
close(run(ROUNDTRIP, INVERSA)[0], 78_478.32)
close(run(UP10, CATRACA)[0], run(UP10, FULL)[0], 1e-9)
close(run(UP10, CATRACA)[0], 3_815.20)
close(run(UP2, CATRACA)[0], run(UP2, FULL)[0], 1e-9)
close(run(CRASH_RECOVER, CATRACA)[0], 45_000.00)
close(run(CRASH_RECOVER, INVERSA)[0], 0.00)
close(run(UP10, INVERSA)[0], run(UP10, HALF)[0], 1e-9)
close(run(UP10, BETA125)[0], 3_166.59)
close(run(DOWN2, CATRACA)[0], run(DOWN2, HALF)[0], 1e-9)
close(run(DOWN10, CATRACA)[0], 1_074_988.28)
close(run(DOWN10, FULL)[0], 1_570_446.20)
close(run([0.10], CATRACA)[2], 1.0000, 1e-9)
close(run([-0.10], CATRACA)[2], 0.9091, 1e-4)
close(run(ROUNDTRIP, CATRACA)[1] / run(ROUNDTRIP, FULL)[1],
      0.5504, 1e-4)
close(1.10 / 0.90, 1.2222, 1e-4)               # < 1,25: nao dispara
close(0.25 / 2.25, 0.1111, 1e-4)               # r limiar do gatilho

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t92_lambda_assimetrico.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["key", "descricao",
                                      "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print(f"OK: {len(rows)} linhas, self-checks passaram -> {out}")
