#!/usr/bin/env python3
"""
T42 — Corrida sob impairment nao reconhecido: resgatar a NAV
publicado e justo quando os ativos ja valem menos?

Premissa questionada: o resgate a NAV publicado (formula
2*P0 - P, menos a taxa) e justo por construcao. Nao e, se os
ativos sofreram um haircut h que o NAV ainda nao reconheceu
(venue insolvente/pause, margem presa, PnL nao realizado que
nao volta — docs/RISKS.md lista insolvencia/pause da venue;
o whitepaper tem pause do owner, mas nenhuma regra de
alocacao da perda entre quem sai e quem fica). Quem resgata
primeiro sai a 100; a perda inteira concentra em quem fica:
fica/token = 100*(1-h-q)/(1-q), que zera em q = 1-h. E a
corrida bancaria classica dentro do vault — e racional mesmo
para quem acredita que h e pequeno, se os outros correrem.
Difere da T30 (custo de desmontar fluxo, swing): aqui o
problema nao e custo de execucao, e NAV defasado.

NAV publicado US$ 90.000, 900 DOWN a US$ 100. Ativos reais =
(1-h)*90.000 (mais recuperacao rec da parcela impaired onde
dito). q = fracao do supply que pede resgate. BTC parado,
salvo nas linhas de pausa (exposicao durante a espera).
Variantes (valor por token, US$):
- FIFO: resgate continuo a NAV publicado, ordem de chegada.
  fifo_primeiro = 100 (ate esgotar os ativos reais);
  fifo_medio_sai = media de quem sai; fifo_fica = quem fica.
- PRORATA: lote com haircut reconhecido antes de pagar —
  todos (sai e fica) recebem 100*(1-h) (+ recuperacao).
- GATE25: no maximo 25% do supply sai a NAV publicado;
  depois o haircut e reconhecido e o resto marca a mercado.
  Se o reconhecimento nunca vem, o gate so atrasa o FIFO.
- PAUSA: resgate suspenso 1 semana ate reconhecer, depois
  pro-rata — mas o short continua ligado: BTC +10% na semana
  da pausa multiplica o valor por 0,90 (e -10% por 1,10).
  Pausa protege a equidade e cobra exposicao (cf. T40).
Linha MINT: o simetrico — mint de 50% do NAV a preco
publicado com h=20% nao reconhecido subsidia o incumbente.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0
PRICE0 = NAV0 / SUPPLY          # US$ 100
GATE = 0.25
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t42_corrida.csv")


def true_assets(h, rec=0.0):
    return (1.0 - h) * NAV0 + rec * h * NAV0


def row_fifo(h, q, rec=0.0):
    assets = true_assets(h, rec)
    payout = min(q * NAV0, assets)          # sai a NAV publicado
    primeiro = PRICE0 if assets > 0 else 0.0
    medio = payout / (q * SUPPLY) if q > 0 else PRICE0
    fica = max(assets - payout, 0.0) / ((1.0 - q) * SUPPLY)
    return primeiro, medio, fica


def prorata(h, rec=0.0):
    return true_assets(h, rec) / SUPPLY


def gate_fica(h, q, rec=0.0):
    assets = true_assets(h, rec)
    g = min(q, GATE)
    payout = min(g * NAV0, assets)
    return max(assets - payout, 0.0) / ((1.0 - g) * SUPPLY)


# (key, rotulo, h, q, rec, fator_pausa)  fator_pausa: movimento
# do NAV durante 1 semana de pausa (BTC +10% -> 0,90).
SCENARIOS = [
    ("T42-A", "Controle h=0 q=50%", 0.00, 0.50, 0.0, 1.0),
    ("T42-B", "h=10% q=25%", 0.10, 0.25, 0.0, 1.0),
    ("T42-C", "h=10% q=50%", 0.10, 0.50, 0.0, 1.0),
    ("T42-D", "h=20% q=25%", 0.20, 0.25, 0.0, 1.0),
    ("T42-E", "h=20% q=50%", 0.20, 0.50, 0.0, 1.0),
    ("T42-F", "h=20% q=80% (limiar 1-h)", 0.20, 0.80, 0.0, 1.0),
    ("T42-G", "h=20% q=90% (alem do limiar)", 0.20, 0.90, 0.0, 1.0),
    ("T42-H", "h=50% q=25%", 0.50, 0.50 - 0.25, 0.0, 1.0),
    ("T42-I", "h=50% q=50% (limiar 1-h)", 0.50, 0.50, 0.0, 1.0),
    ("T42-J", "h=20% q=50% recuperacao 50%", 0.20, 0.50, 0.5, 1.0),
    ("T42-K", "h=20% pausa 1sem BTC +10%", 0.20, 0.50, 0.0, 0.90),
    ("T42-L", "h=20% pausa 1sem BTC -10%", 0.20, 0.50, 0.0, 1.10),
]


def main():
    rows = []
    for key, label, h, q, rec, pausa_f in SCENARIOS:
        primeiro, medio, fica = row_fifo(h, q, rec)
        rows.append({
            "key": key, "cenario": label,
            "h_pct": f"{h * 100:.0f}", "q_pct": f"{q * 100:.0f}",
            "fifo_primeiro_usd": f"{primeiro:.2f}",
            "fifo_medio_sai_usd": f"{medio:.2f}",
            "fifo_fica_usd": f"{fica:.2f}",
            "prorata_todos_usd": f"{prorata(h, rec):.2f}",
            "gate25_fica_usd": f"{gate_fica(h, q, rec):.2f}",
            "pausa_todos_usd": f"{prorata(h, rec) * pausa_f:.2f}",
        })

    # Mint simetrico: h=20%, mint novo de 50% do NAV publicado.
    h, mint_usd = 0.20, 0.50 * NAV0
    new_tokens = mint_usd / PRICE0
    post_price = (true_assets(h) + mint_usd) / (SUPPLY + new_tokens)
    marked_tokens = mint_usd / prorata(h)
    rows.append({
        "key": "T42-M", "cenario": "Mint +50% NAV h=20% (novo/incumbente)",
        "h_pct": "20", "q_pct": "-50",
        "fifo_primeiro_usd": f"{post_price:.2f}",   # valor do token novo
        "fifo_medio_sai_usd": f"{post_price:.2f}",
        "fifo_fica_usd": f"{post_price:.2f}",       # incumbente pos-mint
        "prorata_todos_usd": f"{prorata(h):.2f}",   # mint marcado
        "gate25_fica_usd": f"{post_price:.2f}",
        "pausa_todos_usd": f"{prorata(h):.2f}",
    })

    by_key = {r["key"]: r for r in rows}
    def val(key, col):
        return float(by_key[key][col + "_usd"])

    # Self-checks: identidades que tem de valer ao centavo.
    # Controle: sem haircut, tudo e 100.
    for col in ("fifo_primeiro", "fifo_medio_sai", "fifo_fica",
                "prorata_todos", "gate25_fica", "pausa_todos"):
        assert abs(val("T42-A", col) - 100.0) < 0.01, col
    # Conservacao (perda permanente): q*medio + (1-q)*fica = pro-rata.
    for key, _l, h, q, rec, _p in SCENARIOS:
        lhs = q * val(key, "fifo_medio_sai") + (1 - q) * val(key, "fifo_fica")
        assert abs(lhs - val(key, "prorata_todos")) < 0.02, key
    # Limiar: q = 1-h zera quem fica; alem, quem sai tarde tambem.
    assert val("T42-F", "fifo_fica") == 0.0
    assert val("T42-I", "fifo_fica") == 0.0
    assert abs(val("T42-G", "fifo_medio_sai") - 100.0 * 0.80 / 0.90) < 0.01
    # Gate fica entre FIFO e pro-rata quando q > 25%.
    for key in ("T42-C", "T42-E", "T42-F", "T42-I"):
        assert val(key, "fifo_fica") < val(key, "gate25_fica") \
            < val(key, "prorata_todos"), key
    # Recuperacao parcial: pro-rata 90, quem fica no FIFO 80.
    assert abs(val("T42-J", "prorata_todos") - 90.0) < 0.01
    assert abs(val("T42-J", "fifo_fica") - 80.0) < 0.01
    # Pausa: equidade pro-rata vezes o movimento da semana.
    assert abs(val("T42-K", "pausa_todos") - 72.0) < 0.01
    assert abs(val("T42-L", "pausa_todos") - 88.0) < 0.01
    # Mint: novo paga 100 por token que vale 86,67; marcado, 562,5 tok.
    assert abs(post_price - 86.67) < 0.01
    assert abs(marked_tokens - 562.5) < 1e-9
    assert abs(prorata(0.20) - 80.0) < 0.01

    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    cols = ["fifo_primeiro", "fifo_medio_sai", "fifo_fica",
            "prorata_todos", "gate25_fica", "pausa_todos"]
    print("T42 corrida sob impairment — NAV publicado US$ 90.000, "
          "900 DOWN a US$ 100 (valor por token)")
    print(f"{'cenario':<42} | " + " | ".join(f"{c:>15}" for c in cols))
    print("-" * 142)
    for r in rows:
        print(f"{r['cenario']:<42} | " + " | ".join(
            f"{float(r[c + '_usd']):>15,.2f}" for c in cols))
    print(f"\nMint marcado daria {marked_tokens:.1f} tokens ao novo "
          f"(contra {new_tokens:.0f} a preco publicado).")
    print(f"Wrote {RESULTS_PATH}")


if __name__ == "__main__":
    main()
