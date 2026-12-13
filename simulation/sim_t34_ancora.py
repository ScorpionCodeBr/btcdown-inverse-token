#!/usr/bin/env python3
"""
T34 — preco de referencia da ancora (spot instantaneo vs TWAP/mediana/clamp):
a ancora semanal precisa ser o preco de um instante?

Premissa questionada: no pacote section-10 (colateral USDC, short 1x,
lote semanal) o nocional do short e fixado pelo preco de referencia
no instante do lote: q = E/A. Se A desvia do preco verdadeiro P0
(wick de oraculo/venue na hora do lote, hora iliquida, manipulacao),
a alavancagem efetiva da semana inteira vira L = P0/A = 1/(1+e),
e = A/P0 - 1 — sub-hedge se e > 0, sobre-hedge (e fronteira menor:
+100%*(1+e) em vez de +100%) se e < 0. O erro nao custa nada na hora;
custa na semana seguinte, multiplicado pelo retorno.

Variantes de referencia (janela de 24h terminando no lote):
- SPOT: A = preco do instante (e = wick w, se houver).
- TWAP24: media das 24h anteriores. Wick de 1h entra diluido (w/24),
  mas em tendencia a media atrasa: apos uma semana de retorno R
  (log-linear), A/P0 = (1-exp(-g))/g, g = ln(1+R)/7 por dia.
- MEDIANA24: mediana das 24h (wick de 1h eliminado; atraso de ~12h:
  A/P0 = exp(-g/2)).
- CLAMP2: spot limitado a +-2% em torno do TWAP24 — segue o spot em
  condicao normal, corta o wick grande.

Mecanica (semanal, NAV0 = US$ 90.000, 52 semanas, funding +5,6%/ano
sobre o nocional efetivo L*E, settle maker 0,03%/semana sobre a
equity de fechamento — convencao das T20-T33; com L=1 reproduz o
pacote, plano US$ 93.708,98). Equity da semana: E*(1 - L*r), morte
terminal se <= 0 no fechamento (pico intra-semana fora do modelo:
fronteiras otimistas, C1). Execucao do short ao preco verdadeiro P0
com quantidade errada q = E/A; se a venue tambem wickar e a execucao
for ao preco do wick, o sinal muda (windfall/perda de execucao, nao
erro de delta) — basis oraculo/venue fora do modelo.

Ressalvas: wicks de +-10%/+-30% em BTC sao grades de estresse, nao
medicoes (mercado profundo; oraculo Chainlink/Pyth ja e mediana de
venues — o wick teria de ser do proprio feed ou da hora do lote);
janela de 24h, clamp de 2% e wick de 1h sao a priori sem busca em
grade; caminhos a mao sem historia real (M9 — a distribuicao real
do erro de ancora na hora do lote e o que decide); mint/resgate
precificado durante o wick nao modelado; funding constante (M8).
"""

import csv
import math
import os

NAV0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
CLAMP = 0.02
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t34_ancora.csv")
VARIANTS = ["spot", "twap24", "mediana24", "clamp2"]


def anchor_error(variant, r_prev, wick):
    """e = A/P0 - 1 da variante, dado retorno da semana anterior e wick."""
    g = math.log1p(r_prev) / 7.0 if r_prev > -1.0 else 0.0
    twap = ((1.0 - math.exp(-g)) / g if abs(g) > 1e-12 else 1.0)
    twap *= (1.0 + wick / 24.0)          # wick de 1h diluido na media
    if variant == "spot":
        return wick
    if variant == "twap24":
        return twap - 1.0
    if variant == "mediana24":
        return math.exp(-g / 2.0) - 1.0  # wick de 1h fora da mediana
    if variant == "clamp2":
        a = min(max(1.0 + wick, twap * (1.0 - CLAMP)), twap * (1.0 + CLAMP))
        return a - 1.0
    raise ValueError(variant)


def run(weeks, variant):
    """weeks: lista de (retorno_semana, wick_na_ancora). Valor final."""
    equity = NAV0
    r_prev = 0.0
    for r, wick in weeks:
        lev = 1.0 / (1.0 + anchor_error(variant, r_prev, wick))
        gross = equity * (1.0 - lev * r)
        if gross <= 0.0:
            return 0.0
        equity = gross * (1.0 - SETTLE) + equity * lev * FUNDING / 52.0
        r_prev = r
    return equity


def path(returns, wicks=None):
    wicks = wicks or {}
    weeks = [(r, wicks.get(i, 0.0)) for i, r in enumerate(returns)]
    weeks += [(0.0, wicks.get(i, 0.0)) for i in range(len(returns), 52)]
    return weeks[:52]


FLAT = [0.0] * 52
VOL = [0.10, -1.0 / 11.0] * 26
CRASH = [-0.10] * 13
RALLY = [0.10] * 7

SCENARIOS = [
    ("T34-A", "Plano 52 sem", path(FLAT)),
    ("T34-B", "Volatil +10%/-9,09% sem", path(VOL)),
    ("T34-C", "Crash -10%/sem x13", path(CRASH)),
    ("T34-D", "Rally +10%/sem x7", path(RALLY)),
    ("T34-E", "Wick +10% sem1, crash -10% x13", path(CRASH, {0: 0.10})),
    ("T34-F", "Wick -10% sem1, rally +10% x7", path(RALLY, {0: -0.10})),
    ("T34-G", "Wick +30% sem1, emboscada +90%", path([0.90], {0: 0.30})),
    ("T34-H", "Wick -30% sem1, emboscada +80%", path([0.80], {0: -0.30})),
    ("T34-I", "Wick +10% toda sem, volatil",
     [(r, 0.10) for r in VOL]),
    ("T34-J", "Wick -10% toda sem, volatil",
     [(r, -0.10) for r in VOL]),
    ("T34-K", "Wick +10% sem1, plano", path(FLAT, {0: 0.10})),
    ("T34-L", "Rally lento +2%/sem x52", path([0.02] * 52)),
]


def main():
    # Self-checks: L=1 reproduz o pacote; fronteira = 1+e; clamp limita.
    flat = run(path(FLAT), "spot")
    assert abs(flat - 93_708.98) < 0.01, flat
    for v in VARIANTS:
        assert abs(run(path(FLAT), v) - flat) < 0.01, v
    # Wick -30% no spot: L = 1/0,7, fronteira +70% -> +80% mata.
    assert run(path([0.80], {0: -0.30}), "spot") == 0.0
    assert run(path([0.80], {0: -0.30}), "twap24") > 0.0
    # Wick +30% no spot: L = 1/1,3, fronteira +130% -> +90% sobrevive.
    assert run(path([0.90], {0: 0.30}), "spot") > 0.0
    assert abs(anchor_error("clamp2", 0.0, 0.30) - 0.03275) < 0.001
    assert abs(anchor_error("mediana24", 0.0, 0.30)) < 1e-12
    # Atraso do TWAP apos semana de +10%: e negativo pequeno.
    e_twap = anchor_error("twap24", 0.10, 0.0)
    assert -0.01 < e_twap < 0.0, e_twap

    rows = []
    print(f"{'cenario':<38} | " + " | ".join(f"{v:>12}" for v in VARIANTS))
    print("-" * 96)
    for key, label, weeks in SCENARIOS:
        vals = {v: run(weeks, v) for v in VARIANTS}
        rows.append({"key": key, "cenario": label,
                     **{f"{v}_usd": f"{vals[v]:.2f}" for v in VARIANTS}})
        print(f"{label:<38} | " +
              " | ".join(f"{vals[v]:>12,.2f}" for v in VARIANTS))
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResultados em {RESULTS_PATH}")
    print(f"e_twap apos +10%/sem: {e_twap:+.4%} (L={1/(1+e_twap):.4f}); "
          f"e_clamp wick+30%: {anchor_error('clamp2', 0.0, 0.30):+.4%}")


if __name__ == "__main__":
    main()
