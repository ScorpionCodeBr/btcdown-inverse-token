#!/usr/bin/env python3
"""
T29 — exposicao condicionada ao funding (funding gate): o -1x
precisa estar sempre ligado?

A Tese 5 ja pedia monitorar o funding e, se ele virar
persistentemente negativo, reduzir exposicao ou trocar de venue
(RELATORIO_VIABILIDADE.md, nota M2: funding 2026 +5,6%/ano sobre o
nocional, 20,1% das horas negativas). Mas nenhum cenario mediu o
gatilho. A premissa questionada e a do -1x sempre ligado: quando o
short PAGA para existir (funding negativo sustentado), desligar a
exposicao (ficar em USDC) ou reduzi-la a metade parece carry gratis.

O problema e a correlacao do M8: funding negativo aparece tipicamente
no crash (premium perp-spot negativo), exatamente quando o hedge
paga. Um gatilho de funding e, portanto, pro-ciclico contra o
proposito do produto: ele desliga o seguro depois que o incendio
comecou. Esta simulacao mede os dois lados com os mesmos caminhos.

Mecanica modelada (semanal, NAV0 = US$ 90.000, 52 semanas, mesma
convencao das T20-T28): cada caminho e uma lista de pares
(retorno semanal do BTC, funding anualizado da semana). Pacote =
sempre exposto (L=1), maker 0,03%/semana, funding da semana sobre o
NAV da ancora. Variantes decidem L no inicio da semana pela media
movel de 4 semanas do funding passado (historico inicial +5,6%/ano,
o baseline 2026): GATE-0 expoe so se media >= 0; GATE-10 tolera ate
-10%/ano; MEIA expoe 1x se media >= 0 e 0,5x se media < 0. Semana
exposta paga o maker de 0,03%; trocar de estado (ligar/desligar/
meia) custa 0,03% do NAV (grade ilustrativa, igual ao settle).
Funding da semana rende/paga L * f/52 sobre o NAV da ancora.
Fronteira: L * r >= 100% zera (so L=1 com gap +100%).

Grades de funding dos caminhos (-20%, +30%, etc.) sao ilustrativas,
NAO medicoes: servem para separar regimes, nao para afirmar que
esses regimes ocorreram ou vao ocorrer. O que e fato do repo: media
2026 +5,6%/ano e 20,1% das horas negativas (M2), e a direcao da
correlacao funding/preco (M8, inclinacao nao calibrada).

Ressalvas: caminhos a mao, sem historia real (M9 — a frequencia e a
duracao de regimes negativos e a correlacao realizada decidem, e nao
estao medidas); media de 4 semanas e limiares 0/-10% a priori, sem
busca em grade; desligar nao e instantaneo nem gratis fora do modelo
(slippage/fechar-abrir reais, M4); token desligado e outro produto
(0x ou -0,5x sem aviso previo ao holder — promessa, rotulo e
substancia juridica nao modelados); mint/resgate durante o desligado
nao desenhado; trocar de venue (a outra metade da Tese 5) nao
modelado — o gate compete com ela, nao a substitui.
"""

import csv
import os

NAV0 = 90_000.0
SETTLE = 0.0003
TOGGLE = 0.0003      # custo ilustrativo de trocar de estado
BASE_FUNDING = 0.056  # baseline 2026 (M2)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t29_funding_gate.csv")


def run_anchor(weeks, mode="pacote"):
    """NAV final, semanas expostas e trocas; funding sobre a ancora."""
    nav = NAV0
    history = [BASE_FUNDING] * 4
    prev_l = 1.0
    exposed_weeks = 0.0
    toggles = 0
    for r, f in weeks:
        anchor = nav
        avg = sum(history[-4:]) / 4.0
        if mode == "pacote":
            lev = 1.0
        elif mode == "gate0":
            lev = 1.0 if avg >= 0.0 else 0.0
        elif mode == "gate10":
            lev = 1.0 if avg >= -0.10 else 0.0
        elif mode == "meia":
            lev = 1.0 if avg >= 0.0 else 0.5
        else:
            raise ValueError(mode)
        if lev != prev_l:
            anchor *= (1.0 - TOGGLE)
            toggles += 1
            prev_l = lev
        exposed_weeks += lev
        if lev * r >= 1.0:
            return 0.0, exposed_weeks, toggles
        nav = anchor * (1.0 - lev * r)
        if lev > 0.0:
            nav = anchor * (1.0 - lev * r) * (1.0 - SETTLE) \
                + anchor * lev * f / 52.0
        history.append(f)
        if nav <= 0.0:
            return 0.0, exposed_weeks, toggles
    return max(nav, 0.0), exposed_weeks, toggles


def paths():
    flat_pos = [(0.0, BASE_FUNDING)] * 52
    flat_neg = [(0.0, -0.20)] * 52
    flat_neg_mild = [(0.0, -0.056)] * 52
    # Funding alternando em blocos de 4 semanas: o gate persegue.
    whipsaw = [(0.0, -0.20)] * 4 + [(0.0, 0.20)] * 4
    whipsaw = (whipsaw * 7)[:52]
    crash = [(-0.10, -0.20)] * 13 + [(0.0, BASE_FUNDING)] * 39
    rally_pos = [(0.05, 0.30)] * 13 + [(0.0, BASE_FUNDING)] * 39
    rally_neg = [(0.02, -0.10)] * 52
    slide_neg = [(-0.02, -0.10)] * 52
    volatile = [(0.10, 0.20), (-0.10 / 1.10, -0.20)] * 26
    ambush = [(0.70, BASE_FUNDING)] + [(0.0, BASE_FUNDING)] * 51
    return [
        ("T29-A", "Flat, funding +5.6% 52w", flat_pos),
        ("T29-B", "Flat, funding -20% 52w", flat_neg),
        ("T29-C", "Flat, funding -5.6% 52w", flat_neg_mild),
        ("T29-D", "Flat, funding -20/+20% 4w blocks", whipsaw),
        ("T29-E", "Crash -10%/wk x13, funding -20%", crash),
        ("T29-F", "Rally +5%/wk x13, funding +30%", rally_pos),
        ("T29-G", "Rally +2%/wk x52, funding -10%", rally_neg),
        ("T29-H", "Slide -2%/wk x52, funding -10%", slide_neg),
        ("T29-I", "Volatile, funding follows sign", volatile),
        ("T29-J", "Ambush +70% wk1, funding +5.6%", ambush),
    ]


VARIANTS = ["pacote", "gate0", "gate10", "meia"]


def self_checks():
    by_key = {k: w for k, _, w in paths()}
    # Baseline conhecido das T20-T28 no plano com funding +5,6%.
    assert abs(run_anchor(by_key["T29-A"], "pacote")[0]
               - 93_708.98) < 0.01
    # Sem regime negativo, gate nao dispara: igual ao pacote.
    for mode in ("gate0", "gate10", "meia"):
        nav, _, toggles = run_anchor(by_key["T29-A"], mode)
        assert abs(nav - 93_708.98) < 0.01 and toggles == 0
    # Plano com funding -20%: desligar ganha do pacote e da meia;
    # gate10 (tolerante) desliga mais tarde e fica no meio.
    b = {m: run_anchor(by_key["T29-B"], m)[0] for m in VARIANTS}
    assert b["pacote"] < b["meia"] < b["gate10"] < b["gate0"] < NAV0
    # O preco do gate: no crash com funding negativo (M8), ele
    # desliga o hedge e perde a maior parte do payoff.
    e = {m: run_anchor(by_key["T29-E"], m)[0] for m in VARIANTS}
    assert e["gate0"] < e["meia"] < e["pacote"]
    # Rally com funding negativo (regime perverso): gate ganha.
    g = {m: run_anchor(by_key["T29-G"], m)[0] for m in VARIANTS}
    assert g["gate0"] > g["pacote"]
    # Slide lento com funding negativo: gate perde o hedge de novo.
    h = {m: run_anchor(by_key["T29-H"], m)[0] for m in VARIANTS}
    assert h["gate0"] < h["pacote"]
    # Whipsaw: o gate troca de estado varias vezes (custo de perseguir).
    _, _, toggles = run_anchor(by_key["T29-D"], "gate0")
    assert toggles >= 4


def main():
    self_checks()
    rows = []
    print(f"{'path':<38} | {'pacote':>11} | {'gate0':>11} | "
          f"{'gate10':>11} | {'meia':>11}")
    print("-" * 104)
    for key, label, weeks in paths():
        out = {m: run_anchor(weeks, m) for m in VARIANTS}
        rows.append({"key": key, "path": label,
                     **{f"{m}_usd": f"{out[m][0]:.2f}" for m in VARIANTS},
                     **{f"{m}_exposed_wk": f"{out[m][1]:.1f}"
                        for m in VARIANTS},
                     **{f"{m}_toggles": str(out[m][2]) for m in VARIANTS}})
        print(f"{label:<38} | {out['pacote'][0]:>11,.2f} | "
              f"{out['gate0'][0]:>11,.2f} | {out['gate10'][0]:>11,.2f} | "
              f"{out['meia'][0]:>11,.2f}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved to {RESULTS_PATH}")
    print("\nSemanas expostas (gate0) e trocas de estado:")
    for key, label, weeks in paths():
        _, exp, tog = run_anchor(weeks, "gate0")
        print(f"  {label:<38} exposto {exp:>5.1f}/52 sem, "
              f"{tog} troca(s)")
    print("\nSensibilidade do plano ao funding constante (52 sem):")
    for f in (-0.30, -0.20, -0.10, -0.056, 0.0, BASE_FUNDING):
        weeks = [(0.0, f)] * 52
        print(f"  funding {f:+.1%}/ano: pacote "
              f"US$ {run_anchor(weeks, 'pacote')[0]:,.2f}, gate0 "
              f"US$ {run_anchor(weeks, 'gate0')[0]:,.2f}, meia "
              f"US$ {run_anchor(weeks, 'meia')[0]:,.2f}")
    print("\nSelf-checks: OK (package flat +5.6% US$ 93,708.98; gate "
          "idle without negative regime; flat -20% gate0 > gate10 > "
          "meia > pacote; crash/slide with negative funding gate0 "
          "misses the hedge; rally with negative funding gate0 wins; "
          "whipsaw toggles >= 4)")


if __name__ == "__main__":
    main()
