#!/usr/bin/env python3
"""Tese 68 — DOWN como colateral: o loop recursivo e a dívida em BTC.

Mintar DOWN, depositar num mercado de empréstimo, tomar BTC
emprestado contra ele e mintar mais DOWN transforma o -1x em
-1/(1-lambda)x sobre o capital próprio. O problema específico:
a dívida é em BTC e o colateral é inverso ao BTC, então numa alta
as DUAS pernas se movem contra o tomador ao mesmo tempo —
colateral cai por (1-r), dívida em USD sobe por (1+r). A razão
colateral/dívida cai por (1-r)/(1+r), o dobro da velocidade de
uma dívida em USD. Grades ilustrativas (LTV, limiar de liquidação,
juros, bônus) sem fonte; medir é M4. Sem deploy, sem dinheiro real.
"""
import csv
import os

E = 90_000.0          # capital próprio (1 BTC a US$ 90k)
LAM_LIQ = 0.85        # LTV de liquidação (grade)
FEE = 0.0010          # taxa mint/resgate 10 bps/lado (teto do desenho)
BORROW_APR = 0.05     # juros do empréstimo em BTC (grade)
BONUS = 0.05          # bônus do liquidante sobre a dívida (grade)

rows = []


def add(key, desc, valor, extra):
    rows.append({"key": key, "descricao": desc,
                 "valor_usd": f"{valor:.4f}", "extra": f"{extra:.4f}"})


def loop(lam):
    gross = E / (1 - lam)          # DOWN total após o loop
    debt = gross - E               # dívida em BTC, em USD na origem
    return gross, debt


def liq_rally_btc_debt(lam):
    # (1-r)/(1+r) = lam/LAM_LIQ
    q = lam / LAM_LIQ
    return (1 - q) / (1 + q)


def liq_rally_usd_debt(lam):
    return 1 - lam / LAM_LIQ


# A — o loop: exposição e custo de montar/desmontar
for i, lam in enumerate([0.50, 0.65, 0.75], 1):
    gross, debt = loop(lam)
    add(f"T68-A{i}", f"LTV {lam:.0%}: DOWN bruto US$ (extra=exposicao x)",
        gross, -1 / (1 - lam))
    add(f"T68-A{i}b", f"LTV {lam:.0%}: taxas mint+resgate do loop US$ (extra=divida)",
        2 * FEE * gross, debt)

# B — fronteira de liquidação: dívida BTC vs dívida USD
for i, lam in enumerate([0.50, 0.65, 0.75], 1):
    add(f"T68-B{i}", f"LTV {lam:.0%}: alta que liquida, divida BTC (extra=divida USD)",
        liq_rally_btc_debt(lam), liq_rally_usd_debt(lam))

# C — LTV máximo p/ sobreviver a altas de referência (dívida BTC)
for i, r in enumerate([0.50, 0.90], 1):
    lam_max = LAM_LIQ * (1 - r) / (1 + r)
    add(f"T68-C{i}", f"LTV max p/ sobreviver a +{r:.0%} (extra=exposicao x)",
        lam_max, -1 / (1 - lam_max))

# D — capital próprio nos estados de referência
for i, lam in enumerate([0.50, 0.75], 1):
    gross, debt = loop(lam)
    eq_crash = gross * 1.5 - debt * 0.5     # BTC -50%: DOWN +50%, dívida USD -50%
    add(f"T68-D{i}", f"LTV {lam:.0%}: capital apos BTC -50% US$ (extra=multiplo)",
        eq_crash, eq_crash / E)
    r = liq_rally_btc_debt(lam)
    eq_liq = gross * (1 - r) - debt * (1 + r)
    add(f"T68-D{i}b", f"LTV {lam:.0%}: capital na liquidacao US$ (extra=perda frac)",
        eq_liq, 1 - eq_liq / E)
    add(f"T68-D{i}c", f"LTV {lam:.0%}: bonus liquidante 5% da divida US$ (extra=capital restante)",
        BONUS * debt * (1 + r), eq_liq - BONUS * debt * (1 + r))

# E — arrasto dos juros sobre o capital próprio
for i, lam in enumerate([0.50, 0.65, 0.75], 1):
    _, debt = loop(lam)
    add(f"T68-E{i}", f"LTV {lam:.0%}: juros {BORROW_APR:.0%} aa sobre capital (extra=US$/ano)",
        BORROW_APR * debt / E, BORROW_APR * debt)

# F — cascata: liquidação de loopers resgata DOWN e o vault recompra
# cobertura (short 2x -> compra 2x o resgate; T66). Impacto linear
# eta/ADV nas grades da T66.
ETA, ADV, PHI = 0.10, 2_000_000_000.0, 0.30
for i, nav in enumerate([90_000_000.0, 900_000_000.0], 1):
    cover_buy = 2 * PHI * nav
    push = ETA * cover_buy / ADV
    add(f"T68-F{i}", f"NAV US$ {nav/1e6:.0f}mi, loopers {PHI:.0%}: empurrao no BTC (extra=compra cobertura)",
        push, cover_buy)

# G — dois dias de alta composta (rebalanceamento diário no meio):
# DOWN multiplica (1-r)^2, dívida USD multiplica (1+r)^2.
lam, r = 0.65, 0.10
gross, debt = loop(lam)
eq2 = gross * (1 - r) ** 2 - debt * (1 + r) ** 2
ltv2 = debt * (1 + r) ** 2 / (gross * (1 - r) ** 2)
add("T68-G1", "LTV 65%, 2 dias de +10%: capital US$ (extra=LTV resultante)",
    eq2, ltv2)

# --- self-checks ---
assert abs(loop(0.5)[0] - 180_000) < 1e-9
assert abs(liq_rally_btc_debt(0.75) - 0.0625) < 1e-12
assert abs(liq_rally_usd_debt(0.5) - (1 - 0.5 / 0.85)) < 1e-12
# na fronteira, LTV resultante = LAM_LIQ exatamente
for lam in (0.5, 0.65, 0.75):
    r = liq_rally_btc_debt(lam)
    assert abs(lam * (1 + r) / (1 - r) - LAM_LIQ) < 1e-12
# dívida BTC liquida sempre antes da dívida USD
for lam in (0.5, 0.65, 0.75):
    assert liq_rally_btc_debt(lam) < liq_rally_usd_debt(lam)
# capital zera depois da liquidação (buffer positivo)
for lam in (0.5, 0.65, 0.75):
    assert liq_rally_btc_debt(lam) < (1 - lam) / (1 + lam)

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t68_down_colateral_loop.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["key", "descricao", "valor_usd", "extra"])
    w.writeheader()
    w.writerows(rows)
for r_ in rows:
    print(f"{r_['key']:<8} {r_['descricao']:<62} {float(r_['valor_usd']):>14,.4f}  extra={float(r_['extra']):,.4f}")
print(f"\nSelf-checks OK. {len(rows)} linhas -> {out}")
