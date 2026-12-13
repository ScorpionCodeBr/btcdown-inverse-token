#!/usr/bin/env python3
"""
T41 — Cesta multi-ativo: o inverso precisa ser de um ativo so?

Premissa questionada: o DOWN e -1x de UM ativo (BTC). A fronteira
terminal (+100% na semana = zero) e o decay sao de um unico
subjacente. Uma cesta 50/50 BTC/ETH (dois sleeves do pacote
section-10, cada um -1x semanal do seu ativo) diversifica a
fronteira: BTC +100% numa semana zera o sleeve BTC, mas o sleeve
ETH sobrevive se o ETH nao acompanhar. O preco e a promessa: a
cesta NAO e -1x do BTC — no crash so do BTC ela entrega metade;
no crash so do ETH ela ganha sem o BTC cair. E hedge de "cripto
cai", nao de BTC. Correlacao decide tudo: se BTC e ETH se movem
juntos (o regime de estresse tipico), a cesta e o BTC puro com
outro nome (identidade verificada no caminho sincronizado).

Posicao inicial US$ 90.000, 52 semanas. Retorno semanal de cada
sleeve = pacote section-10 ((1-r)*(1-settle) + funding/52,
funding +5,6%/ano igual nos dois ativos — grade: funding de ETH
e outro mercado, M8; settle maker 0,03% — convencao T20-T40).
Variantes:
- BTC100 / ETH100: reguas puras.
- CESTA_ESTATICA: 50/50 inicial, sleeves compoem sem rebalancear
  (os pesos derivam para o sleeve que ganhou).
- CESTA_REBAL: volta a 50/50 toda semana pagando 0,10%
  ilustrativo sobre o nocional ajustado (taxa mint/resgate do
  desenho; desconto secundario/capacidade nao modelados, M4).
- CESTA_75_25: 75% BTC / 25% ETH rebalanceado (compromisso).

Caminhos a mao (pares r_btc, r_eth), sem historia real (M9): a
correlacao BTC/ETH em estresse e a frequencia de movimentos
idiossincraticos decidem o sinal; aqui so o custo condicional.
Resgate em BTC da cesta nao desenhado (sleeve ETH resgata em
que? — pergunta de desenho, nao numero).
"""

import csv
import os

NAV0 = 90_000.0
FUNDING = 0.056
SETTLE = 0.0003
ADJUST_FEE = 0.001     # ilustrativo: taxa mint/resgate do desenho
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t41_cesta.csv")
VARIANTS = ["btc100", "eth100", "cesta_estatica", "cesta_rebal",
            "cesta_75_25"]
CONFIG = {  # (peso BTC inicial, rebalanceia?)
    "btc100": (1.0, False),
    "eth100": (0.0, False),
    "cesta_estatica": (0.5, False),
    "cesta_rebal": (0.5, True),
    "cesta_75_25": (0.75, True),
}


def down_factor(r):
    """Retorno semanal de um sleeve -1x (pacote section-10)."""
    if r >= 1.0:
        return 0.0
    return (1.0 - r) * (1.0 - SETTLE) + FUNDING / 52.0


def run(pairs, variant):
    w_btc, rebal = CONFIG[variant]
    btc = w_btc * NAV0
    eth = (1.0 - w_btc) * NAV0
    for r_btc, r_eth in pairs:
        btc *= down_factor(r_btc)
        eth *= down_factor(r_eth)
        if rebal and (btc + eth) > 0.0:
            target = w_btc * (btc + eth)
            trade = target - btc          # >0: vende ETH, compra BTC
            fee = abs(trade) * ADJUST_FEE
            btc += trade - fee / 2.0
            eth -= trade + fee / 2.0
    return btc + eth


def path(pairs):
    return (pairs + [(0.0, 0.0)] * 52)[:52]


VOL = (0.10, 0.10)
VOL_DN = (-1.0 / 11.0, -1.0 / 11.0)
SCENARIOS = [
    ("T41-A", "Plano 52 sem", path([(0.0, 0.0)] * 52)),
    ("T41-B", "Volatil sincronizado +10%/-9,09%",
     path([VOL, VOL_DN] * 26)),
    ("T41-C", "Volatil dessincronizado (opostos)",
     path([(0.10, -1.0 / 11.0), (-1.0 / 11.0, 0.10)] * 26)),
    ("T41-D", "Crash conjunto BTC -10% ETH -15% x13",
     path([(-0.10, -0.15)] * 13)),
    ("T41-E", "Crash so BTC -10% x13, ETH plano",
     path([(-0.10, 0.0)] * 13)),
    ("T41-F", "Crash so ETH -10% x13, BTC plano",
     path([(0.0, -0.10)] * 13)),
    ("T41-G", "BTC +100% 1 sem, ETH +20%",
     path([(1.00, 0.20)])),
    ("T41-H", "Emboscada BTC +10%/+90%, ETH +5%/+40%",
     path([(0.10, 0.05), (0.90, 0.40)])),
    ("T41-I", "Alta lenta BTC +2% ETH +3% x52",
     path([(0.02, 0.03)] * 52)),
    ("T41-J", "Reversao BTC +50%/-33,3% ETH +70%/-41,2%",
     path([(0.50, 0.70), (-1.0 / 3.0, -0.70 / 1.70)])),
    ("T41-K", "Queda BTC -50% x2, ETH -60% x2",
     path([(-0.50, -0.60)] * 2)),
    ("T41-L", "Alta BTC +50% x2, ETH +50% x2 (sincronizado)",
     path([(0.50, 0.50)] * 2)),
]


def main():
    rows = []
    for key, label, pairs in SCENARIOS:
        row = {"key": key, "cenario": label}
        for v in VARIANTS:
            row[v + "_usd"] = f"{run(pairs, v):.2f}"
        rows.append(row)

    by_key = {r["key"]: r for r in rows}
    def val(key, variant):
        return float(by_key[key][variant + "_usd"])

    # Self-checks: identidades que tem de valer ao centavo.
    # Plano: todas as variantes = pacote plano conhecido.
    for v in VARIANTS:
        assert abs(val("T41-A", v) - 93_708.98) < 0.01, (v, val("T41-A", v))
    # Sincronizado: cesta (estatica e rebal, ajuste zero) = BTC puro.
    for key in ("T41-B", "T41-L"):
        for v in ("cesta_estatica", "cesta_rebal", "cesta_75_25", "eth100"):
            assert abs(val(key, v) - val(key, "btc100")) < 0.01, (key, v)
    # Fronteira: BTC +100% zera o puro; a cesta sobrevive pelo ETH.
    assert val("T41-G", "btc100") == 0.0
    assert val("T41-G", "cesta_estatica") > 30_000.0
    # Crash so BTC: cesta entrega menos que o puro (diluicao);
    # crash so ETH: cesta ganha com BTC plano (promessa quebrada).
    assert val("T41-E", "cesta_rebal") < val("T41-E", "btc100")
    assert val("T41-F", "cesta_rebal") > val("T41-F", "btc100")
    # Dessincronizado: rebalancear colhe; estatica fica no meio.
    assert val("T41-C", "cesta_rebal") > val("T41-C", "cesta_estatica")

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("T41 cesta multi-ativo — posicao US$ 90.000, 52 semanas")
    print(f"{'cenario':<46} | " + " | ".join(f"{v:>15}" for v in VARIANTS))
    print("-" * 136)
    for r in rows:
        print(f"{r['cenario']:<46} | " + " | ".join(
            f"{float(r[v + '_usd']):>15,.2f}" for v in VARIANTS))
    print(f"\nWrote {RESULTS_PATH}")


if __name__ == "__main__":
    main()
