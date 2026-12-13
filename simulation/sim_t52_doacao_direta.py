#!/usr/bin/env python3
"""T52 — Direct wBTC transfer ("donation") to the vault.

Question: every ERC-4626-style vault fears the first-depositor
inflation/donation attack, and every user can fat-finger a plain
ERC-20 transfer to the vault address expecting a mint. What does a
direct wBTC transfer (no deposit() call) actually do here?

The vault's NAV is NOT balance-based while the short is open:
currentNavUsd() = storedNavUsd * (2*P0 - P)/P0, and deposit/redeem
price off storedNavUsd/supply. The wBTC balance only enters the NAV
when the short is closed (emergencyCloseAndPause) or in the
full-redemption sweep to the insurance fund. This script prices
that accounting exactly (fees 0.10% mint/redeem, BTC US$ 90,000)
against the balance-based counterfactual.

Stdlib only. Self-checks at the end. Writes
results_t52_doacao_direta.csv next to this file.
"""

import csv
import os

P = 90_000.0          # BTC price, USD
FEE = 0.001           # mint/redeem fee, 10 bps (contract default)
INIT_PRICE = 100.0    # INITIAL_DOWN_PRICE_USD


class Vault:
    """Stored-NAV accounting, mirroring BTCDownVault.sol at flat P."""

    def __init__(self):
        self.stored_nav = 0.0     # USD
        self.supply = 0.0         # DOWN
        self.balance = 0.0        # wBTC held
        self.insurance = 0.0      # wBTC bookkeeping
        self.short_open = True

    def nav(self):
        if self.supply == 0:
            return self.stored_nav
        if not self.short_open:
            return max(self.balance - self.insurance, 0.0) * P
        return self.stored_nav  # flat price: (2*P0-P)/P0 == 1

    def price(self):
        if self.supply == 0:
            return INIT_PRICE
        return self.nav() / self.supply

    def deposit(self, btc):
        gross = btc * P / self.price()
        minted = gross * (1 - FEE)
        self.balance += btc
        self.stored_nav = self.nav() + btc * P if not self.short_open \
            else self.stored_nav + btc * P
        self.supply += minted
        return minted

    def redeem(self, down):
        usd = down * self.price()
        gross_btc = usd / P
        out = gross_btc * (1 - FEE)
        fee_btc = gross_btc * FEE
        self.supply -= down
        self.stored_nav -= (usd - fee_btc * P)
        self.balance -= out
        if self.supply == 0:
            leftover = max(self.balance - self.insurance, 0.0)
            self.insurance += leftover
            self.stored_nav = 0.0
        return out

    def donate(self, btc):
        """Plain ERC-20 transfer: balance up, nothing else moves."""
        self.balance += btc


def row(key, cenario, doacao, preco, down_novo, doador_rec,
        holders_rec, seguro, doador_liq):
    return {
        "key": key, "cenario": cenario,
        "doacao_btc": f"{doacao:.4f}",
        "preco_down_usd": f"{preco:.2f}",
        "down_novo_deposito": f"{down_novo:.4f}",
        "doador_recupera_btc": f"{doador_rec:.4f}",
        "holders_recuperam_btc": f"{holders_rec:.4f}",
        "seguro_final_btc": f"{seguro:.4f}",
        "doador_liquido_btc": f"{doador_liq:.4f}",
    }


rows = []

# --- A: inflation attack, short open (stored-NAV accounting) -------
# Attacker deposits 0.001 BTC, donates 10 BTC directly, victim
# deposits 1 BTC, both redeem everything.
v = Vault()
atk_down = v.deposit(0.001)
v.donate(10.0)
preco_a = v.price()
vic_down = v.deposit(1.0)
atk_rec = v.redeem(atk_down)
vic_rec = v.redeem(vic_down)
rows.append(row("T52-A", "Ataque inflacao (short aberto)", 10.0, preco_a,
                vic_down, atk_rec, vic_rec, v.insurance,
                atk_rec - 0.001 - 10.0))

# --- B: same attack, balance-based NAV counterfactual (ERC-4626) --
# price = balance*P/supply; donation inflates the share price.
supply = atk_down
balance = 0.001 + 10.0
preco_b = balance * P / supply
vic_down_b = (1.0 * P / preco_b) * (1 - FEE)
balance += 1.0
supply += vic_down_b
atk_rec_b = (atk_down / supply) * balance * (1 - FEE)
balance -= atk_rec_b
vic_rec_b = balance * (1 - FEE)  # victim redeems the rest, fee stays
rows.append(row("T52-B", "Ataque inflacao (NAV por saldo, contrafactual)",
                10.0, preco_b, vic_down_b, atk_rec_b, vic_rec_b,
                balance - vic_rec_b, atk_rec_b - 0.001 - 10.0))

# --- C: fat-finger transfer during normal operation ----------------
v = Vault()
holder_down = v.deposit(1.0)
preco_antes = v.price()
v.donate(1.0)                      # third party meant to mint
preco_c = v.price()
holder_rec = v.redeem(holder_down)
rows.append(row("T52-C", "Transferencia enganada (operacao normal)",
                1.0, preco_c, 0.0, 0.0, holder_rec, v.insurance, -1.0))

# --- D: donation before the first deposit --------------------------
v = Vault()
v.donate(1.0)
down_d = v.deposit(1.0)
rec_d = v.redeem(down_d)
rows.append(row("T52-D", "Doacao antes do 1o deposito", 1.0, INIT_PRICE,
                down_d, 0.0, rec_d, v.insurance, -1.0))

# --- E: donation after emergencyClose (short closed) ---------------
# NAV switches to balance-based: the donation DOES inflate the price
# and is captured pro-rata by whoever holds DOWN at that moment.
v = Vault()
holder_down = v.deposit(1.0)
v.short_open = False               # emergencyCloseAndPause + unpause
preco_antes_e = v.price()
v.donate(1.0)
preco_e = v.price()
novo_down = v.deposit(1.0)         # new depositor buys at inflated price
holder_rec_e = v.redeem(holder_down)
novo_rec_e = v.redeem(novo_down)
rows.append(row("T52-E", "Doacao pos-emergencyClose (short fechado)",
                1.0, preco_e, novo_down, 0.0,
                holder_rec_e + novo_rec_e, v.insurance, -1.0))

# --- F: donation to a terminal vault (NAV zero) --------------------
# BTC +100%: NAV 0, redeem reverts (zero output), deposit reverts
# NavZero. Short loss = 2x NAV0 = US$ 180k = 1 BTC at US$ 180k,
# withdrawn from the total balance (donation included), capped at it.
# After _settle, insurance bookkeeping = remaining balance, so the
# owner CAN return the donation via withdrawInsurance — discretionary.
balance_f = 1.0 + 1.0              # collateral + donation
perda_btc = 180_000.0 / 180_000.0  # 1.0 BTC
seguro_f = balance_f - min(perda_btc, balance_f)
rows.append(row("T52-F", "Doacao a vault terminal (NAV zero)",
                1.0, 0.0, 0.0, 0.0, 0.0, seguro_f, -1.0))

# --- G: donation as involuntary buffer in a +150% jump ------------
# NAV zeroes either way (holders get 0); short loss US$ 270k =
# 1.2 BTC at US$ 225k. Without donation the balance (1 BTC) does not
# cover it — 0.2 BTC shortfall falls on venue/insurance. With a
# 1 BTC donation the balance covers it and 0.8 BTC remains.
perda_g = 270_000.0 / 225_000.0    # 1.2 BTC
seguro_g = 2.0 - min(perda_g, 2.0)
shortfall_sem = perda_g - 1.0
rows.append(row("T52-G", "Doacao como buffer involuntario (+150%)",
                1.0, 0.0, 0.0, 0.0, 0.0, seguro_g, -1.0))

# --- H: sensitivity — donation size vs victim mint (short open) ----
for i, d in enumerate([0.1, 1.0, 10.0, 100.0]):
    v = Vault()
    a = v.deposit(0.001)
    v.donate(d)
    preco_h = v.price()
    vic = v.deposit(1.0)
    rows.append(row(f"T52-H{i+1}", f"Sensibilidade doacao {d:g} BTC",
                    d, preco_h, vic, 0.0, 0.0, 0.0, -d))

# --- self-checks ----------------------------------------------------
a = rows[0]
assert abs(preco_a - 100.10) < 0.01, preco_a          # price unmoved
assert abs(vic_down - 898.20) < 0.05, vic_down       # victim mints normal
assert float(a["doador_liquido_btc"]) < -9.99         # attacker loses ~10
assert abs(float(a["seguro_final_btc"]) - 10.002) < 0.01
b = rows[1]
# Even balance-based, 18-decimal DOWN kills the rounding leg: the
# attacker only loses the fees and the victim captures a pro-rata
# share of the donation. Stored-NAV changes WHO captures it
# (insurance, not holders), not whether the attack pays.
assert -0.02 < float(b["doador_liquido_btc"]) < 0, b
assert float(b["holders_recuperam_btc"]) > 1.0, b
assert preco_c == preco_antes                          # fat-finger: no move
assert abs(preco_e - 200.20) < 0.01, preco_e          # closed short: doubles
assert abs(novo_down - 449.10) < 0.05, novo_down      # half the DOWN
assert abs(seguro_f - 1.0) < 1e-9
assert abs(seguro_g - 0.8) < 1e-9 and abs(shortfall_sem - 0.2) < 1e-9
# conservation at flat price (A): in = out + insurance
total_in = 0.001 + 10.0 + 1.0
total_out = atk_rec + vic_rec + float(a["seguro_final_btc"])
assert abs(total_in - total_out) < 1e-6, (total_in, total_out)
print("self-checks OK")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "results_t52_doacao_direta.csv")
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

for r in rows:
    print(r["key"], r["cenario"], "| preco DOWN", r["preco_down_usd"],
          "| novo DOWN", r["down_novo_deposito"],
          "| doador liq", r["doador_liquido_btc"],
          "| seguro", r["seguro_final_btc"])
print("saved", out)
