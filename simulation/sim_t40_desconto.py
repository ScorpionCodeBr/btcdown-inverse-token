#!/usr/bin/env python3
"""
T40 — Desconto secundario e banda de arbitragem: a saida entre lotes.

Premissa questionada: o holder sai pelo NAV. No pacote section-10
mint/resgate so acontece no lote semanal; entre lotes, quem precisa
sair vende no secundario — e o preco secundario nao tem ancora
mecanica no NAV ate o lote. O arbitrador que compra com desconto
d e resgata no lote carrega, sem hedge, a alavancagem derivada da
epoca L = (1+r1)/(1-r1) pelo resto da semana (r1 = movimento desde
a ancora): esperar rende NAV*(1 - L*r2) e o desconto de equilibrio
e r2* ~= d/L. Apos +50% (L=3), 5% de desconto "paga" so +1,67% de
alta adicional; apos -50% (L=1/3), os mesmos 5% exigem +15% — o
desconto e caro justamente quando o DOWN esta ganhando e a demanda
por saida/protecao aparece. Com hedge (long BTC/perp no tamanho
L*NAV) o arbitrador trava o desconto menos custo de hedge/capital;
sem market maker comprometido nem resgate continuo, a banda e o
que o capital disponivel cobrar, nao a taxa de 0,10% do desenho.

Posicao inicial US$ 90.000 na ancora. No momento da saida (r1 ja
ocorrido) NAV_agora = 90.000*(1-r1). Variantes de saida imediata:
- ESPERAR_LOTE: segura ate o lote, resgata NAV_final menos taxa
  de resgate 0,10% (funding/settle do resto da semana omitidos,
  <~0,14% — declarado).
- VENDER_1/3/5: vende agora com desconto de 1%/3%/5% sobre o NAV
  (grades de estresse, sem fonte: nenhum mercado secundario de
  DOWN existe — M4).
- VENDER_MM: desconto de 0,35% ilustrativo com market maker
  comprometido/hedgeado (custo de hedge + capital assumido, nao
  cotado).
- RESGATE_CONTINUO: contrafactual de desenho — resgate imediato
  pelo NAV menos 0,10% (custo de coorte da T37 nao incluido).

Caminhos a mao (r1, r2), sem historia real (M9): a frequencia de
continuacao vs reversao e de saida forcada intra-epoca decide o
custo medio; aqui so o custo condicional. Premium (preco acima do
NAV) e simetrico no mint e nao modelado em tabela propria.
"""

import csv
import os

NAV0 = 90_000.0
REDEEM_FEE = 0.001
MM_DISCOUNT = 0.0035   # ilustrativo, sem fonte (M4)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t40_desconto.csv")
VARIANTS = ["esperar_lote", "vender_1", "vender_3", "vender_5",
            "vender_mm", "resgate_continuo"]


def nav_now(r1):
    return NAV0 * max(0.0, 1.0 - r1)


def leverage(r1):
    """Alavancagem derivada intra-epoca: dNAV/NAV = -L * r2."""
    return (1.0 + r1) / (1.0 - r1)


def run(r1, r2, variant):
    nav = nav_now(r1)
    if variant == "esperar_lote":
        final = NAV0 * max(0.0, 2.0 - (1.0 + r1) * (1.0 + r2))
        return final * (1.0 - REDEEM_FEE)
    if variant == "vender_1":
        return nav * 0.99
    if variant == "vender_3":
        return nav * 0.97
    if variant == "vender_5":
        return nav * 0.95
    if variant == "vender_mm":
        return nav * (1.0 - MM_DISCOUNT)
    if variant == "resgate_continuo":
        return nav * (1.0 - REDEEM_FEE)
    raise ValueError(variant)


def breakeven_r2(r1, discount):
    """Alta adicional r2 em que esperar empata com vender a d."""
    return (1.0 - (1.0 - discount) / (1.0 - REDEEM_FEE)) / leverage(r1)


SCENARIOS = [
    ("T40-A", "Ancora, resto plano", 0.0, 0.0),
    ("T40-B", "Ancora, resto +10%", 0.0, 0.10),
    ("T40-C", "Ancora, resto -10%", 0.0, -0.10),
    ("T40-D", "Apos +50%, resto plano", 0.50, 0.0),
    ("T40-E", "Apos +50%, resto +10%", 0.50, 0.10),
    ("T40-F", "Apos +50%, reversao -33,3%", 0.50, -1.0 / 3.0),
    ("T40-G", "Apos -50%, resto plano", -0.50, 0.0),
    ("T40-H", "Apos -50%, rebote +90%", -0.50, 0.90),
    ("T40-I", "Apos -50%, resto -50%", -0.50, -0.50),
    ("T40-J", "Apos +10%, emboscada +90%", 0.10, 0.90),
    ("T40-K", "Apos -30%, reversao +42,9%", -0.30, 3.0 / 7.0),
    ("T40-L", "Apos +30%, resto +30%", 0.30, 0.30),
]


def main():
    # Self-checks: identidades da formula NAV = NAV0*(2-P/P0);
    # reversao completa devolve a ancora; emboscada zera; desconto
    # de equilibrio r2* ~= d/L nos tres regimes de L.
    assert abs(run(0.0, 0.0, "esperar_lote") - 89_910.0) < 0.01
    assert abs(run(0.50, -1.0 / 3.0, "esperar_lote") - 89_910.0) < 0.01
    assert abs(run(-0.30, 3.0 / 7.0, "esperar_lote") - 89_910.0) < 0.01
    assert run(0.10, 0.90, "esperar_lote") == 0.0
    assert abs(leverage(0.50) - 3.0) < 1e-12
    assert abs(leverage(-0.50) - 1.0 / 3.0) < 1e-12
    assert abs(breakeven_r2(0.50, 0.05) - 0.01635) < 0.0001
    assert abs(breakeven_r2(-0.50, 0.05) - 0.14715) < 0.0001
    assert abs(breakeven_r2(0.0, 0.03) - 0.02903) < 0.0001
    # Apos -50% vender a 5% no plano custa US$ 6.750,00 sobre o NAV;
    # apos +50% e continuacao, vender a 5% salva de esperar.
    assert abs(nav_now(-0.50) - run(-0.50, 0.0, "vender_5")
               - 6_750.0) < 0.01
    assert run(0.50, 0.10, "vender_5") > run(0.50, 0.10, "esperar_lote")
    assert run(-0.50, 0.0, "resgate_continuo") \
        > run(-0.50, 0.0, "vender_1")

    rows = []
    print(f"{'cenario (saida intra-epoca)':<34} | {'NAV agora':>11} | "
          + " | ".join(f"{v:>16}" for v in VARIANTS))
    print("-" * 142)
    for key, label, r1, r2 in SCENARIOS:
        vals = {v: run(r1, r2, v) for v in VARIANTS}
        rows.append({"key": key, "scenario": label,
                     "r1": f"{r1:.4f}", "r2": f"{r2:.4f}",
                     "nav_agora_usd": f"{nav_now(r1):.2f}",
                     "leverage": f"{leverage(r1):.4f}",
                     **{f"{v}_usd": f"{vals[v]:.2f}" for v in VARIANTS}})
        print(f"{label:<34} | {nav_now(r1):>11,.2f} | "
              + " | ".join(f"{vals[v]:>16,.2f}" for v in VARIANTS))
    print("\nDesconto de equilibrio r2* (alta adicional em que "
          "esperar empata com vender):")
    for r1 in (-0.50, -0.30, 0.0, 0.10, 0.30, 0.50):
        print(f"  r1={r1:+.0%} L={leverage(r1):.3f}x: "
              + ", ".join(f"d={d:.0%} -> r2*={breakeven_r2(r1, d):+.2%}"
                          for d in (0.01, 0.03, 0.05)))
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"\nResultados em {RESULTS_PATH}")


if __name__ == "__main__":
    main()
