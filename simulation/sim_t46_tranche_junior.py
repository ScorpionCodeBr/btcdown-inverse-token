#!/usr/bin/env python3
"""
T46 — Tranche junior de primeira perda: quem absorve a primeira
perda precisa ser o holder?

Premissa questionada: o NAV do holder e a unica margem do vault.
Aqui um capital externo junior J = b*S (S = NAV senior do holder,
US$ 90.000) entra na margem; o short semanal continua com nocional
S (o senior continua -1x antes do buffer). Perda da semana
(S*r, r > 0) e absorvida primeiro pelo junior ate J; ganho
(r < 0) vai inteiro ao senior. O senior paga premio anual sobre
J (grade ilustrativa sem fonte — nenhum provedor cotado, M4).
Fronteira senior: r = 1 + b (equity total S+J sobre nocional S).
Difere da T25 (reserva interna retida dos ganhos do proprio
holder) e da T33 (standby que injeta so no gatilho e compra DOWN
em distress): aqui o capital esta dentro desde o inicio e vende,
na pratica, um put spread semanal sobre o BTC.

Variantes (52 semanas, funding +5,6%/ano sobre o nocional,
settle maker 0,03% — convencao T20-T45; b=0 reproduz o pacote):
- pacote: b=0 (regua).
- junior25_sem_reposicao: b=0,25, premio 10%/ano sobre J; J
  depletado nao volta (buffer de um evento).
- junior25_com_reposicao: idem, mas J e restaurado a b*S no
  inicio de cada semana (aporte externo rastreado).
- junior50_com_reposicao: b=0,50, premio 10%/ano sobre J
  (= 5%/ano sobre S no inicio).
- junior25_premio50: b=0,25 com reposicao, premio 50%/ano
  sobre J (= 12,5%/ano sobre S no inicio).

O CSV traz o NAV senior terminal de cada variante e, para a
junior25_com_reposicao, o resultado liquido do junior
(J_final - J_inicial - aportes; premio ja esta dentro de J) e o
total absorvido — o senior sozinho embeleza, porque o capital
do junior nao e gratis. Caminhos a mao, sem historia real (M9):
a frequencia de semanas de alta decide o preco justo do premio.
"""

import csv
import os

S0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t46_tranche_junior.csv")
# variante -> (b, reposicao?, premio anual sobre J)
CONFIG = {
    "pacote": (0.0, False, 0.0),
    "junior25_sem_reposicao": (0.25, False, 0.10),
    "junior25_com_reposicao": (0.25, True, 0.10),
    "junior50_com_reposicao": (0.50, True, 0.10),
    "junior25_premio50": (0.25, True, 0.50),
}
VARIANTS = list(CONFIG)


def run(returns, variant):
    """Retorna (senior_final, junior_liquido, absorvido_total)."""
    b, reposicao, premio = CONFIG[variant]
    s = S0
    j = b * S0
    j_inicial = j
    aportes = 0.0
    absorvido = 0.0
    for r in returns:
        if s <= 0.0:
            break
        if reposicao:
            alvo = b * s
            if j < alvo:
                aportes += alvo - j
                j = alvo
        j_risco = j  # capital junior em risco na semana (base do premio)
        pnl = -r * s  # nocional = S do inicio da semana
        if pnl < 0.0:
            a = min(j, -pnl)
            absorvido += a
            j -= a
            pnl += a
        s_raw = s + pnl
        if s_raw <= 0.0:
            s = 0.0
            j = 0.0
            break
        # settle sobre o NAV pos-PnL; funding sobre o nocional do
        # inicio da semana (S pre-PnL = s_raw - pnl). Com b=0 isto
        # reproduz (1-r)*(1-settle) + funding/52 do pacote.
        s = s_raw * (1.0 - SETTLE) + (s_raw - pnl) * FUNDING / 52.0
        # Premio pago no fim da semana (senior vivo), sobre o J
        # que esteve em risco: fronteira fica exatamente 1+b.
        prem = premio / 52.0 * j_risco
        s -= prem
        j += prem
    junior_liquido = j - j_inicial - aportes
    return s, junior_liquido, absorvido


def path(returns):
    return (returns + [0.0] * 52)[:52]


SCENARIOS = [
    ("T46-A", "Plano 52 sem", path([0.0] * 52)),
    ("T46-B", "Volatil +10%/-9,09% x26",
     path([0.10, -1.0 / 11.0] * 26)),
    ("T46-C", "Crash -10% x13", path([-0.10] * 13)),
    ("T46-D", "Alta lenta +2% x52", path([0.02] * 52)),
    ("T46-E", "Alta +50% x2", path([0.50, 0.50])),
    ("T46-F", "Emboscada +10%/+90%", path([0.10, 0.90])),
    ("T46-G", "Salto +100% sem 1", path([1.00])),
    ("T46-H", "Salto +125% sem 1", path([1.25])),
    ("T46-I", "Rebote -50%/+90%", path([-0.50, 0.90])),
    ("T46-J", "Reversao +50%/-33,3%", path([0.50, -1.0 / 3.0])),
]


def main():
    rows = []
    for key, label, returns in SCENARIOS:
        row = {"key": key, "cenario": label}
        for v in VARIANTS:
            senior, junior_liq, absorvido = run(returns, v)
            row[v + "_senior_usd"] = f"{senior:.2f}"
            if v == "junior25_com_reposicao":
                row["junior25_junior_liquido_usd"] = f"{junior_liq:.2f}"
                row["junior25_absorvido_usd"] = f"{absorvido:.2f}"
        rows.append(row)

    by_key = {r["key"]: r for r in rows}

    def val(key, col):
        return float(by_key[key][col])

    # Self-checks: identidades e fronteiras.
    # Plano: pacote = numero conhecido das T20-T45.
    assert abs(val("T46-A", "pacote_senior_usd") - 93_708.98) < 0.01
    # Volatil/crash/alta lenta: pacote = numeros conhecidos.
    assert abs(val("T46-B", "pacote_senior_usd") - 58_200.46) < 0.01
    assert abs(val("T46-C", "pacote_senior_usd") - 323_097.62) < 0.01
    assert abs(val("T46-D", "pacote_senior_usd") - 32_812.03) < 0.01
    # Salto +100%: pacote zera; junior25 sobrevive (fronteira +125%).
    assert val("T46-G", "pacote_senior_usd") == 0.0
    assert val("T46-G", "junior25_com_reposicao_senior_usd") > 0.0
    # Salto +125%: fronteira do junior25 (morre); junior50 vive.
    assert val("T46-H", "junior25_com_reposicao_senior_usd") == 0.0
    assert val("T46-H", "junior50_com_reposicao_senior_usd") > 0.0
    # Crash: junior nao absorve nada; senior so paga premio.
    assert val("T46-C", "junior25_absorvido_usd") == 0.0
    assert val("T46-C", "junior25_com_reposicao_senior_usd") \
        < val("T46-C", "pacote_senior_usd")
    # Junior com reposicao perde no volatil a premio de 10%:
    # absorve muito mais do que recebe de premio.
    assert val("T46-B", "junior25_junior_liquido_usd") < 0.0
    assert val("T46-B", "junior25_absorvido_usd") > 50_000.0
    # Sem reposicao protege menos ou igual que com reposicao
    # onde a perda se repete (volatil, alta lenta).
    for key in ("T46-B", "T46-D"):
        assert val(key, "junior25_sem_reposicao_senior_usd") \
            <= val(key, "junior25_com_reposicao_senior_usd") + 0.01
    # Premio maior = senior menor no plano, junior melhor.
    assert val("T46-A", "junior25_premio50_senior_usd") \
        < val("T46-A", "junior25_com_reposicao_senior_usd")

    fieldnames = ["key", "cenario"] \
        + [v + "_senior_usd" for v in VARIANTS] \
        + ["junior25_junior_liquido_usd", "junior25_absorvido_usd"]
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    print(f"{'cenario':<28} | " + " | ".join(f"{v:>26}" for v in VARIANTS)
          + f" | {'junior_liq':>14} | {'absorvido':>14}")
    for row in rows:
        print(f"{row['cenario']:<28} | "
              + " | ".join(f"{float(row[v + '_senior_usd']):>26,.2f}"
                           for v in VARIANTS)
              + f" | {float(row['junior25_junior_liquido_usd']):>14,.2f}"
              + f" | {float(row['junior25_absorvido_usd']):>14,.2f}")
    print(f"\nResultados salvos em {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
