#!/usr/bin/env python3
"""
T36 — reancora assimetrica: o lote semanal precisa reancorar nos
dois sentidos?

Premissa questionada: o pacote section-10 reancora toda semana,
restaurando L = 1x tanto depois de ganhar (queda do BTC, NAV sobe,
q aumenta) quanto depois de perder (alta do BTC, NAV cai, q diminui).
Mas os dois sentidos nao sao simetricos em risco: reancorar depois
de perder e o que mantem a fronteira de morte a +100% da semana
seguinte; reancorar depois de ganhar e o que faz o ganho compor —
e tambem o que expoe o NAV inteiro ao rebote. Se q congela depois
de uma queda de -50%, L cai para 0,333x e a fronteira vai a +300%
desde o fundo; se q congela depois de uma alta, L passa de 1x e a
fronteira encolhe (familia da falha do keeper, T35).

Variantes (NAV0 = US$ 90.000, 52 semanas, funding +5,6%/ano sobre
o nocional no inicio da semana, settle maker 0,03% da equity em
cada reancora — convencao das T20-T35; simetrico reproduz o pacote,
plano US$ 93.708,98):
- SIMETRICO: reancora toda semana (regua, pacote section-10).
- SO_ALTA: reancora so depois de semana de alta do BTC (r > 0,
  NAV caiu): desalavanca sempre, realavanca nunca. Depois de
  ganhar, L < 1 e decai a cada nova queda.
- SO_QUEDA: reancora so depois de semana de queda (r < 0, NAV
  subiu): trava o ganho e realavanca; depois de perder, L > 1
  deriva sem teto (morre por composicao, como o MISS1 da T35).
- ALTA_OU_4SEM: SO_ALTA com reancora forcada a cada 4 semanas
  sem reancora (teto para a deriva de L para baixo).
- LIMIAR: reancora so se r > +5% ou r < -8% na semana (limiar
  assimetrico, sem teto de tempo — testa se limiar basta).

Morte terminal se equity <= 0 no fechamento semanal (pico
intra-semana fora do modelo: fronteiras otimistas). Mint/resgate
com L != 1 nao modelado: quem entra depois de uma queda compra
exposicao menor que -1x pelo mesmo preco de NAV — e parte do
custo de produto, nao detalhe. Caminhos a mao, sem historia real
(M9): a frequencia de tendencia vs reversao decide o sinal disto.
"""

import csv
import os

NAV0 = 90_000.0
P0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t36_assimetrica.csv")
VARIANTS = ["simetrico", "so_alta", "so_queda", "alta_ou_4sem", "limiar"]


def run(returns, variant):
    equity, price = NAV0, P0
    q = equity / price  # BTC vendidos a descoberto
    since = 0           # semanas desde a ultima reancora
    for r in returns:
        funding = q * price * FUNDING / 52.0
        equity += -q * price * r
        price *= 1.0 + r
        since += 1
        if equity <= 0.0:
            return 0.0
        if variant == "simetrico":
            rebalance = True
        elif variant == "so_alta":
            rebalance = r > 0.0
        elif variant == "so_queda":
            rebalance = r < 0.0
        elif variant == "alta_ou_4sem":
            rebalance = r > 0.0 or since >= 4
        elif variant == "limiar":
            rebalance = r > 0.05 or r < -0.08
        else:
            raise ValueError(variant)
        if rebalance:
            equity = equity * (1.0 - SETTLE) + funding
            q = equity / price
            since = 0
        else:
            equity += funding
    return equity


def path(returns):
    return (returns + [0.0] * 52)[:52]


FLAT = [0.0] * 52
VOL = [0.10, -1.0 / 11.0] * 26
CRASH = [-0.10] * 13
RALLY = [0.10] * 7

SCENARIOS = [
    ("T36-A", "Plano 52 sem", path(FLAT)),
    ("T36-B", "Volatil +10%/-9,09% sem", path(VOL)),
    ("T36-C", "Crash -10%/sem x13", path(CRASH)),
    ("T36-D", "Rally +10%/sem x7", path(RALLY)),
    ("T36-E", "Alta +50% x2 sem", path([0.50, 0.50])),
    ("T36-F", "Queda -50% x2 sem", path([-0.50, -0.50])),
    ("T36-G", "+50% depois -33,3% (reversao)", path([0.50, -1.0 / 3.0])),
    ("T36-H", "-50% depois +90% (rebote)", path([-0.50, 0.90])),
    ("T36-I", "+10% depois emboscada +90%", path([0.10, 0.90])),
    ("T36-J", "Rally lento +2%/sem x52", path([0.02] * 52)),
    ("T36-K", "Queda lenta -2%/sem x52", path([-0.02] * 52)),
    ("T36-L", "Oscila +7%/-6,54% sem", path([0.07, -0.07 / 1.07] * 26)),
]


def main():
    # Self-checks: simetrico reproduz o pacote; identidades com
    # trilhas ja registradas (so_queda no volatil = atraso2 da T35,
    # reancora a cada 2 semanas; alta_ou_4sem no crash = atraso4);
    # so_queda morre por composicao onde o simetrico sobrevive.
    assert abs(run(path(FLAT), "simetrico") - 93_708.98) < 0.01
    assert abs(run(path(VOL), "so_queda") - 94_703.54) < 0.01
    assert abs(run(path(CRASH), "alta_ou_4sem") - 251_768.07) < 0.01
    assert run(path([0.50, 0.50]), "so_queda") == 0.0
    assert run(path([0.02] * 52), "limiar") == 0.0   # +2% nunca dispara
    assert run(path([0.02] * 52), "so_alta") > 30_000.0
    # L apos -50% sem reancora: nocional 45 mil sobre NAV 135 mil.
    assert abs(45_000.0 / 135_000.0 - 1.0 / 3.0) < 1e-12

    rows = []
    print(f"{'cenario':<38} | " + " | ".join(f"{v:>11}" for v in VARIANTS))
    print("-" * 104)
    for key, label, returns in SCENARIOS:
        vals = {v: run(returns, v) for v in VARIANTS}
        rows.append({"key": key, "scenario": label,
                     **{f"{v}_usd": f"{vals[v]:.2f}" for v in VARIANTS}})
        print(f"{label:<38} | " + " | ".join(f"{vals[v]:>11,.2f}"
                                             for v in VARIANTS))
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResultados em {RESULTS_PATH}")


if __name__ == "__main__":
    main()
