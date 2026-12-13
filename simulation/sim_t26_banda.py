#!/usr/bin/env python3
"""
T26 — rebalanceamento por banda de preco: o relogio precisa ser o calendario?

Premissa questionada: o pacote secao 10 reancora por calendario (a cada
7 dias), aconteca o que acontecer com o preco. A T23 escalonou o
calendario; a T18 usou sinal direcional (momentum). A T26 troca o
relogio pelo preco: a epoca termina quando o BTC se moveu +/-banda
desde a ancora (fechamento diario), com ou sem teto de idade de 7 dias.
Em mercado calmo, menos liquidacoes (menos custo maker); em mercado
violento, reancora antes de a alavancagem efetiva derivar longe de 1.

Mecanica modelada (pacote secao 10, USDC, short 1x, NAV0 = US$ 90.000,
364 dias): dentro da epoca, NAV = NAV_ancora * (1 - r_epoca); ao fechar
a epoca, NAV *= (1 - 0,03%) e soma funding de 5,6%/ano pro-rata aos
dias da epoca sobre o NAV da ancora — a mesma convencao semanal das
T20-T25 (plano de 52 epocas de 7 dias = US$ 93.708,98). Variantes:
PACOTE (calendario 7d), BANDA-5 e BANDA-10 (banda com teto de 7d),
BANDA-10-ST (banda 10% sem teto de idade), BANDA-25 (banda larga
com teto, so disjuntor) e DIARIO (reancora todo dia,
regua de custo/decay). Epoca com r >= +100% liquida (fronteira otimista
do pacote 1x); a banda e checada no fechamento, entao um gap salta a
banda sem disparar nada — banda nao e stop.

A aritmetica que decide: reancorar mais cedo compoe a tendencia (crash
e rally melhoram: (1,1)^2 > 1,2 e (0,9)^2 > 0,8) e piora a oscilacao
(+10%/-9,09% reancorado no meio = 0,9818; sem reancorar = 1,0). A
banda dispara exatamente nos movimentos grandes, sem saber se sao
tendencia ou oscilacao — e paga 0,03% a cada disparo. Sem teto, o
mercado calmo economiza liquidacoes mas a epoca (e a fila de
mint/resgate atrelada a ela) fica sem prazo, e a alavancagem efetiva
na entrada deriva dentro da banda.

Ressalvas: caminhos a mao, sem historia real (M9); funding constante
(M8); fronteira otimista e checagem so no fechamento diario (intradia
invisivel); bandas 5%/10% a priori, sem busca em grade; custo fixo de
keeper/gas por disparo nao precificado (so o maker proporcional);
mint/resgate no meio da epoca nao desenhado; ajuste de delta (T20)
mudaria o custo de todos os disparos.
"""

import csv
import os

NAV0 = 90_000.0
SETTLE = 0.0003
FUNDING_ANNUAL = 0.056
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t26_banda.csv")


def run(daily, band=None, max_age=7):
    """Retorna (nav_final, n_epocas, max_desvio_L_eff).

    band=None -> so calendario (max_age). max_age=None -> so banda.
    L_eff na ancora derivada: (P/P_ancora)/(1 - r_epoca); desvio =
    |L_eff - 1| medido nos fechamentos antes de fechar a epoca.
    """
    nav, anchor_price, price, age = NAV0, 1.0, 1.0, 0
    epochs, max_dev = 0, 0.0
    for r in daily:
        if nav <= 0.0:
            break
        price *= (1.0 + r)
        age += 1
        r_epoch = price / anchor_price - 1.0
        if r_epoch >= 1.0:
            return 0.0, epochs + 1, max_dev
        l_eff = (price / anchor_price) / (1.0 - r_epoch)
        max_dev = max(max_dev, abs(l_eff - 1.0))
        hit_band = band is not None and abs(r_epoch) >= band - 1e-12
        hit_age = max_age is not None and age >= max_age
        if hit_band or hit_age:
            nav = nav * (1.0 - r_epoch) * (1.0 - SETTLE) \
                + nav * FUNDING_ANNUAL * age / 364.0
            anchor_price, age, epochs = price, 0, epochs + 1
    if age > 0 and nav > 0.0:
        # Fecha a epoca aberta no fim do caminho (mesma convencao).
        r_epoch = price / anchor_price - 1.0
        nav = nav * (1.0 - r_epoch) * (1.0 - SETTLE) \
            + nav * FUNDING_ANNUAL * age / 364.0
        epochs += 1
    return nav, epochs, max_dev


def paths():
    flat = [0.0] * 364
    return [
        ("T26-A", "Flat 364d", flat),
        ("T26-B", "Calm osc +1%/-0.99% 364d", [0.01, -0.01 / 1.01] * 182),
        ("T26-C", "Volatile osc +3%/-2.91% 364d", [0.03, -0.03 / 1.03] * 182),
        ("T26-D", "Wide osc +7%/-6.54% 364d", [0.07, -0.07 / 1.07] * 182),
        ("T26-E", "Crash -2%/d x14, flat", [-0.02] * 14 + [0.0] * 350),
        ("T26-F", "Rally +2%/d x14, flat", [0.02] * 14 + [0.0] * 350),
        ("T26-G", "Fast rally +10%/d x7, flat", [0.10] * 7 + [0.0] * 357),
        ("T26-H", "Slow rally +0.3%/d 364d", [0.003] * 364),
        ("T26-I", "Slow slide -0.3%/d 364d", [-0.003] * 364),
        ("T26-J", "Ambush +60% d1, flat", [0.60] + [0.0] * 363),
        ("T26-K", "Ambush +100% d1, flat", [1.00] + [0.0] * 363),
        ("T26-L", "Stair crash -10% wk jumps x13",
         ([-0.10] + [0.0] * 6) * 13 + [0.0] * (364 - 91)),
        ("T26-M", "Whipsaw +12%/-10.71% wk jumps",
         ([0.12] + [0.0] * 6 + [-0.12 / 1.12] + [0.0] * 6) * 26),
        # Contraexemplo da banda larga: oscilacao diaria ACIMA da
        # banda de 10% dispara todo dia, igual a banda de 5% no
        # caminho largo — a largura e aposta de regime, nao protecao.
        ("T26-N", "Extreme osc +12%/-10.71% 364d",
         [0.12, -0.12 / 1.12] * 182),
    ]


VARIANTS = [
    ("pacote", None, 7),
    ("banda5", 0.05, 7),
    ("banda10", 0.10, 7),
    ("banda10_st", 0.10, None),
    ("banda25", 0.25, 7),
    ("diario", None, 1),
]


def self_checks():
    # Plano = pacote conhecido das T20-T25 (52 epocas de 7 dias).
    nav, n, _ = run([0.0] * 364, None, 7)
    assert abs(nav - 93_708.98) < 0.01 and n == 52, (nav, n)
    # Sem teto e sem movimento: uma epoca so, um settle so.
    nav_st, n_st, _ = run([0.0] * 364, 0.10, None)
    assert n_st == 1 and nav_st > nav, (nav_st, n_st)
    # Gap salta a banda: +100% no dia 1 zera todas as variantes.
    for _, band, age in VARIANTS:
        assert run([1.00] + [0.0] * 363, band, age)[0] == 0.0
    # Oscilacao larga: reancorar no meio piora (decay), entao a banda
    # de 5% (dispara todo dia) fica abaixo do pacote semanal, que por
    # sua vez fica abaixo de nao reancorar nunca (sem teto, banda que
    # nunca dispara neste caminho de amplitude 7% < 10%).
    wide = [0.07, -0.07 / 1.07] * 182
    assert run(wide, 0.05, 7)[0] < run(wide, None, 7)[0]
    assert run(wide, None, 7)[0] < run(wide, 0.10, None)[0]
    # Tendencia: reancorar compoe — banda de 5% vence o pacote no crash.
    crash = [-0.02] * 14 + [0.0] * 350
    assert run(crash, 0.05, 7)[0] > run(crash, None, 7)[0]
    # Banda limita o desvio de L_eff onde o calendario nao limita:
    # rally rapido +10%/dia x7.
    fast = [0.10] * 7 + [0.0] * 357
    assert run(fast, 0.10, 7)[2] < run(fast, None, 7)[2]


def main():
    self_checks()
    rows = []
    print(f"{'path':<34} | {'pacote':>11} {'ep':>4} | {'banda5':>11} {'ep':>4} | "
          f"{'banda10':>11} {'ep':>4} | {'b10 s/teto':>11} {'ep':>4} | {'banda25':>11} {'ep':>4} | {'diario':>11}")
    print("-" * 134)
    for key, label, daily in paths():
        out = {}
        for name, band, age in VARIANTS:
            out[name] = run(daily, band, age)
        rows.append({
            "key": key, "path": label,
            **{f"{name}_usd": f"{out[name][0]:.2f}" for name, _, _ in VARIANTS},
            **{f"{name}_epocas": out[name][1] for name, _, _ in VARIANTS},
            **{f"{name}_max_dev_leff": f"{out[name][2]:.4f}"
               for name, _, _ in VARIANTS},
        })
        print(f"{label:<34} | {out['pacote'][0]:>11,.2f} {out['pacote'][1]:>4} | "
              f"{out['banda5'][0]:>11,.2f} {out['banda5'][1]:>4} | "
              f"{out['banda10'][0]:>11,.2f} {out['banda10'][1]:>4} | "
              f"{out['banda10_st'][0]:>11,.2f} {out['banda10_st'][1]:>4} | "
              f"{out['banda25'][0]:>11,.2f} {out['banda25'][1]:>4} | "
              f"{out['diario'][0]:>11,.2f}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved to {RESULTS_PATH}")
    print("Self-checks: OK (flat package US$ 93,708.98 in 52 epochs; "
          "no-cap flat = 1 epoch; +100% gap zeroes every variant; "
          "band worsens wide oscillation, improves crash trend; "
          "band caps L_eff deviation in fast rally)")


if __name__ == "__main__":
    main()
