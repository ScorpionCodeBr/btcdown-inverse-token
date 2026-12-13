#!/usr/bin/env python3
"""
T48 — Prova do hedge: o NAV publicado pressupoe um short que
ninguem conferiu?

Premissa questionada: o short existe porque o desenho diz que
existe. No pacote (USDC + short 1x em perp), o colateral e
visivel, mas a posicao na venue pode nao ser: se a venue e fora
da cadeia (ou a leitura dela depende da API do operador), o NAV
publicado e uma afirmacao, nao um fato verificavel. As teses
anteriores precificam o short existindo e falhando de varias
formas (liquidacao, ADL, basis, keeper parado); nenhuma
precifica o short simplesmente nao estar la — nao montado,
montado pela metade, fechado e nao reaberto, ou desviado — e
ninguem perceber por N semanas.

Mecanica: NAV publicado P evolui como o pacote (short 1x
integro). Equity real R evolui com fracao h do short-alvo
(nocional-alvo = P no inicio da semana): PnL real = -h*r*P,
funding e settle proporcionais a h. Gap = P - R: positivo e
impairment escondido (resgatar pelo publicado extrai dos que
ficam, T42); negativo e excedente escondido (resgatar pelo
publicado vende barato, cunhar dilui quem ja estava). Variantes
de deteccao: apos L semanas, uma prova/atestacao revela o gap,
o publicado e reancorado no real (P := R) e o hedge volta a
ser integro — e o prazo de deteccao, nao a intencao, que limita
o estrago. Venue com posicao legivel na cadeia = L ~ 0;
atestacao semanal = L = 1; mensal = L = 4; sem prova = nunca.

Variantes (52 semanas, funding +5,6%/ano, settle 0,03% —
convencao T20-T47; h=1 reproduz o pacote):
- integro: h = 1 sempre (regua).
- sem_hedge_nunca: h = 0, nunca detectado.
- meio_hedge_nunca: h = 0,5, nunca detectado.
- sem_hedge_detecta_1sem: h = 0 na semana 1, prova semanal.
- sem_hedge_detecta_4sem: h = 0 por 4 semanas, prova mensal.
- meio_hedge_detecta_4sem: h = 0,5 por 4 semanas, prova mensal.

O CSV traz a equity REAL terminal de cada variante (o que os
detentores de fato tem se o gap for reconhecido no fim) e, para
sem_hedge_nunca, o gap maximo/minimo publicado-menos-real no
caminho. Nao modelado: custo da atestacao/prova, probabilidade
do hedge faltar (grade de estresse, nao previsao — M4), fluxo
intra-janela extraindo o gap (a extracao de 50% do supply no
gap maximo e 0,5*gap, aritmetica no texto), margem/liquidacao
do hedge parcial (fronteiras otimistas do repo), caminhos a mao
sem historia real (M9).
"""

import csv
import os

S0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t48_prova_hedge.csv")
# variante -> (fracao do hedge presente h, semanas ate detectar ou None)
VARIANTS = {
    "integro": (1.0, None),
    "sem_hedge_nunca": (0.0, None),
    "meio_hedge_nunca": (0.5, None),
    "sem_hedge_detecta_1sem": (0.0, 1),
    "sem_hedge_detecta_4sem": (0.0, 4),
    "meio_hedge_detecta_4sem": (0.5, 4),
}


def run(returns, variant):
    """Retorna (equity_real_final, gap_max, gap_min, publicado_final)."""
    h_missing, detect = VARIANTS[variant]
    p = S0  # NAV publicado (pressupoe hedge integro)
    r_real = S0  # equity real na venue + colateral
    gap_max = 0.0
    gap_min = 0.0
    for week, r in enumerate(returns):
        if detect is not None and week == detect:
            p = r_real  # prova revela: publicado reancora no real
        if p <= 0.0 and r_real <= 0.0:
            break
        h = h_missing if (detect is None or week < detect) else 1.0
        if variant == "integro":
            h = 1.0
        p_start = p
        # Publicado: pacote integro.
        if p > 0.0:
            p_raw = p * (1.0 - r)
            p = 0.0 if p_raw <= 0.0 else (
                p_raw * (1.0 - SETTLE) + p_start * FUNDING / 52.0)
        # Real: so a fracao h do short-alvo existe. Apos a
        # deteccao p_start = r_real, entao real e publicado
        # voltam a andar juntos (identidade do self-check).
        if r_real > 0.0:
            pnl = -h * r * p_start
            r_raw = r_real + pnl
            r_real = 0.0 if r_raw <= 0.0 else (
                r_raw * (1.0 - SETTLE * h)
                + h * p_start * FUNDING / 52.0)
        gap = p - r_real
        gap_max = max(gap_max, gap)
        gap_min = min(gap_min, gap)
    return r_real, gap_max, gap_min, p


def path(returns):
    return (returns + [0.0] * 52)[:52]


SCENARIOS = [
    ("T48-A", "Plano 52 sem", path([0.0] * 52)),
    ("T48-B", "Volatil +10%/-9,09% x26",
     path([0.10, -1.0 / 11.0] * 26)),
    ("T48-C", "Crash -10% x13", path([-0.10] * 13)),
    ("T48-D", "Alta lenta +2% x52", path([0.02] * 52)),
    ("T48-E", "Alta +50% x2", path([0.50, 0.50])),
    ("T48-F", "Emboscada +10%/+90%", path([0.10, 0.90])),
    ("T48-G", "Salto +100% sem 1", path([1.00])),
    ("T48-H", "Salto +85% sem 1", path([0.85])),
    ("T48-I", "Rebote -50%/+90%", path([-0.50, 0.90])),
    ("T48-J", "Reversao +50%/-33,3%", path([0.50, -1.0 / 3.0])),
]


def main():
    rows = []
    for key, label, returns in SCENARIOS:
        row = {"key": key, "cenario": label}
        for v in VARIANTS:
            real, gap_max, gap_min, _pub = run(returns, v)
            row[v + "_usd"] = f"{real:.2f}"
            if v == "sem_hedge_nunca":
                row["sem_hedge_gap_max_usd"] = f"{gap_max:.2f}"
                row["sem_hedge_gap_min_usd"] = f"{gap_min:.2f}"
        rows.append(row)

    by_key = {r["key"]: r for r in rows}

    def val(key, col):
        return float(by_key[key][col])

    # Self-checks: identidades e fronteiras.
    # Integro = pacote conhecido (convencao T20-T47).
    assert abs(val("T48-A", "integro_usd") - 93_708.98) < 0.01
    assert abs(val("T48-B", "integro_usd") - 58_200.46) < 0.01
    assert abs(val("T48-C", "integro_usd") - 323_097.62) < 0.01
    assert abs(val("T48-D", "integro_usd") - 32_812.03) < 0.01
    # Sem hedge, a equity real e caixa parado: 90.000 em todo
    # caminho — o publicado e que viaja sozinho.
    for key, _, _ in SCENARIOS:
        assert abs(val(key, "sem_hedge_nunca_usd") - 90_000.00) < 0.01
    # Plano: gap fantasma = funding creditado e nunca recebido
    # (menos settle): 3.708,98 em 52 semanas com BTC parado.
    assert abs(val("T48-A", "sem_hedge_gap_max_usd") - 3_708.98) < 0.01
    # Crash: gap maximo 233.097,62 — lastro real de 27,86% do
    # publicado; os primeiros 27,86% do supply resgatando pelo
    # publicado drenam tudo (corrida da T42 com numero).
    assert abs(val("T48-C", "sem_hedge_gap_max_usd") - 233_097.62) < 0.01
    assert abs(90_000.0 / val("T48-C", "integro_usd") - 0.2786) < 0.001
    # Prazo de deteccao e o parametro de risco no crash: prova
    # semanal perde 29.571,82 vs integro; mensal, 103.015,96.
    assert abs(val("T48-C", "sem_hedge_detecta_1sem_usd")
               - 293_525.80) < 0.01
    assert abs(val("T48-C", "sem_hedge_detecta_4sem_usd")
               - 220_081.66) < 0.01
    assert (val("T48-C", "sem_hedge_detecta_4sem_usd")
            < val("T48-C", "sem_hedge_detecta_1sem_usd")
            < val("T48-C", "integro_usd"))
    # Meio hedge no crash: gap de 115.788,79 (35,8% do publicado)
    # — metade do hedge faltando nao e metade do problema percebido,
    # e impairment de um terco do NAV publicado.
    meio_gap = (val("T48-C", "integro_usd")
                - val("T48-C", "meio_hedge_nunca_usd"))
    assert abs(meio_gap - 115_788.79) < 0.01
    # Salto +100%: morte publicada, caixa vivo — publicado 0,
    # real 90.000 (gap minimo -90.000). A prova ressuscita o
    # vault (93.636,23 com funding pos-deteccao); sem prova, o
    # residuo nao tem dono definido no desenho.
    assert val("T48-G", "integro_usd") == 0.0
    assert abs(val("T48-G", "sem_hedge_gap_min_usd") + 90_000.00) < 0.01
    assert abs(val("T48-G", "sem_hedge_detecta_1sem_usd")
               - 93_636.23) < 0.01
    # Volatil: faltar hedge AJUDA a equity real (evita o decay):
    # 90.000 reais contra 58.200,46 publicados. O incentivo de
    # pular o hedge e assimetrico — ganha no lateral/alta, o
    # detentor paga a cauda do crash.
    assert val("T48-B", "sem_hedge_nunca_usd") > val("T48-B", "integro_usd")
    assert val("T48-B", "sem_hedge_gap_min_usd") < -36_000.0
    # Deteccao reancora: apos a prova, publicado = real (o
    # terminal das variantes detecta e os dois ao mesmo tempo).
    for key, label, returns in SCENARIOS:
        for v in ("sem_hedge_detecta_1sem", "sem_hedge_detecta_4sem",
                  "meio_hedge_detecta_4sem"):
            real, _, _, pub = run(returns, v)
            assert abs(real - pub) < 0.01, (key, v)

    fieldnames = ["key", "cenario"] \
        + [v + "_usd" for v in VARIANTS] \
        + ["sem_hedge_gap_max_usd", "sem_hedge_gap_min_usd"]
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    print(f"{'cenario':<28} | "
          + " | ".join(f"{v:>24}" for v in VARIANTS)
          + f" | {'gap_max':>12} | {'gap_min':>12}")
    for row in rows:
        print(f"{row['cenario']:<28} | "
              + " | ".join(f"{float(row[v + '_usd']):>24,.2f}"
                           for v in VARIANTS)
              + f" | {float(row['sem_hedge_gap_max_usd']):>12,.2f}"
              + f" | {float(row['sem_hedge_gap_min_usd']):>12,.2f}")
    print(f"\nResultados salvos em {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
