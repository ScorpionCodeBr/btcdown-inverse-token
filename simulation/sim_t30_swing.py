#!/usr/bin/env python3
"""
T30 — swing pricing / taxa anti-diluicao: quem paga o custo de
desmontar o short quando alguem resgata (ou de montar quando alguem
entra)?

Premissa questionada: a taxa fixa de mint/resgate de 0,05%-0,1%
(invariante do desenho) precifica o fluxo como se ele custasse o
mesmo em qualquer tamanho. Nao custa: resgatar uma fracao q do vault
exige fechar q do short e trocar o produto para BTC, e o impacto de
mercado cresce com q. Com taxa fixa, o custo alem da taxa e socializado
para quem FICA — o NAV por token de quem nao resgatou cai, e resgatar
cedo (antes dos outros) vira vantagem: incentivo de corrida exatamente
no estresse, quando o impacto e maior. Fundos abertos resolvem isso
ha decadas com swing pricing / anti-dilution levy: o preco do fluxo
e ajustado pelo custo estimado da operacao, e quem fica nao paga
pela saida (ou entrada) dos outros.

Mecanica modelada (aritmetica de um evento, NAV0 = US$ 90.000,
supply 900, DOWN = US$ 100; preco do BTC parado para isolar o efeito
do fluxo — funding/settle fora do modelo):
- Resgate de fracao q: claim bruto = q*NAV. Custo de desmontar
  C = claim * (s + k*q), s = 0,10% (spread/taxa, igual ao teto da
  taxa fixa) e k = coeficiente de impacto ILUSTRATIVO (k=1% calmo,
  k=5% estresse: desmontar 100% do vault custaria s+k do claim).
  Nenhum k e cotacao — profundidade real da venue e o M4.
- FLAT (desenho atual): resgatante recebe claim*(1-0,10%), taxa fica
  no vault, e o vault paga C dos ativos. Quem fica absorve
  claim*k*q (a taxa cobre so o s).
- SWING: resgatante recebe claim - C (sem taxa extra). Quem fica
  fica inteiro por construcao — se a estimativa de C estiver certa.
- TETO: ajuste swing limitado a 1% do claim (tetos sao comuns para
  nao assustar o resgatante); o excedente volta para quem fica.
- LOTE (netting): mint e resgate na mesma epoca se compensam e so o
  fluxo liquido negocia — o lote semanal do pacote section-10 ja
  permite isso, mas nenhum cenario mediu o valor da compensacao.
- Mint simetrico: dinheiro novo M = m*NAV entra ao preco do NAV;
  montar o short custa C = M*(s + k*m/(1+m)) (impacto sobre a
  fracao do NAV final). FLAT dilui quem ja estava; SWING cobra do
  entrante (menos tokens pelo mesmo dinheiro).
- Corrida sequencial: 9 holders de 10% do supply original resgatam
  um apos o outro no estresse (k=5%); mede o preco recebido pelo
  primeiro vs o ultimo e o NAV/token de quem sobra.
- Sangria semanal: resgate de 5% das cotas restantes por semana,
  52 semanas, preco parado: erosao acumulada do NAV/token de quem
  fica sob FLAT vs SWING.

Ressalvas: k e grade ilustrativa sem fonte (impacto real depende de
tamanho absoluto vs profundidade — um vault de US$ 90 mil nao move
mercado nenhum; a tese so morde em escala, e a escala em que morde
e o M4); swing exige estimar C antes de executar (erro de estimativa
recria diluicao ou sobrecobra — governanca do parametro nao
modelada); preco parado isola o fluxo mas apaga a correlacao
estresse/preco (resgate em massa vem no rally que ja machuca o NAV);
mint/resgate continuo vs lote muda a frequencia dos eventos e nao
foi combinado com a T23; substancia juridica (swing em token
transferivel, preco unico vs duplo) nao modelada.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0
PRICE0 = NAV0 / SUPPLY
S = 0.001        # spread/taxa do unwind (0,10%)
FEE = 0.001      # taxa fixa de resgate (teto do invariante)
CAP = 0.01       # teto do ajuste swing (1% do claim)
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t30_swing.csv")


def redeem(nav, supply, q, k, mode):
    """(proceeds do resgatante, NAV restante, supply restante)."""
    claim = q * nav
    cost = claim * (S + k * q)
    if mode == "flat":
        proceeds = claim * (1.0 - FEE)
        remaining = nav - proceeds - cost
    elif mode == "swing":
        proceeds = claim - cost
        remaining = nav - claim
    elif mode == "teto":
        proceeds = claim - min(cost, CAP * claim)
        remaining = nav - proceeds - cost
    else:
        raise ValueError(mode)
    return proceeds, remaining, supply * (1.0 - q)


def mint(nav, supply, m, k, mode):
    """(tokens do entrante, NAV final, supply final); M = m*NAV."""
    money = m * nav
    cost = money * (S + k * m / (1.0 + m))
    price = nav / supply
    if mode == "flat":
        tokens = money / price
        final_nav = nav + money * (1.0 + FEE) - cost
    elif mode == "swing":
        tokens = (money - cost) / price
        final_nav = nav + money - cost
    else:
        raise ValueError(mode)
    return tokens, final_nav, supply + tokens


def run_sequential(k, mode, holders=9, each=0.10):
    """Holders de `each` do supply original resgatam em sequencia."""
    nav, supply = NAV0, SUPPLY
    per_token = []
    for _ in range(holders):
        q = (each * SUPPLY) / supply
        proceeds, nav, supply = redeem(nav, supply, q, k, mode)
        per_token.append(proceeds / (each * SUPPLY))
    return per_token, nav / supply


def run_bleed(k, mode, weeks=52, q=0.05):
    """Resgate semanal de q das cotas restantes, preco parado."""
    nav, supply = NAV0, SUPPLY
    paid = 0.0
    for _ in range(weeks):
        proceeds, nav, supply = redeem(nav, supply, q, k, mode)
        paid += proceeds
    return nav / supply, paid, nav


def rows():
    out = []
    for label, k in (("calm k=1%", 0.01), ("stress k=5%", 0.05)):
        for q in (0.10, 0.25, 0.50, 0.90):
            r = {mode: redeem(NAV0, SUPPLY, q, k, mode)
                 for mode in ("flat", "swing", "teto")}
            out.append({
                "key": f"T30-R{int(q*100)}-{label.split()[0]}",
                "path": f"Redeem {int(q*100)}% {label}",
                **{f"{mode}_stay_price": f"{r[mode][1]/r[mode][2]:.2f}"
                   for mode in r},
                **{f"{mode}_proceeds": f"{r[mode][0]:.2f}" for mode in r},
            })
    for label, k in (("calm k=1%", 0.01), ("stress k=5%", 0.05)):
        for m in (0.5, 1.0, 2.0):
            r = {mode: mint(NAV0, SUPPLY, m, k, mode)
                 for mode in ("flat", "swing")}
            out.append({
                "key": f"T30-M{int(m*100)}-{label.split()[0]}",
                "path": f"Mint +{int(m*100)}% NAV {label}",
                **{f"{mode}_stay_price": f"{r[mode][1]/r[mode][2]:.2f}"
                   for mode in r},
                **{f"{mode}_proceeds": f"{r[mode][0]:.2f}" for mode in r},
            })
    for mode in ("flat", "swing", "teto"):
        per_token, stay = run_sequential(0.05, mode)
        out.append({
            "key": f"T30-RUN-{mode}",
            "path": f"Run 9x10% stress ({mode})",
            "flat_stay_price": f"{stay:.2f}" if mode == "flat" else "",
            "swing_stay_price": f"{stay:.2f}" if mode == "swing" else "",
            "teto_stay_price": f"{stay:.2f}" if mode == "teto" else "",
            "flat_proceeds": f"{per_token[0]:.2f}" if mode == "flat" else "",
            "swing_proceeds": f"{per_token[0]:.2f}" if mode == "swing" else "",
            "teto_proceeds": f"{per_token[-1]:.2f}" if mode == "teto" else "",
            "first_per_token": f"{per_token[0]:.2f}",
            "last_per_token": f"{per_token[-1]:.2f}",
        })
    for label, k in (("calm k=1%", 0.01), ("stress k=5%", 0.05)):
        r = {mode: run_bleed(k, mode) for mode in ("flat", "swing")}
        out.append({
            "key": f"T30-BLEED-{label.split()[0]}",
            "path": f"Bleed 5%/wk x52 {label}",
            "flat_stay_price": f"{r['flat'][0]:.2f}",
            "swing_stay_price": f"{r['swing'][0]:.2f}",
            "teto_stay_price": "",
            "flat_proceeds": f"{r['flat'][1]:.2f}",
            "swing_proceeds": f"{r['swing'][1]:.2f}",
            "teto_proceeds": "",
        })
    # Netting: resgate 50% + mint 50% na mesma epoca, estresse.
    q, k = 0.50, 0.05
    gross_cost = q * NAV0 * (S + k * q) + q * NAV0 * (S + k * q / 1.5)
    out.append({
        "key": "T30-NET",
        "path": "Redeem 50% + mint 50% same epoch, stress",
        "flat_stay_price": "", "swing_stay_price": "",
        "teto_stay_price": "",
        "flat_proceeds": f"{gross_cost:.2f}",   # custo bruto sem netting
        "swing_proceeds": "0.00",               # custo com netting total
        "teto_proceeds": "",
    })
    return out


def self_checks():
    # SWING: quem fica fica inteiro, qualquer q e k.
    for q in (0.10, 0.50, 0.90):
        _, nav, supply = redeem(NAV0, SUPPLY, q, 0.05, "swing")
        assert abs(nav / supply - PRICE0) < 1e-9
    # FLAT: erosao de quem fica cresce com q e com k.
    prices = [redeem(NAV0, SUPPLY, q, 0.05, "flat")[1]
              / redeem(NAV0, SUPPLY, q, 0.05, "flat")[2]
              for q in (0.10, 0.25, 0.50, 0.90)]
    assert prices == sorted(prices, reverse=True)
    assert prices[0] < PRICE0
    # TETO fica entre FLAT e SWING para quem fica.
    for q in (0.25, 0.50, 0.90):
        p = {mode: redeem(NAV0, SUPPLY, q, 0.05, mode)[1]
             / redeem(NAV0, SUPPLY, q, 0.05, mode)[2]
             for mode in ("flat", "swing", "teto")}
        assert p["flat"] <= p["teto"] <= p["swing"]
    # Corrida: FLAT paga o primeiro mais que o ultimo e machuca quem
    # sobra; SWING protege quem sobra, mas o custo por token cresce
    # com a fatia, entao o ultimo tambem recebe menos — swing nao
    # elimina a vantagem de sair cedo, so para de cobra-la de quem
    # nao saiu.
    flat_pt, flat_stay = run_sequential(0.05, "flat")
    swing_pt, swing_stay = run_sequential(0.05, "swing")
    assert flat_pt[0] > flat_pt[-1] and flat_stay < PRICE0
    assert abs(swing_stay - PRICE0) < 1e-9
    assert swing_pt[0] > swing_pt[-1]  # custo real cresce com a fatia
    # Sangria: FLAT erode quem fica; SWING nao.
    assert run_bleed(0.05, "flat")[0] < PRICE0
    assert abs(run_bleed(0.05, "swing")[0] - PRICE0) < 1e-9
    # Mint SWING: preco de quem ja estava nao muda.
    _, nav, supply = mint(NAV0, SUPPLY, 1.0, 0.05, "swing")
    assert abs(nav / supply - PRICE0) < 1e-9
    _, nav, supply = mint(NAV0, SUPPLY, 1.0, 0.05, "flat")
    assert nav / supply < PRICE0


def main():
    self_checks()
    data = rows()
    fields = ["key", "path", "flat_stay_price", "swing_stay_price",
              "teto_stay_price", "flat_proceeds", "swing_proceeds",
              "teto_proceeds", "first_per_token", "last_per_token"]
    for r in data:
        for f in fields:
            r.setdefault(f, "")
    print(f"{'path':<44} | {'flat stay':>9} | {'swing stay':>10} | "
          f"{'teto stay':>9} | {'flat out':>10} | {'swing out':>10}")
    print("-" * 110)
    for r in data:
        print(f"{r['path']:<44} | {r['flat_stay_price']:>9} | "
              f"{r['swing_stay_price']:>10} | {r['teto_stay_price']:>9} | "
              f"{r['flat_proceeds']:>10} | {r['swing_proceeds']:>10}")
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows({f: r[f] for f in fields} for r in data)
    print(f"\nSaved to {RESULTS_PATH}")
    for mode in ("flat", "swing", "teto"):
        per_token, stay = run_sequential(0.05, mode)
        print(f"Run 9x10% stress {mode:<5}: primeiro US$ "
              f"{per_token[0]:.2f}/token, ultimo US$ "
              f"{per_token[-1]:.2f}/token, quem sobra US$ {stay:.2f}")
    for label, k in (("calmo k=1%", 0.01), ("estresse k=5%", 0.05)):
        for mode in ("flat", "swing"):
            price, paid, nav = run_bleed(k, mode)
            print(f"Sangria 5%/sem x52 {label} {mode:<5}: NAV/token "
                  f"final US$ {price:.2f}, pago US$ {paid:,.2f}, "
                  f"NAV restante US$ {nav:,.2f}")
    print("\nSelf-checks: OK (swing keeps stayers whole; flat erosion "
          "grows with q; cap between flat and swing; run pays first "
          "more than last under flat; bleed erodes only under flat; "
          "swing mint does not dilute)")


if __name__ == "__main__":
    main()
