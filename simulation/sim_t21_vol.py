#!/usr/bin/env python3
"""
T21 — alavancagem adaptativa por volatilidade (vol-target) em vez de
-1x fixo: questiona a premissa de que o alvo do token e sempre -1x,
em qualquer regime.

Ideia: o decaimento por volatilidade cresce com o quadrado do
movimento e com a alavancagem; reduzir L quando a volatilidade
recente esta alta corta o decaimento e afasta a fronteira terminal
(+1/L na semana, com colateral USDC e short Lx). O preco: o token
deixa de ser -1x — vira -Lx com L variavel, e a regra e simetrica:
ela nao distingue volatilidade "boa" (crash, em que o DOWN ganha)
de volatilidade "ruim" (lateral violento, em que o DOWN sangra).

Tres trilhas, colateral USDC, passos semanais, 52 semanas,
NAV0 = US$ 90.000, pacote secao 10 como base:

  FIXO-1   L = 1 sempre (o pacote semanal: liquidacao cheia maker
           0,03% do NAV/semana, funding +5,6%/ano sobre o nocional).
  FIXO-0.5 L = 0,5 sempre (o produto -0,5x honesto, sem regra).
  ADAPT    L_t = clip(alvo / RMS(retornos das 4 semanas anteriores),
           0,25, 1,0), alvo padrao 3,5%/semana; nas 4 primeiras
           semanas (sem historico) L = 1. Taxa de liquidacao e
           funding escalam com L (nocional L x NAV).

Payoff semanal bruto: NAV * (1 - L*r). Se L*r >= 1 o NAV zera e e
terminal (sem funding de ressurreicao). Sensibilidade do alvo
(2,5% / 3,5% / 5,0%) nos caminhos-chave.

Ressalvas: RMS de 4 semanas e uma escolha a priori, sem busca em
grade e sem historia real (M9); fechamentos semanais (liquidacao
intradia invisivel); funding constante +5,6%/ano (a versao
correlacionada e o cenario 31/M8 — em crash o funding real tende a
negativo, o que piora todas as trilhas e mais a de maior L); mudar
L toda semana e um trade a mais nao precificado alem da liquidacao
cheia ja cobrada; caminhos a mao. Nenhum numero aqui e promessa de
retorno: L variavel muda a promessa do produto.
"""

import csv
import math
import os

P0 = 90_000.0
NAV0 = 90_000.0
SETTLE_WEEKLY = 0.0003      # 0,03% do nocional (fecha+abre, pacote)
FUNDING_ANNUAL = 0.056      # baseline 2026 sobre o nocional (M2)
TARGET_DEFAULT = 0.035      # alvo de vol semanal do ADAPT
L_MIN, L_MAX = 0.25, 1.0
LOOKBACK = 4
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t21_vol.csv")


def leverage(mode, returns, i, target=TARGET_DEFAULT):
    if mode == "fixo1":
        return 1.0
    if mode == "fixo05":
        return 0.5
    hist = returns[max(0, i - LOOKBACK):i]
    if len(hist) < LOOKBACK:
        return L_MAX  # sem historico: comeca -1x (a emboscada morde aqui)
    rms = math.sqrt(sum(x * x for x in hist) / len(hist))
    if rms == 0.0:
        return L_MAX
    return min(L_MAX, max(L_MIN, target / rms))


def run(returns, mode, target=TARGET_DEFAULT):
    nav = NAV0
    levs = []
    for i, r in enumerate(returns):
        lev = leverage(mode, returns, i, target)
        levs.append(lev)
        gross = nav * (1.0 - lev * r)
        if gross <= 0:
            return 0.0, levs
        nav = (gross * (1.0 - SETTLE_WEEKLY * lev)
               + nav * lev * FUNDING_ANNUAL / 52.0)
    return nav, levs


def main():
    paths = [
        ("T21-A", "Flat 52w", [0.0] * 52),
        ("T21-B", "Sideways +5%/-4.76% 52w", [0.05, -0.05 / 1.05] * 26),
        ("T21-C", "Volatile +10%/-9.09% 52w", [0.10, -0.10 / 1.10] * 26),
        ("T21-D", "Crash -10%/wk x13, flat", [-0.10] * 13 + [0.0] * 39),
        ("T21-E", "Rally +5%/wk x13, flat", [0.05] * 13 + [0.0] * 39),
        ("T21-F", "Ambush +50% wk1, flat", [0.50] + [0.0] * 51),
        ("T21-G", "Drop -50% wk1, flat", [-0.50] + [0.0] * 51),
        ("T21-H", "+100% wk1, flat", [1.0] + [0.0] * 51),
        ("T21-I", "Rally +2%/wk x52", [0.02] * 52),
        ("T21-J", "Calm 26w, then volatile",
         [0.0] * 26 + [0.10, -0.10 / 1.10] * 13),
        ("T21-K", "Volatile 26w, then crash",
         [0.10, -0.10 / 1.10] * 13 + [-0.10] * 13 + [0.0] * 13),
    ]

    print("== T21 — volatility-target leverage vs fixed -1x / -0.5x ==")
    print(f"ADAPT: L = clip({TARGET_DEFAULT:.1%}/RMS(last {LOOKBACK} weekly "
          f"returns), {L_MIN}, {L_MAX}); first {LOOKBACK} weeks L=1.")
    print("USDC, weekly, settle 0.03% of notional, funding +5.6%/yr on notional.")
    print(f"{'path':<28} | {'fixo-1':>12} | {'fixo-0.5':>12} | "
          f"{'adapt':>12} | {'L adapt min/avg':>16}")
    print("-" * 96)
    rows = []
    for key, label, rets in paths:
        f1, _ = run(rets, "fixo1")
        f05, _ = run(rets, "fixo05")
        ad, levs = run(rets, "adapt")
        rows.append((key, label, f1, f05, ad, min(levs),
                     sum(levs) / len(levs)))
        print(f"{label:<28} | {f1:>12,.2f} | {f05:>12,.2f} | "
              f"{ad:>12,.2f} | {min(levs):>7.2f}/{sum(levs)/len(levs):<8.2f}")

    print()
    print("Sensitivity of ADAPT to the weekly vol target:")
    print(f"{'path':<28} | {'alvo 2.5%':>12} | {'alvo 3.5%':>12} | "
          f"{'alvo 5.0%':>12}")
    print("-" * 76)
    sens = []
    for key, label, rets in paths:
        vals = [run(rets, "adapt", t)[0] for t in (0.025, 0.035, 0.05)]
        sens.append((key, label, vals))
        print(f"{label:<28} | {vals[0]:>12,.2f} | {vals[1]:>12,.2f} | "
              f"{vals[2]:>12,.2f}")

    # --- self-checks (hand arithmetic) ---
    by_key = {r[0]: r for r in rows}
    # reference example, 1 week, gross of carry: -50% at L=1 -> 135,000
    # (DOWN US$150, redemption 3 BTC); +50% -> 45,000 (DOWN US$50)
    assert abs(NAV0 * (1 - 1.0 * -0.50) - 135_000.0) < 1e-9
    assert abs(NAV0 * (1 - 1.0 * 0.50) - 45_000.0) < 1e-9
    # flat: ADAPT never leaves L=1, so it equals FIXO-1 exactly, and
    # both beat FIXO-0.5 (half the funding, half the settle fee)
    assert abs(by_key["T21-A"][4] - by_key["T21-A"][2]) < 1e-6
    assert by_key["T21-A"][2] > by_key["T21-A"][3] > NAV0
    # +100% week 1: L=1 tracks die; FIXO-0.5 survives (boundary +200%)
    assert by_key["T21-H"][2] == 0.0 and by_key["T21-H"][4] == 0.0
    assert by_key["T21-H"][3] > 0.0
    # steady +2%/wk rally: RMS 2% < target, ADAPT stays at L=1 the
    # whole year — vol-target is blind to a low-vol trend
    assert abs(by_key["T21-I"][4] - by_key["T21-I"][2]) < 1e-6
    assert by_key["T21-I"][5] == 1.0
    # volatile sideways: ADAPT cuts decay vs FIXO-1 but the crash
    # upside is cut too — symmetry is the cost
    assert by_key["T21-C"][4] > by_key["T21-C"][2]
    assert by_key["T21-D"][4] < by_key["T21-D"][2]
    # ambush: ADAPT takes the +50% at L=1 like FIXO-1, then sits at
    # low L collecting less funding — ends at or below FIXO-1
    assert by_key["T21-F"][4] <= by_key["T21-F"][2]
    # tighter target = lower L in volatile paths = less decay there,
    # and less crash upside (monotone in the target on both)
    sens_by = {s[0]: s[2] for s in sens}
    assert sens_by["T21-C"][0] > sens_by["T21-C"][1] > sens_by["T21-C"][2]
    assert sens_by["T21-D"][0] < sens_by["T21-D"][1] < sens_by["T21-D"][2]

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "label", "fixo1_nav_usd", "fixo05_nav_usd",
                    "adapt_nav_usd", "adapt_l_min", "adapt_l_avg",
                    "target_weekly", "adapt_t025_nav_usd",
                    "adapt_t050_nav_usd"])
        sens_map = {s[0]: s[2] for s in sens}
        for key, label, f1, f05, ad, l_min, l_avg in rows:
            w.writerow([key, label, f"{f1:.2f}", f"{f05:.2f}",
                        f"{ad:.2f}", f"{l_min:.4f}", f"{l_avg:.4f}",
                        f"{TARGET_DEFAULT:.4f}",
                        f"{sens_map[key][0]:.2f}",
                        f"{sens_map[key][2]:.2f}"])
    print(f"\nResults saved to {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
