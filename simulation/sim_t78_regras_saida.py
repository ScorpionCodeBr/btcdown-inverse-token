#!/usr/bin/env python3
"""Tese 78 -- Regras de saida do detentor: stop, take-profit, trailing.

Nenhuma tese mediu a regra de saida de quem segura DOWN: stop-loss,
take-profit ou trailing stop sobre a posicao. Posicao de US$ 90.000
por 30 dias, regras avaliadas no fechamento diario (o desenho base
rebalanceia 1x/dia; intradiario nao existe aqui): segurar; stop de
-10%/-20%/-30% sobre a entrada; take-profit de +50%; trailing de
20% abaixo do pico. Saida vira caixa (sem reentrada), taxa de
resgate de 10 bps (grade) onde dito.

O ponto: o stop nao entrega o numero do rotulo -- sai no primeiro
fechamento abaixo do nivel (overshoot), nao protege do gap de um
dia so (o mesmo dia que mata o vault atravessa qualquer stop), no
lateral ele e um temporizador de decay que dispara com o BTC
parado, e no V ele trava a perda que o segurar recuperaria. Como
hedge, o stop desliga a protecao exatamente depois da alta -- se o
crash vem depois, o detentor esta descoberto.

Caminhos a mao, sem serie real (M9), DOWN bruto alem da taxa onde
dita: custos internos do vault, desconto T40/T62, funding e
impostos fora. Sem deploy, sem dinheiro real.
"""
import csv
import math
import os

TOTAL = 90_000.0
DAYS = 30
EXIT_FEE = 0.0010  # 10 bps, grade ilustrativa sem fonte (M4/M8)
rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def down_index(returns):
    """Indice D_0..D_30 do DOWN: retorno diario -r do BTC."""
    idx = [1.0]
    for r in returns:
        idx.append(idx[-1] * (1.0 - r))
    return idx


def sideways(a):
    """Ciclo de 2 dias: +a depois -a/(1+a); BTC termina igual."""
    return [a, -a / (1.0 + a)] * (DAYS // 2)


PATHS = {
    "alta2": [0.02] * DAYS,                    # BTC +2%/dia x30
    "queda2": [-0.02] * DAYS,                  # BTC -2%/dia x30
    "lat10": sideways(0.10),                   # lateral +-10%
    "lat2": sideways(0.02),                    # lateral +-2%
    "gap50": [0.50] + [0.0] * 29,              # BTC +50% num dia
    "v_alta_queda": [0.02] * 15 + [-0.02] * 15,
    "v_queda_alta": [-0.02] * 15 + [0.02] * 15,
    "crash_recup": [-0.10] * 5 + [0.10] * 5 + [0.0] * 20,
}


def run(idx, stop=None, tp=None, trail=None):
    """(valor final US$, dia da saida). Sem reentrada; caixa rende 0."""
    peak = 1.0
    for t in range(1, len(idx)):
        peak = max(peak, idx[t])
        if stop is not None and idx[t] <= 1.0 - stop:
            return TOTAL * idx[t], t
        if tp is not None and idx[t] >= 1.0 + tp:
            return TOTAL * idx[t], t
        if trail is not None and idx[t] <= peak * (1.0 - trail):
            return TOTAL * idx[t], t
    return TOTAL * idx[-1], DAYS


RULES = [("segurar", {}), ("stop10", {"stop": 0.10}),
         ("stop20", {"stop": 0.20}), ("stop30", {"stop": 0.30}),
         ("tp50", {"tp": 0.50}), ("trail20", {"trail": 0.20})]

# A-H -- cada caminho x cada regra: valor final (extra=dia da saida)
for i, name in enumerate(PATHS, 1):
    idx = down_index(PATHS[name])
    for j, (label, kw) in enumerate(RULES, 1):
        v, day = run(idx, **kw)
        add(f"T78-{chr(64 + i)}{j}",
            f"{name} {label}: valor final US$ (extra=dia saida)",
            v, day)

# I -- overshoot do stop na alta de +2%/dia: sai abaixo do rotulo
idx_alta = down_index(PATHS["alta2"])
for j, s in enumerate([0.10, 0.20, 0.30], 1):
    v, day = run(idx_alta, stop=s)
    add(f"T78-I{j}", f"alta2 stop{int(s * 100)}: perda realizada "
        f"(extra=rotulo)", v / TOTAL - 1, -s)

# J -- stop como temporizador de decay: dias ate -20% so de lateral
for j, a in enumerate([0.02, 0.05, 0.10], 1):
    cycle = (1.0 - a) * (1.0 + a / (1.0 + a))  # DOWN por ciclo de 2d
    days = 2.0 * math.log(0.80) / math.log(cycle)
    add(f"T78-J{j}", f"lateral +-{int(a * 100)}%: dias ate stop20 so "
        f"de decay (extra=ciclo DOWN)", days, cycle)

# K -- hedge desligado: 1 BTC + US$ 90 mil de DOWN; BTC +2%/dia x12
# (stop20 dispara), depois crash de -50% num dia. Com stop, o crash
# pega so o BTC; segurando, o DOWN paga metade da queda do dia.
btc_at_stop = 90_000.0 * 1.02 ** 12
down_at_stop, stop_day = run(idx_alta, stop=0.20)
assert stop_day == 12
btc_after = btc_at_stop * 0.50
add("T78-K1", "hedge com stop20: patrimonio apos crash US$ "
    "(extra=BTC US$)", btc_after + down_at_stop, btc_after)
down_held = down_at_stop * 1.50  # DOWN +50% no dia do crash
add("T78-K2", "hedge segurando: patrimonio apos crash US$ "
    "(extra=DOWN US$)", btc_after + down_held, down_held)

# L -- taxa de saida sobre o stop20 da alta (10 bps, grade)
add("T78-L1", "taxa resgate 10bps sobre saida stop20 US$ "
    "(extra=% posicao inicial)", down_at_stop * EXIT_FEE,
    down_at_stop * EXIT_FEE / TOTAL)

# self-checks
assert abs(run(down_index(PATHS["gap50"]), stop=0.20)[0]
           - 45_000.0) < 1e-9          # gap atravessa o stop
assert abs(run(down_index(PATHS["alta2"]))[0]
           - TOTAL * 0.98 ** 30) < 1e-6
assert run(down_index(PATHS["v_alta_queda"]), stop=0.20)[0] \
    < run(down_index(PATHS["v_alta_queda"]))[0]   # V: stop trava perda
assert run(down_index(PATHS["crash_recup"]), trail=0.20)[0] \
    > run(down_index(PATHS["crash_recup"]))[0]    # trailing salva
assert run(down_index(PATHS["queda2"]), tp=0.50)[0] \
    < run(down_index(PATHS["queda2"]))[0]         # TP capa a tendencia
assert abs(run(down_index(PATHS["lat2"]), stop=0.10)[1] - DAYS) == 0

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t78_regras_saida.csv")
with open(out, "w", newline="", encoding="utf-8") as fh:
    wr = csv.DictWriter(fh, fieldnames=["key", "descricao",
                                       "valor_usd", "extra"])
    wr.writeheader()
    wr.writerows(rows)
for r in rows:
    print(r["key"], r["descricao"], r["valor_usd"], r["extra"])
print("self-checks OK; salvo em", out)
