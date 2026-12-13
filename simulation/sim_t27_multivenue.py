#!/usr/bin/env python3
"""
T27 — short dividido entre venues: a premissa da venue unica.

Premissa questionada: o pacote secao 10 executa o short inteiro numa
venue so (GMX ou Hyperliquid, a decidir na Tese 4). Se essa venue
falhar, congelar ou socializar perdas, o NAV inteiro esta exposto.
A T27 divide o short em fatias iguais entre 2 ou 4 venues
independentes, cada uma com sua margem segregada (sem cross-margin
entre venues — nao existe).

Mecanica modelada (pacote secao 10, USDC, short 1x, NAV0 =
US$ 90.000, 52 semanas): cada fatia liquida semanal com maker
0,03% e funding 5,6%/ano pro-rata sobre o NAV da ancora — a mesma
convencao das T20-T26 (plano sem custo fixo = US$ 93.708,98).
Variantes: UNICA (1 venue), DIV-50 (2x50%), DIV-4 (4x25%), mais
DIV-50-C e DIV-4-C com custo fixo ilustrativo de US$ 5/venue/semana
(keeper/gas/reconciliacao por venue; grade ilustrativa, nao
cotacao — o custo fixo real nao esta medido, M4).

Eventos de venue modelados: (a) falha total de UMA venue no inicio
da semana indicada (a fatia some; as outras seguem); (b) falha com
recuperacao de 50% da fatia; (c) falha sistemica (todas as venues,
correlacao 1 — dividir nao ajuda); (d) halt de 4 semanas de uma
venue (nao liquida nem reancora; funding segue acumulando e e
liquidado na retomada; se o acumulado da epoca cruzar +100% a fatia
morre, fronteira otimista do pacote 1x).

A aritmetica que decide: com probabilidade anual p de falha total
por venue (independente), a perda ESPERADA e p do NAV para qualquer
divisao (linearidade) — dividir nao compra retorno medio, compra
severidade menor: P(perda total) cai de p para p^2 (DIV-50) ou p^4
(DIV-4), mas P(alguma perda) SOBE de p para 1-(1-p)^2 ou 1-(1-p)^4.
Com custo fixo por venue, a media fica estritamente pior; o que se
compra e nao morrer num evento so. p nao e estimado aqui — grade
ilustrativa 0,5%/1%/2% so para a aritmetica.

Ressalvas: caminhos a mao, sem historia real (M9); funding
constante e igual nas venues (M8 — na pratica funding difere por
venue e a fatia barata/cara deriva); fronteira otimista; falha =
perda instantanea da fatia, sem processo de recuperacao/fila (o
caso 50% e so um ponto da grade); halt sem custo de oportunidade
alem do nao-reancorar; custo fixo ilustrativo; 2-4 adapters e
reconciliacoes (Tese 4 multiplicada) nao desenhados; mint/resgate
com fatia morta/congelada nao desenhado.
"""

import csv
import os

NAV0 = 90_000.0
SETTLE = 0.0003
FUNDING_ANNUAL = 0.056
FIXED_PER_VENUE_WEEK = 5.0  # ilustrativo, nao cotacao
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t27_multivenue.csv")


def run(weekly, n_venues=1, fixed=False, fail_week=None, fail_loss=1.0,
        systemic=False, halt_weeks=None):
    """Retorna o NAV final somando as fatias.

    fail_week: semana (1-based) em cujo inicio UMA venue (ou todas,
    se systemic) perde fail_loss da fatia. halt_weeks: conjunto de
    semanas (1-based) em que UMA venue nao liquida (epoca estica).
    """
    halt_weeks = halt_weeks or set()
    slices = [{"nav": NAV0 / n_venues, "ratio": 1.0, "age": 0,
               "alive": True} for _ in range(n_venues)]
    for wk, r in enumerate(weekly, start=1):
        for i, s in enumerate(slices):
            if not s["alive"]:
                continue
            if fail_week == wk and (systemic or i == 0):
                s["nav"] *= (1.0 - fail_loss)
                if s["nav"] <= 0.0:
                    s["alive"] = False
                    continue
            s["ratio"] *= (1.0 + r)
            s["age"] += 1
            if s["ratio"] >= 2.0:  # +100% na epoca: fronteira otimista
                s["nav"], s["alive"] = 0.0, False
                continue
            halted = i == 0 and wk in halt_weeks
            if not halted:
                s["nav"] = s["nav"] * (2.0 - s["ratio"]) * (1.0 - SETTLE) \
                    + s["nav"] * FUNDING_ANNUAL * s["age"] / 52.0
                if fixed:
                    s["nav"] -= FIXED_PER_VENUE_WEEK
                s["ratio"], s["age"] = 1.0, 0
    # Fecha epoca aberta (halt ate o fim) na mesma convencao.
    total = 0.0
    for s in slices:
        if not s["alive"]:
            continue
        if s["age"] > 0:
            s["nav"] = s["nav"] * (2.0 - s["ratio"]) * (1.0 - SETTLE) \
                + s["nav"] * FUNDING_ANNUAL * s["age"] / 52.0
        total += max(s["nav"], 0.0)
    return total


def paths():
    flat = [0.0] * 52
    crash = [-0.10] * 13 + [0.0] * 39
    rally = [0.05] * 13 + [0.0] * 39
    volatile = [0.10, -0.10 / 1.10] * 26
    return [
        ("T27-A", "Flat 52w", flat, {}),
        ("T27-B", "Volatile +10%/-9.09% 52w", volatile, {}),
        ("T27-C", "Crash -10%/wk x13, flat", crash, {}),
        ("T27-D", "Rally +5%/wk x13, flat", rally, {}),
        ("T27-E", "Flat, 1 venue fails wk27", flat,
         {"fail_week": 27}),
        ("T27-F", "Flat, 1 venue fails wk1", flat,
         {"fail_week": 1}),
        ("T27-G", "Flat, 1 venue 50% recovery wk27", flat,
         {"fail_week": 27, "fail_loss": 0.5}),
        ("T27-H", "Crash, 1 venue fails wk14", crash,
         {"fail_week": 14}),
        ("T27-I", "Rally, 1 venue fails wk14", rally,
         {"fail_week": 14}),
        ("T27-J", "Flat, systemic failure wk27", flat,
         {"fail_week": 27, "systemic": True}),
        ("T27-K", "Halt 4w in rally +10%/wk", [0.10] * 4 + [0.0] * 48,
         {"halt_weeks": {1, 2, 3, 4}}),
        ("T27-L", "Halt 4w in crash -10%/wk", [-0.10] * 4 + [0.0] * 48,
         {"halt_weeks": {1, 2, 3, 4}}),
        ("T27-M", "Halt, ambush +60%+60%", [0.60, 0.60] + [0.0] * 50,
         {"halt_weeks": {1, 2, 3, 4}}),
        ("T27-N", "Volatile, 1 venue fails wk27", volatile,
         {"fail_week": 27}),
    ]


VARIANTS = [
    ("unica", 1, False),
    ("div50", 2, False),
    ("div4", 4, False),
    ("div50_c", 2, True),
    ("div4_c", 4, True),
]


def prob_table(p):
    """(perda esperada, P(perda total), P(alguma perda)) por divisao."""
    out = {}
    for n in (1, 2, 4):
        out[n] = (p, p ** n, 1.0 - (1.0 - p) ** n)
    return out


def self_checks():
    flat = [0.0] * 52
    # Plano sem custo fixo = pacote conhecido das T20-T26, qualquer
    # divisao (fatia nao muda a aritmetica proporcional).
    for n in (1, 2, 4):
        assert abs(run(flat, n) - 93_708.98) < 0.01, n
    # Custo fixo: mais venues, menos NAV no plano.
    assert run(flat, 4, fixed=True) < run(flat, 2, fixed=True) \
        < run(flat, 1, fixed=True) < run(flat, 1)
    # Falha total de uma venue: UNICA zera, DIV-50 guarda metade do
    # caminho sem falha (ao centavo, sem custo fixo), DIV-4 3/4.
    base = run(flat, 1)
    assert run(flat, 1, fail_week=27) == 0.0
    # Aritmetica proporcional e invariante de escala: a fatia
    # sobrevivente rende o ano todo sobre a sua fracao, entao o
    # resultado e exatamente a fracao sobrevivente do caminho sem
    # falha (o rendimento da fatia morta ate a falha some com ela).
    assert abs(run(flat, 2, fail_week=27) - base / 2) < 0.01
    assert abs(run(flat, 4, fail_week=27) - 3 * base / 4) < 0.01
    # Sistemica: dividir nao ajuda, tudo zero.
    for n in (1, 2, 4):
        assert run(flat, n, fail_week=27, systemic=True) == 0.0
    # Halt na emboscada dupla: a fatia congelada cruza +100% e morre;
    # a UNICA (congelada) zera, DIV-50/DIV-4 sobrevivem com o resto.
    ambush = [0.60, 0.60] + [0.0] * 50
    assert run(ambush, 1, halt_weeks={1, 2, 3, 4}) == 0.0
    assert run(ambush, 4, halt_weeks={1, 2, 3, 4}) \
        > run(ambush, 2, halt_weeks={1, 2, 3, 4}) > 0
    # Probabilidade: perda esperada igual, severidade cai, frequencia
    # de alguma perda sobe.
    for p in (0.005, 0.01, 0.02):
        t = prob_table(p)
        assert t[1][0] == t[2][0] == t[4][0] == p
        assert t[1][1] > t[2][1] > t[4][1]
        assert t[1][2] < t[2][2] < t[4][2]


def main():
    self_checks()
    rows = []
    print(f"{'path':<38} | {'unica':>11} | {'div50':>11} | {'div4':>11} | "
          f"{'div50_c':>11} | {'div4_c':>11}")
    print("-" * 104)
    for key, label, weekly, kw in paths():
        out = {name: run(weekly, n, fixed=fixed, **kw)
               for name, n, fixed in VARIANTS}
        rows.append({"key": key, "path": label,
                     **{f"{name}_usd": f"{out[name]:.2f}"
                        for name, _, _ in VARIANTS}})
        print(f"{label:<38} | {out['unica']:>11,.2f} | "
              f"{out['div50']:>11,.2f} | {out['div4']:>11,.2f} | "
              f"{out['div50_c']:>11,.2f} | {out['div4_c']:>11,.2f}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved to {RESULTS_PATH}")
    print("\nProbabilidade (p ilustrativo, nao estimativa):")
    print(f"{'p/venue/ano':>12} | {'perda esperada':>14} | "
          f"{'P(total) unica/div50/div4':>28} | "
          f"{'P(alguma) unica/div50/div4':>28}")
    for p in (0.005, 0.01, 0.02):
        t = prob_table(p)
        print(f"{p:>11.1%} | {p:>13.2%} | "
              f"{t[1][1]:.4%} / {t[2][1]:.4%} / {t[4][1]:.6%} | "
              f"{t[1][2]:.2%} / {t[2][2]:.2%} / {t[4][2]:.2%}")
    print("\nSelf-checks: OK (flat package US$ 93,708.98 any split; "
          "fixed cost drags; one-venue failure zeroes UNICA only; "
          "systemic zeroes all; halted ambush kills frozen slice; "
          "expected loss invariant, severity down, frequency up)")


if __name__ == "__main__":
    main()
