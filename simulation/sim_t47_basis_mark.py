#!/usr/bin/env python3
"""
T47 — Basis mark/index: o NAV e marcado em qual preco?

Premissa questionada: existe um preco so. No pacote (USDC + short
1x em perp), o PnL e a liquidacao da venue sao marcados no mark
price da perp, mas mint/resgate e o NAV publicado seguem o spot do
oraculo (index). A divergencia mark/index (basis b = mark/index-1)
nunca ganhou numero no repo — o M5 registrou a lacuna ("a regra de
reconciliacao entre o mark price da perp e o spot do oraculo nao
tem numero") e a T34 deixou "basis oraculo/venue fora do modelo".

Mecanica: semana com retorno do index r, basis inicial b0 (carreado
da semana anterior) e basis final b1; o retorno do mark e
r_mark = (1+r)*(1+b1)/(1+b0) - 1 e o PnL do short e -r_mark*S.
Ou seja: o NIVEL do basis nao importa (basis fixo de 2% reproduz o
pacote ao centavo — identidade abaixo); importa a VARIACAO do basis
dentro da epoca. A fronteira de liquidacao tambem e no mark:
(1+r)*(1+b1)/(1+b0) = 2, nao r = +100% no oraculo.

Variantes (52 semanas, funding +5,6%/ano sobre o nocional, settle
maker 0,03% — convencao T20-T46; b=0 reproduz o pacote):
- pacote: b = 0 sempre (regua).
- basis_fixo_2pct: b = +2% constante (identidade: = pacote).
- beta_mais10: b1 = +0,10*r (mark exagera o movimento do index;
  grade ilustrativa sem fonte — nenhuma serie mark/index medida,
  M4/M9). Fronteira no index cai para +84,43%.
- beta_menos10: b1 = -0,10*r (mark amortece). Fronteira +129,84%.
- alarga_2pp_sem1: b salta de 0 para +2% na semana 1 e fica
  (alargamento unico: perda unica de ~2% do NAV, depois identidade).

O CSV traz o NAV terminal de cada variante e, para beta_mais10, o
gap da semana 1 entre o NAV que o oraculo publicaria (1-r) e a
equity real na venue (1-r_mark): e esse gap que vira opcao gratuita
de mint/resgate contra o preco errado (M5) se a regra de
reconciliacao nao existir. Funding constante grade (M8): na venue
real o funding nasce do premium mark/index, entao basis que alarga
paga funding maior ao short e compensa parte da perda — nao
modelado, ressalva explicita. Caminhos a mao, sem historia real
(M9): a distribuicao real de delta-b semanal e o que decide.
"""

import csv
import math
import os

S0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t47_basis_mark.csv")
VARIANTS = ["pacote", "basis_fixo_2pct", "beta_mais10",
            "beta_menos10", "alarga_2pp_sem1"]


def basis_end(variant, r, week):
    if variant == "pacote":
        return 0.0
    if variant == "basis_fixo_2pct":
        return 0.02
    if variant == "beta_mais10":
        return 0.10 * r
    if variant == "beta_menos10":
        return -0.10 * r
    if variant == "alarga_2pp_sem1":
        return 0.02
    raise ValueError(variant)


def run(returns, variant):
    """Retorna (nav_final, gap_semana1_oraculo_menos_venue)."""
    s = S0
    b = 0.02 if variant == "basis_fixo_2pct" else 0.0
    gap1 = 0.0
    for week, r in enumerate(returns):
        if s <= 0.0:
            break
        b1 = basis_end(variant, r, week)
        r_mark = (1.0 + r) * (1.0 + b1) / (1.0 + b) - 1.0
        if week == 0:
            gap1 = s * (r_mark - r)  # oraculo (1-r) menos venue (1-r_mark)
        pnl = -r_mark * s
        s_raw = s + pnl
        b = b1
        if s_raw <= 0.0:
            s = 0.0
            break
        # settle sobre o NAV pos-PnL; funding sobre o nocional do
        # inicio da semana. Com b=0 reproduz o pacote.
        s = s_raw * (1.0 - SETTLE) + (s_raw - pnl) * FUNDING / 52.0
    return s, gap1


def frontier(beta):
    """r do index que zera a equity com b0=0, b1=beta*r:
    (1+r)*(1+beta*r) = 2."""
    # beta*r^2 + (1+beta)*r - 1 = 0
    a, bb, c = beta, 1.0 + beta, -1.0
    return (-bb + math.sqrt(bb * bb - 4 * a * c)) / (2 * a)


def path(returns):
    return (returns + [0.0] * 52)[:52]


SCENARIOS = [
    ("T47-A", "Plano 52 sem", path([0.0] * 52)),
    ("T47-B", "Volatil +10%/-9,09% x26",
     path([0.10, -1.0 / 11.0] * 26)),
    ("T47-C", "Crash -10% x13", path([-0.10] * 13)),
    ("T47-D", "Alta lenta +2% x52", path([0.02] * 52)),
    ("T47-E", "Alta +50% x2", path([0.50, 0.50])),
    ("T47-F", "Emboscada +10%/+90%", path([0.10, 0.90])),
    ("T47-G", "Salto +100% sem 1", path([1.00])),
    ("T47-H", "Salto +85% sem 1", path([0.85])),
    ("T47-I", "Rebote -50%/+90%", path([-0.50, 0.90])),
    ("T47-J", "Reversao +50%/-33,3%", path([0.50, -1.0 / 3.0])),
]


def main():
    rows = []
    for key, label, returns in SCENARIOS:
        row = {"key": key, "cenario": label}
        for v in VARIANTS:
            nav, gap1 = run(returns, v)
            row[v + "_usd"] = f"{nav:.2f}"
            if v == "beta_mais10":
                row["beta_mais10_gap_sem1_usd"] = f"{gap1:.2f}"
        rows.append(row)

    by_key = {r["key"]: r for r in rows}

    def val(key, col):
        return float(by_key[key][col])

    # Self-checks: identidades e fronteiras.
    # Plano/volatil/crash/alta lenta: pacote = numeros conhecidos.
    assert abs(val("T47-A", "pacote_usd") - 93_708.98) < 0.01
    assert abs(val("T47-B", "pacote_usd") - 58_200.46) < 0.01
    assert abs(val("T47-C", "pacote_usd") - 323_097.62) < 0.01
    assert abs(val("T47-D", "pacote_usd") - 32_812.03) < 0.01
    # Nivel nao importa: basis fixo de 2% = pacote em todo caminho.
    for key, _, _ in SCENARIOS:
        assert abs(val(key, "basis_fixo_2pct_usd")
                   - val(key, "pacote_usd")) < 0.01
    # Fronteiras no index: beta+10 -> +84,43%; beta-10 -> +129,84%.
    assert abs(frontier(0.10) - 0.8443) < 0.001
    assert abs(frontier(-0.10) - 1.2984) < 0.001
    # Salto +85%: pacote vive, beta+10 morre (fronteira 84,43%).
    assert val("T47-H", "pacote_usd") > 0.0
    assert val("T47-H", "beta_mais10_usd") == 0.0
    # Salto +100%: pacote e beta+10 morrem; beta-10 sobrevive.
    assert val("T47-G", "pacote_usd") == 0.0
    assert val("T47-G", "beta_mais10_usd") == 0.0
    assert val("T47-G", "beta_menos10_usd") > 0.0
    # Alargamento unico no plano: perde ~2% uma vez, nao por semana.
    perda = val("T47-A", "pacote_usd") - val("T47-A", "alarga_2pp_sem1_usd")
    assert 1_700.0 < perda < 1_900.0
    # Gap semana 1 na alta +50%: oraculo publica 45.000, venue tem
    # 38.250 antes de settle/funding — gap de 6.750 (7,5% do NAV).
    assert abs(val("T47-E", "beta_mais10_gap_sem1_usd") - 6_750.0) < 0.01
    # Crash: beta+10 ajuda na semana 1 (gap negativo: venue tem
    # mais que o oraculo publica), mas o ganho e emprestimo — na
    # normalizacao do basis (semana plana apos o crash) ele volta,
    # e o terminal fica abaixo do pacote. So fechar/resgatar com o
    # basis deslocado trava o ganho.
    assert val("T47-C", "beta_mais10_gap_sem1_usd") < 0.0
    assert val("T47-C", "beta_mais10_usd") < val("T47-C", "pacote_usd")
    # Emboscada e rebote: beta+10 morre onde o pacote sobrevive
    # (a segunda perna de alta com basis ja deslocado estoura a
    # fronteira do mark antes da do index).
    assert val("T47-F", "beta_mais10_usd") == 0.0
    assert val("T47-F", "pacote_usd") > 0.0
    assert val("T47-I", "beta_mais10_usd") == 0.0
    assert val("T47-I", "pacote_usd") > 0.0
    # Volatil: beta+10 piora o decay (basis oscila com o sinal).
    assert val("T47-B", "beta_mais10_usd") < val("T47-B", "pacote_usd")

    fieldnames = ["key", "cenario"] \
        + [v + "_usd" for v in VARIANTS] \
        + ["beta_mais10_gap_sem1_usd"]
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    print(f"{'cenario':<28} | " + " | ".join(f"{v:>18}" for v in VARIANTS)
          + f" | {'gap_sem1':>12}")
    for row in rows:
        print(f"{row['cenario']:<28} | "
              + " | ".join(f"{float(row[v + '_usd']):>18,.2f}"
                           for v in VARIANTS)
              + f" | {float(row['beta_mais10_gap_sem1_usd']):>12,.2f}")
    print(f"\nFronteira no index: beta+10 {frontier(0.10)*100:+.2f}%, "
          f"beta-10 {frontier(-0.10)*100:+.2f}% (pacote +100,00%)")
    print(f"Resultados salvos em {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
