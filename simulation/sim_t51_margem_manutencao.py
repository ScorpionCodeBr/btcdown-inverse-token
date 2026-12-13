#!/usr/bin/env python3
"""
T51 — A fronteira se move: margem de manutencao (mm).

Premissa questionada: o pacote (USDC + short 1x) publica a
fronteira semanal como +100% — equity zero. Isso assume
margem de manutencao zero. Toda venue real liquida antes:
quando equity / nocional_mark < mm. Com short nocional = E
na ancora, apos retorno semanal r a equity e E(1-r) e o
nocional mark e E(1+r), logo a razao e (1-r)/(1+r) e a
liquidacao dispara em r* = (1-mm)/(1+mm): mm=1% -> +98,02%
(o numero solto da T32), mm=5% -> +90,48%, mm=10% ->
+81,82%, mm=25% -> +60,00%. A T32 citou mm=1% de passagem;
nenhuma tese precificou a escada, o residuo, nem a venue
SUBIR o mm no meio da posicao (hike de estresse / tier por
tamanho quando o NAV cresce no crash) — ai a fronteira anda
ate o preco, sem o preco andar. Difere da T44 (ADL: venue
fecha short vencedor), da T50 (buffer/ponte) e da Tese 7
(desalavancar por escolha): aqui quem desalavanca e a venue,
no pior momento, pela regra dela.

Mecanica (pacote semanal, funding +5,6%/ano, settle 0,03% —
convencao T20-T50; mm=0 reproduz o pacote): se r >= r*, a
venue liquida. Duas execucoes: no limite (residuo =
E*2mm/(1+mm), a equity no ponto de disparo — otimista,
assume book continuo) e gap (executa no preco final da
semana, residuo = max(E(1-r),0) — salto sem book). Residuo
rehedgeado como pacote na semana seguinte; funding/settle
da semana da liquidacao perdidos. Taxa de liquidacao fora
(grade separada no episodio). Variantes: mm 0/1/5/10/25%
no limite + mm10 gap.

Episodios (aritmetica no mesmo script):
- hike: semana a +60% (equity US$ 36.000, nocional mark
  US$ 144.000, razao 25,00%) e a venue sobe mm de 5% para
  30%: liquidacao imediata sem o preco se mover; taxa de
  liquidacao grade 1% do nocional = US$ 1.440,00.
- tier por tamanho: apos o crash o NAV e US$ 323.097,62 e
  o short reancorado tem o mesmo nocional; se o tier sobe
  mm de 1% para 10%, a fronteira da semana seguinte cai de
  +98,02% para +81,82% justamente quando o token esta
  grande — crescimento compra fronteira menor.

Grades sem fonte: mm, hike e tier sao estresse, nao medicao
(nenhuma tabela de mm da venue no repo — M4; mm real pode
ser fracao do nocional, da margem inicial ou tier por
tamanho, e a definicao muda a formula). Nao modelado: taxa
de liquidacao na tabela principal, liquidacao parcial,
cross-margin com outro colateral (T45), preco de execucao
intradia (caminho dentro da semana — so o r semanal conta),
funding constante grade (M8), caminhos a mao sem historia
real (M9).
"""

import csv
import os

S0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t51_margem_manutencao.csv")
# variante -> (mm, execucao no limite True / gap False)
VARIANTS = {
    "pacote_mm0": (0.0, True),
    "mm1": (0.01, True),
    "mm5": (0.05, True),
    "mm10": (0.10, True),
    "mm25": (0.25, True),
    "mm10_gap": (0.10, False),
}


def frontier(mm):
    return (1.0 - mm) / (1.0 + mm)


def run(returns, variant, peaks=None):
    mm, at_limit = VARIANTS[variant]
    e = S0
    for i, r in enumerate(returns):
        if e <= 0.0:
            break
        # Pico intra-semana: a liquidacao olha o caminho, nao
        # so o fechamento semanal (padrao: pico = retorno).
        peak = peaks[i] if peaks else r
        if peak >= frontier(mm):
            if at_limit:
                e = e * 2.0 * mm / (1.0 + mm)
            else:
                e = max(e * (1.0 - peak), 0.0)
            continue
        e_start = e
        e = e * (1.0 - r) * (1.0 - SETTLE) + e_start * FUNDING / 52.0
        if e <= 0.0:
            e = 0.0
    return e


def path(returns):
    return (returns + [0.0] * 52)[:52]


SCENARIOS = [
    ("T51-A", "Plano 52 sem", path([0.0] * 52)),
    ("T51-B", "Volatil +10%/-9,09% x26",
     path([0.10, -1.0 / 11.0] * 26)),
    ("T51-C", "Crash -10% x13", path([-0.10] * 13)),
    ("T51-D", "Emboscada +10%/+90%", path([0.10, 0.90])),
    ("T51-E", "Salto +85% sem 1", path([0.85])),
    ("T51-F", "Salto +100% sem 1", path([1.00])),
    ("T51-G", "Alta +50% x2", path([0.50, 0.50])),
    ("T51-H", "Reversao +60%/-50%", path([0.60, -0.50])),
    # Intra-semana: pico e fechamento divergem. +60% e depois
    # -50% na mesma semana fecha -20%; +90%/-50% fecha -5%.
    ("T51-I", "Intra +60%/-50% (fecha -20%)",
     path([-0.20]), [0.60] + [0.0] * 51),
    ("T51-J", "Intra +90%/-50% (fecha -5%)",
     path([-0.05]), [0.90] + [0.0] * 51),
]

# Episodios: hike de mm a +60% e tier pos-crash.
EPISODES = {
    "fronteira_mm1_pct": 100.0 * frontier(0.01),
    "fronteira_mm5_pct": 100.0 * frontier(0.05),
    "fronteira_mm10_pct": 100.0 * frontier(0.10),
    "fronteira_mm25_pct": 100.0 * frontier(0.25),
    "razao_equity_mais60_pct": 100.0 * (1.0 - 0.60) / (1.0 + 0.60),
    "equity_mais60_usd": S0 * (1.0 - 0.60),
    "nocional_mais60_usd": S0 * (1.0 + 0.60),
    "taxa_liq_1pct_mais60_usd": 0.01 * S0 * (1.0 + 0.60),
    "residuo_mm10_salto100_usd": S0 * 2.0 * 0.10 / 1.10,
    "residuo_mm25_salto100_usd": S0 * 2.0 * 0.25 / 1.25,
}


def main():
    rows = []
    for entry in SCENARIOS:
        key, label, returns = entry[0], entry[1], entry[2]
        peaks = entry[3] if len(entry) > 3 else None
        row = {"key": key, "cenario": label}
        for v in VARIANTS:
            row[v + "_usd"] = f"{run(returns, v, peaks):.2f}"
        rows.append(row)
    for k, v in EPISODES.items():
        rows[0][k] = f"{v:.2f}"

    by_key = {row["key"]: row for row in rows}

    def val(key, col):
        return float(by_key[key][col])

    # Self-checks: identidades e fronteiras.
    # mm=0 reproduz o pacote conhecido (plano e volatil).
    assert abs(val("T51-A", "pacote_mm0_usd") - 93_708.98) < 0.01
    assert abs(val("T51-B", "pacote_mm0_usd") - 58_200.46) < 0.01
    # Sem liquidacao no caminho, todo mm da o mesmo numero:
    # mm nao custa arrasto, custa fronteira (como o buffer T50).
    for key in ("T51-A", "T51-B", "T51-C", "T51-G"):
        for v in VARIANTS:
            assert abs(val(key, v + "_usd")
                       - val(key, "pacote_mm0_usd")) < 0.01, (key, v)
    # Fronteiras: (1-mm)/(1+mm).
    assert abs(EPISODES["fronteira_mm1_pct"] - 98.02) < 0.01
    assert abs(EPISODES["fronteira_mm5_pct"] - 90.48) < 0.01
    assert abs(EPISODES["fronteira_mm10_pct"] - 81.82) < 0.01
    assert abs(EPISODES["fronteira_mm25_pct"] - 60.00) < 1e-9
    # Salto +85%: pacote e mm5 (+90,48%) sobrevivem; mm10
    # (+81,82%) e mm25 liquidam — mas o residuo no limite
    # (2mm/(1+mm) da equity) supera o pacote ferido.
    assert val("T51-E", "pacote_mm0_usd") > 0.0
    assert abs(val("T51-E", "mm5_usd")
               - val("T51-E", "pacote_mm0_usd")) < 0.01
    assert val("T51-E", "mm10_usd") > val("T51-E", "pacote_mm0_usd")
    # Salto +100%: pacote zera; residuo no limite cresce com
    # mm (mm25 deixa 40% da equity); gap executa no preco
    # final e zera como o pacote — o piso e execucao, nao regra.
    assert val("T51-F", "pacote_mm0_usd") == 0.0
    assert val("T51-F", "mm10_gap_usd") == 0.0
    assert abs(EPISODES["residuo_mm10_salto100_usd"]
               - 16_363.64) < 0.01
    assert abs(EPISODES["residuo_mm25_salto100_usd"]
               - 36_000.00) < 0.01
    assert val("T51-F", "mm25_usd") > val("T51-F", "mm10_usd") > 0.0
    # Emboscada +10%/+90%: mm5 liquida na semana 2 (+90% <
    # +90,48%? nao: 90 < 90,48, sobrevive como o pacote);
    # mm10 liquida e o residuo supera o pacote.
    assert abs(val("T51-D", "pacote_mm0_usd") - 8_516.51) < 0.01
    assert abs(val("T51-D", "mm5_usd")
               - val("T51-D", "pacote_mm0_usd")) < 0.01
    assert val("T51-D", "mm10_usd") > val("T51-D", "pacote_mm0_usd")
    # Reversao +60%/-50%: mm25 liquida na fronteira exata
    # (+60%) e perde a queda seguinte — hedge morto nao
    # participa da reversao.
    assert val("T51-H", "mm25_usd") < val("T51-H", "pacote_mm0_usd")
    assert abs(val("T51-H", "mm10_usd")
               - val("T51-H", "pacote_mm0_usd")) < 0.01
    # Intra-semana: o fechamento mente. +60/-50 fecha -20%
    # (pacote ganha), mas mm25 liquida no pico e o residuo
    # em caixa nao participa da queda; +90/-50 fecha -5% e
    # mm10 liquida no pico, mm5 (+90,48%) sobrevive por pouco.
    assert val("T51-I", "pacote_mm0_usd") > 100_000.00
    assert val("T51-I", "mm25_usd") < 40_000.00
    assert abs(val("T51-I", "mm10_usd")
               - val("T51-I", "pacote_mm0_usd")) < 0.01
    assert abs(val("T51-J", "mm5_usd")
               - val("T51-J", "pacote_mm0_usd")) < 0.01
    assert val("T51-J", "mm10_usd") < val("T51-J", "pacote_mm0_usd") / 4.0
    # Episodio hike: a +60% a razao equity/nocional e 25%;
    # mm subindo para 30% liquida sem o preco andar.
    assert abs(EPISODES["razao_equity_mais60_pct"] - 25.00) < 1e-9
    assert EPISODES["equity_mais60_usd"] == 36_000.00
    assert EPISODES["nocional_mais60_usd"] == 144_000.00
    assert abs(EPISODES["taxa_liq_1pct_mais60_usd"]
               - 1_440.00) < 0.01

    fieldnames = (["key", "cenario"]
                  + [v + "_usd" for v in VARIANTS]
                  + list(EPISODES))
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    cols = list(VARIANTS)
    print(f"{'cenario':<28} | "
          + " | ".join(f"{c:>24}" for c in cols))
    for row in rows:
        print(f"{row['cenario']:<28} | "
              + " | ".join(f"{float(row[c+'_usd']):>24,.2f}"
                           for c in cols))
    print("\nEpisodios de mm:")
    for k, v in EPISODES.items():
        print(f"  {k:<38} {v:>12,.2f}")
    print(f"\nResultados salvos em {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
