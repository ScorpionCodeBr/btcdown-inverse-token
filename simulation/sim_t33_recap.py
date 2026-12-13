#!/usr/bin/env python3
"""
T33 — recapitalizacao contingente (capital standby / CoCo do vault):
a fronteira precisa ser terminal, ou capital pre-comprometido pode
injetar margem no gatilho sem desmontar o short?

Premissa questionada: no pacote section-10 (colateral USDC, short
1x, lote semanal) uma alta intra-semana de +100% zera o NAV e o
token morre (convencao terminal dos cenarios 20-22/45). As defesas
ja medidas mexem na exposicao (T7 desalavanca, T26 banda reancora,
T23 tranches) ou na moeda da margem (T32). A T33 nao mexe na
posicao: capital standby pre-comprometido (escrow) injeta caixa
como margem quando a equity cai a 25% da ancora semanal (preco
+75% na semana, pacote 1x), restaurando a equity a 100% da
ancora, e recebe DOWN recem-emitido. O short NAO e redimensionado
ate o lote semanal seguinte: a fronteira da semana estende de
+100% para +175% (equity E(x) = E_a*(2-x) + 0,75*E_a zera em
x = 2,75) e o delta original e preservado — na reversao o holder
antigo recupera mais do que no reancoramento, na continuacao
perde mais (alavancagem temporaria de 1,75x sobre a equity
restaurada, promessa -1x suspensa ate o lote).

O numero que decide e POR TOKEN do holder original (900 DOWN),
nao o NAV total: injecao a preco justo nao cria valor para quem
ja estava — dilui a fracao, nao o preco. Comparadores:
- PACOTE: section-10 sem defesa intra-semana (plano US$ 93.708,98
  sobre 900 tokens, baseline conhecido).
- BANDA75: reancora intra-semana a +75% (familia T26), sem
  capital novo, custo extra de settle maker 0,03% por disparo.
  E a regua honesta: qualquer recap que redimensione o short no
  gatilho reproduz a BANDA75 menos taxa/desconto.
- RECAP_JUSTO: standby com teto de US$ 90.000 (1x NAV0), taxa de
  compromisso ilustrativa de 2%/ano sobre o teto (paga toda
  semana, usada ou nao), emissao ao NAV/token do gatilho.
- RECAP_DESC20: idem, emissao com 20% de desconto (o preco que
  capital de resgate cobra; grade ilustrativa, nao cotacao).

Mecanica (semanal, NAV0 = US$ 90.000, 900 DOWN a US$ 100, 52
semanas, funding +5,6%/ano sobre o nocional 1x, settle maker
0,03%/semana — convencao das T20-T32). Cada semana e (retorno de
fechamento, retorno de pico intra-semana); pico antes do
fechamento (pior caso). Gatilho quando a equity toca 25% da
ancora no caminho de subida; injecao de 0,75*E_a por disparo,
limitada ao teto restante; segundo disparo na mesma semana se a
equity voltar a 25% da ancora (preco +150% apos a primeira
injecao). Liquidacao terminal se a equity zerar no pico sem
teto restante. Carry da semana: E_fim = E_fech*(1-settle)
+ E_a*f/52 - taxa_standby (formula das T20-T32; na semana do
gatilho o funding sobre o nocional original e aproximacao).

Ressalvas: taxa de compromisso, desconto e teto sao grades sem
fonte (nenhum provedor standby cotado — e um mercado que nao
existe para este vault hoje); injecao instantanea no gatilho
assume escrow on-chain e keeper perfeito (gap de preco alem de
+175% entre blocos mata igual; latencia nao modelada); margem
de manutencao da venue ignorada (fronteiras otimistas, C1);
quem e o standby (holder, fundo, DAO) muda substancia juridica
e conflito de interesse — nao modelado; caminhos a mao sem
historia real (M9 — frequencia de semanas +75% nao medida);
mint/resgate na semana do gatilho nao desenhado.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY0 = 900.0
BASE_FUNDING = 0.056
SETTLE = 0.0003          # maker 0,015% x 2 lados x 1x, por semana
TRIGGER_FRAC = 0.25      # equity/ancora no gatilho (preco +75%)
COMMIT_CAP = 90_000.0    # teto standby = 1x NAV0
COMMIT_FEE = 0.02        # taxa de compromisso ilustrativa/ano
RESULTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "results_t33_recap.csv")

# variante -> (modo, desconto de emissao)
VARIANTS = {
    "pacote": ("none", 0.0),
    "banda75": ("band", 0.0),
    "recap_justo": ("recap", 0.0),
    "recap_desc20": ("recap", 0.20),
}


def run(weeks, variant):
    """Valor final dos 900 DOWN originais + (injecoes, disparos)."""
    mode, discount = VARIANTS[variant]
    equity = NAV0
    supply = SUPPLY0
    cap_left = COMMIT_CAP
    injected = 0.0
    triggers = 0
    for r_close, r_peak in weeks:
        anchor_e = equity
        x_peak = 1.0 + r_peak
        x_close = 1.0 + r_close
        if mode == "band":
            # Reancora a cada +75% a partir da ancora corrente.
            price = 1.0
            seg_anchor = 1.0
            p_token = equity / supply
            while x_peak / seg_anchor >= 1.0 + (1.0 - TRIGGER_FRAC):
                trig = seg_anchor * (2.0 - TRIGGER_FRAC)
                p_token *= TRIGGER_FRAC * (1.0 - SETTLE)
                seg_anchor = trig
                triggers += 1
                price = trig
            # Fechamento a partir da ultima ancora (pico ja passou;
            # se o fechamento esta abaixo da ancora, e reversao).
            p_token *= (2.0 - x_close / seg_anchor)
            if p_token <= 0.0:
                return 0.0, injected, triggers
            equity = supply * p_token
        else:
            # Equity ao preco x (relativo a ancora): E_a*(2-x) + C.
            cum_inj = 0.0
            while True:
                e_peak = anchor_e * (2.0 - x_peak) + cum_inj
                # Gatilho: equity toca TRIGGER_FRAC*E_a na subida.
                x_trig = 2.0 - TRIGGER_FRAC + cum_inj / anchor_e
                if (mode == "recap" and cap_left > 0.0
                        and x_peak >= x_trig):
                    want = (1.0 - TRIGGER_FRAC) * anchor_e
                    inj = min(want, cap_left)
                    e_trig = TRIGGER_FRAC * anchor_e
                    p_trig = e_trig / supply
                    supply += inj / ((1.0 - discount) * p_trig)
                    cap_left -= inj
                    injected += inj
                    cum_inj += inj
                    triggers += 1
                    continue
                break
            e_peak = anchor_e * (2.0 - x_peak) + cum_inj
            if e_peak <= 0.0:
                return 0.0, injected, triggers
            equity = anchor_e * (2.0 - x_close) + cum_inj
            if equity <= 0.0:
                return 0.0, injected, triggers
        fee = (COMMIT_CAP * COMMIT_FEE / 52.0
               if mode == "recap" else 0.0)
        equity = equity * (1.0 - SETTLE) + anchor_e * BASE_FUNDING / 52.0 - fee
        if equity <= 0.0:
            return 0.0, injected, triggers
    return SUPPLY0 * equity / supply, injected, triggers


def wk(r_close, r_peak=None):
    return (r_close, r_close if r_peak is None else r_peak)


def paths():
    flat = [wk(0.0)] * 52
    volatile = [wk(0.10), wk(-0.10 / 1.10)] * 26
    crash = [wk(-0.10)] * 13 + [wk(0.0)] * 39
    rally_slow = [wk(0.10)] * 13 + [wk(0.0)] * 39
    ambush74 = [wk(0.74)] + [wk(0.0)] * 51
    ambush90 = [wk(0.90)] + [wk(0.0)] * 51
    ambush120 = [wk(1.20)] + [wk(0.0)] * 51
    ambush200 = [wk(2.00)] + [wk(0.0)] * 51
    spike120 = [wk(0.0, r_peak=1.20)] + [wk(0.0)] * 51
    spike200 = [wk(0.0, r_peak=2.00)] + [wk(0.0)] * 51
    double90 = [wk(0.90), wk(0.90)] + [wk(0.0)] * 50
    ambush_then_crash = [wk(0.90)] + [wk(-0.10)] * 13 + [wk(0.0)] * 38
    return [
        ("T33-A", "Flat 52w", flat),
        ("T33-B", "Volatile +10%/-9.09% wk x52", volatile),
        ("T33-C", "Crash -10%/wk x13, flat", crash),
        ("T33-D", "Rally lento +10%/wk x13, flat", rally_slow),
        ("T33-E", "Ambush +74% wk1 (sob gatilho)", ambush74),
        ("T33-F", "Ambush +90% wk1, flat", ambush90),
        ("T33-G", "Ambush +120% wk1, flat", ambush120),
        ("T33-H", "Ambush +200% wk1, flat", ambush200),
        ("T33-I", "Spike +120% intra-wk1, revert", spike120),
        ("T33-J", "Spike +200% intra-wk1, revert", spike200),
        ("T33-K", "Ambush +90% x2 sem, flat", double90),
        ("T33-L", "Ambush +90%, depois crash", ambush_then_crash),
    ]


def rows():
    out = []
    for key, label, weeks in paths():
        r = {v: run(weeks, v) for v in VARIANTS}
        out.append({
            "key": key, "path": label,
            **{f"{v}_usd": f"{r[v][0]:.2f}" for v in VARIANTS},
            "recap_injected_usd": f"{r['recap_justo'][1]:.2f}",
            "recap_triggers": r["recap_justo"][2],
        })
    return out


def self_checks():
    by_key = {k: w for k, _, w in paths()}
    # Baseline conhecido do pacote no plano (900 tokens).
    assert abs(run(by_key["T33-A"], "pacote")[0] - 93_708.98) < 0.01
    # Sem gatilho, banda = pacote (volatil/crash nao tocam +75%/sem).
    for key in ("T33-B", "T33-C", "T33-D", "T33-E"):
        assert abs(run(by_key[key], "banda75")[0]
                   - run(by_key[key], "pacote")[0]) < 0.01
        # Recap sem gatilho = pacote menos a taxa de compromisso.
        assert run(by_key[key], "recap_justo")[0] < run(by_key[key], "pacote")[0]
        assert run(by_key[key], "recap_justo")[2] == 0
    # Fronteira: pacote morre a +120%; banda e recap vivem;
    # +200% de fechamento: recap dispara 2x (teto 90k = 0,75*90k
    # + 15k parcial) e mesmo assim a equity no pico zera?
    # E(3,0) = 90k*(2-3) + 90k = 0 -> terminal.
    assert run(by_key["T33-G"], "pacote")[0] == 0.0
    assert run(by_key["T33-G"], "banda75")[0] > 0.0
    assert run(by_key["T33-G"], "recap_justo")[0] > 0.0
    assert run(by_key["T33-H"], "recap_justo")[0] == 0.0
    assert run(by_key["T33-H"], "banda75")[0] > 0.0
    # Spike que reverte: preservar o delta (recap justo) recupera
    # mais que reancorar (banda); desconto cobra dos dois lados.
    assert (run(by_key["T33-I"], "recap_justo")[0]
            > run(by_key["T33-I"], "recap_desc20")[0]
            > run(by_key["T33-I"], "banda75")[0] > 0.0)
    # Continuacao (+120% fecha): delta preservado perde da banda.
    assert (run(by_key["T33-G"], "banda75")[0]
            > run(by_key["T33-G"], "recap_justo")[0]
            > run(by_key["T33-G"], "recap_desc20")[0] > 0.0)
    # Teto: duas emboscadas +90% consomem 67,5k + 22,5k parcial;
    # injecao total nao passa do teto de 90k.
    assert run(by_key["T33-K"], "recap_justo")[1] <= COMMIT_CAP + 1e-9
    assert run(by_key["T33-K"], "recap_justo")[2] == 2


def main():
    self_checks()
    data = rows()
    cols = list(VARIANTS)
    print(f"{'path':<36} | " + " | ".join(f"{c:>12}" for c in cols)
          + " | injected | trig")
    print("-" * 104)
    for r in data:
        print(f"{r['path']:<36} | " + " | ".join(
            f"{float(r[c + '_usd']):>12,.2f}" for c in cols)
            + f" | {float(r['recap_injected_usd']):>8,.0f} | {r['recap_triggers']}")
    fields = (["key", "path"] + [f"{c}_usd" for c in cols]
              + ["recap_injected_usd", "recap_triggers"])
    with open(RESULTS_PATH, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    print(f"\nSaved to {RESULTS_PATH}")
    print("Self-checks: OK (pacote flat 93,708.98; banda == pacote "
          "sem gatilho; recap sem gatilho = pacote - taxa; +120% "
          "mata pacote, banda/recap vivem; +200% mata recap no "
          "teto, banda vive; spike-reversao recap_justo > desc20 > "
          "banda; continuacao banda > recap; teto respeitado)")


if __name__ == "__main__":
    main()
