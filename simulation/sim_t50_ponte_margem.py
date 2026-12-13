#!/usr/bin/env python3
"""
T50 — Ponte e margem presa: onde mora o colateral entre a
chain do vault e a venue?

Premissa questionada: o pacote (USDC + short 1x) trata a
margem como se estivesse sempre na venue e sempre voltasse.
Se a venue e outra chain (M7: ponte Arbitrum -> venue,
custodia da conta de margem la, volta para pagar resgate),
o colateral tem tres estados que nenhum numero do pacote
precifica: em transito (mint depositado ainda nao virou
margem — tranche sem hedge), preso (ponte/sequenciador
parado com resgate pendente) e perdido (ponte/venue leva a
margem). A defesa candidata e um buffer local b (fracao do
NAV fora da venue, na chain do vault). Difere da T27
(dividir entre venues), da T42 (impairment nao reconhecido),
da T44 (ADL) e da T48 (short ausente): aqui o short existe,
o que pode nao voltar e a margem.

Mecanica (pacote semanal, funding +5,6%/ano, settle 0,03% —
convencao T20-T49; b=0 reproduz o pacote): short nocional
= NAV da semana, margem na venue = (1-b)*NAV, buffer local
= b*NAV. Payoff semanal identico para todo b enquanto o
short vive — o b nao custa arrasto, custa fronteira: a
margem zera em r = 1-b (b=0: +100%; b=0,2: +80%; b=0,5:
+50%; manutencao ignorada, fronteira otimista como no
resto do repo). Na liquidacao, a pergunta que decide tudo:
a margem e isolada sem recurso ao buffer (perda truncada
na margem, sobra o buffer b*NAV como piso) ou ha recurso
(deficit cobrado do buffer, sobra max(NAV*(1-r),0) = o
pacote)? As variantes buffer assumem SEM recurso; a coluna
pacote_b0 e tambem a regua COM recurso. Apos liquidar, o
residuo volta a ser pacote na semana seguinte (rehedge),
salvo a variante buffer20_sem_rehedge (caixa parado).

Episodios (aritmetica no mesmo script, b=0,2 salvo nota):
- ponte parada com resgate de 50% do supply: pago agora =
  min(demanda, buffer); o resto e fila (desconto forcado
  grade 10% sobre a fila, T40, fora da tabela principal).
- perda total da margem na ponte/venue (q=100%): restante
  = buffer (b=0: zero; b=0,2: US$ 18.000; b=0,5: 45.000).
- mint em transito: fluxo f=10% do NAV depositado e ainda
  sem hedge enquanto o BTC move r: gap vs. prometido =
  f*NAV*r (queda de 20% em transito: -US$ 1.800 que o
  pacote promete e o caixa parado nao entrega).

Grades sem fonte: b, demanda de resgate, q e r de transito
sao estresse, nao medicao (nenhuma serie de latencia/falha
de ponte no repo — M4/M7; frequencia nao modelada, nada
anualizado). Nao modelado: margem de manutencao e taxa de
liquidacao (fronteira real abaixo de 1-b), recurso juridico
/termos da venue sobre o deficit, quem paga o truncamento
(fundo de seguro da venue/ADL, T44), rendimento do buffer
(T22), custo/latencia normal da ponte por fluxo, caminhos
a mao sem historia real (M9).
"""

import csv
import os

S0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t50_ponte_margem.csv")
# variante -> (buffer b, rehedge do residuo apos liquidacao)
VARIANTS = {
    "pacote_b0": (0.0, True),
    "buffer10": (0.10, True),
    "buffer20": (0.20, True),
    "buffer50": (0.50, True),
    "buffer20_sem_rehedge": (0.20, False),
}


def run(returns, variant):
    b, rehedge = VARIANTS[variant]
    e = S0
    alive = True
    for r in returns:
        if e <= 0.0:
            break
        if not alive:
            continue  # caixa parado: sem hedge, sem funding
        if r >= 1.0 - b:
            # Liquidacao: margem (1-b)*e perdida, buffer sobra
            # (sem recurso). Funding/settle da semana perdidos.
            e = b * e
            if not rehedge:
                alive = False
            continue
        e_start = e
        e = e * (1.0 - r) * (1.0 - SETTLE) + e_start * FUNDING / 52.0
        if e <= 0.0:
            e = 0.0
    return e


def path(returns):
    return (returns + [0.0] * 52)[:52]


SCENARIOS = [
    ("T50-A", "Plano 52 sem", path([0.0] * 52)),
    ("T50-B", "Volatil +10%/-9,09% x26",
     path([0.10, -1.0 / 11.0] * 26)),
    ("T50-C", "Crash -10% x13", path([-0.10] * 13)),
    ("T50-D", "Emboscada +10%/+90%", path([0.10, 0.90])),
    ("T50-E", "Salto +85% sem 1", path([0.85])),
    ("T50-F", "Salto +100% sem 1", path([1.00])),
    ("T50-G", "Alta +50% x2", path([0.50, 0.50])),
    ("T50-H", "Reversao +60%/-50%", path([0.60, -0.50])),
]

# Episodios de ponte (b=0,2): pago agora/fila com resgate de
# 50%, restante se a margem some, gap do mint em transito.
EPISODES = {
    "pago_agora_b20_usd": min(0.50 * S0, 0.20 * S0),
    "fila_b20_usd": 0.50 * S0 - min(0.50 * S0, 0.20 * S0),
    "pago_agora_b0_usd": 0.0,
    "restante_perda_total_b20_usd": 0.20 * S0,
    "restante_perda_total_b50_usd": 0.50 * S0,
    "gap_transito_menos20_usd": 0.10 * S0 * -0.20,
    "desconto_fila_10pct_b20_usd":
        0.10 * (0.50 * S0 - min(0.50 * S0, 0.20 * S0)),
}


def main():
    rows = []
    for key, label, returns in SCENARIOS:
        row = {"key": key, "cenario": label}
        for v in VARIANTS:
            row[v + "_usd"] = f"{run(returns, v):.2f}"
        rows.append(row)
    for k, v in EPISODES.items():
        rows[0][k] = f"{v:.2f}"

    by_key = {row["key"]: row for row in rows}

    def val(key, col):
        return float(by_key[key][col])

    # Self-checks: identidades e fronteiras.
    # b=0 reproduz o pacote conhecido (plano e volatil da T48).
    assert abs(val("T50-A", "pacote_b0_usd") - 93_708.98) < 0.01
    assert abs(val("T50-B", "pacote_b0_usd") - 58_200.46) < 0.01
    # Sem liquidacao no caminho, todo b da o mesmo numero:
    # buffer nao custa arrasto, custa fronteira.
    for key in ("T50-A", "T50-B", "T50-C"):
        for v in VARIANTS:
            assert abs(val(key, v + "_usd")
                       - val(key, "pacote_b0_usd")) < 0.01, (key, v)
    # Fronteira 1-b: salto +85% mata b=0,2 (fronteira +80%) e
    # b=0,5, mas nao b=0,1 (+90%) nem o pacote (+100%).
    assert val("T50-E", "pacote_b0_usd") > 0.0
    assert abs(val("T50-E", "buffer10_usd")
               - val("T50-E", "pacote_b0_usd")) < 0.01
    # Residuo sem recurso: b=0,2 no salto +100% sobra o buffer
    # de 18.000 rehedgeado no plano; sem rehedge, 18.000 secos.
    assert val("T50-F", "pacote_b0_usd") == 0.0
    assert abs(val("T50-F", "buffer20_sem_rehedge_usd")
               - 18_000.00) < 0.01
    assert val("T50-F", "buffer20_usd") > 18_000.00
    # (51 semanas planas apos o salto: um pouco abaixo da
    # metade do plano de 52 semanas.)
    assert 45_000.00 < val("T50-F", "buffer50_usd") \
        < val("T50-A", "pacote_b0_usd") / 2.0
    # Emboscada: pacote sobrevive com 8.516,51; b=0,2 liquida
    # na semana 2 e o piso (20% de ~81.000) supera o pacote —
    # o truncamento sem recurso e opcao paga por alguem.
    assert abs(val("T50-D", "pacote_b0_usd") - 8_516.51) < 0.01
    assert val("T50-D", "buffer20_usd") > val("T50-D", "pacote_b0_usd")
    # Alta +50% x2: b=0,5 liquida nas duas semanas (fronteira
    # +50%), residuo 22.500 rehedgeado no plano.
    assert val("T50-G", "buffer50_usd") > 22_500.00
    assert abs(val("T50-G", "buffer20_usd")
               - val("T50-G", "pacote_b0_usd")) < 0.01
    # Episodios: ponte parada, resgate 50% (45.000), buffer
    # 20% (18.000) paga agora e 27.000 ficam na fila; b=0 nao
    # paga nada agora. Perda total da margem deixa o buffer.
    assert EPISODES["pago_agora_b20_usd"] == 18_000.00
    assert EPISODES["fila_b20_usd"] == 27_000.00
    assert EPISODES["pago_agora_b0_usd"] == 0.0
    assert EPISODES["restante_perda_total_b20_usd"] == 18_000.00
    assert EPISODES["restante_perda_total_b50_usd"] == 45_000.00
    assert EPISODES["gap_transito_menos20_usd"] == -1_800.00
    assert EPISODES["desconto_fila_10pct_b20_usd"] == 2_700.00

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
    print("\nEpisodios de ponte (b=0,2):")
    for k, v in EPISODES.items():
        print(f"  {k:<38} {v:>12,.2f}")
    print(f"\nResultados salvos em {RESULTS_PATH}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
