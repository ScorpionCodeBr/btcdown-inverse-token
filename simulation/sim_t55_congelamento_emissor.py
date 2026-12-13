#!/usr/bin/env python3
"""T55 — Issuer freeze of the collateral: the freeze migrates to the backing.

Question: README's comparison table says nobody can freeze DOWN
("Nobody, it's an ERC-20"). That is true of the DOWN token itself,
but the backing is an issued asset (wBTC in the current design,
USDC in the section-10 package). If the collateral issuer can
freeze/blacklist the vault address -- a power to VERIFY per asset
in M4, not asserted here for any specific contract -- the token
stays transferable while redemption pays nothing. The freeze does
not disappear; it migrates from the token to the backing.

Model (BTC flat, anchor balance; grades illustrative, no source):
  published NAV = 90,000, supply 900 DOWN at US$ 100.
  phi = frozen fraction of the vault's collateral balance.
  rho = eventual recovery of the frozen part (0 = never, 1 = full
        but delayed).
  liquid        = (1-phi) * NAV_pub
  equity_true   = (1-phi+rho*phi) * NAV_pub
  Address-level freeze is all-or-nothing per address, so phi=100%
  for a single-address vault; phi=50/25/10% means the balance is
  split across 2/4/10 addresses (or alpha legs, T45) and ONE is
  frozen. A correlated freeze of every address is phi=100% again.

Redemption race (redeem open at published price, paid from liquid):
  the first f <= 1-phi of supply redeems at 100 cents and exhausts
  the liquid part. Extraction vs pro-rata true equity:
      f * phi * (1-rho) * NAV_pub
  Those who stay hold only the frozen claim: price rho*phi/(phi)
  scaled -- at rho=0 they get zero however small phi was, as long
  as the race ran to exhaustion. This is T42's run with a purely
  LIQUIDITY cause: even at rho=1 (full recovery, only delayed)
  early redeemers take all the liquidity and stayers take all the
  delay.

Defences priced: pause both mint and redeem (no race, trapped);
pro-rata in-kind redemption (each redeemer gets (1-phi) liquid +
phi frozen claim -- extraction zero, needs a frozen-claim IOU);
mint open during the freeze (new liquid money buys in at the
published price and subsidises incumbents / funds the exit).

BTC-move rows are post-settlement balances with phi=100%: published
NAV moves with the -1x formula, liquid stays zero -- the gain in a
crash is as trapped as the principal.

Phi/rho grades have NO source in the repo; which collateral assets
actually expose an issuer freeze, and under what process, is M4
verification. Funding/settle/hedge drift during the freeze (T35)
and secondary discount (T40) are out. Stdlib only. Self-checks at
the end. Writes results_t55_congelamento_emissor.csv.
"""

import csv
import os

NAV0 = 90_000.0
SUPPLY = 900.0


def liquid(phi, nav=NAV0):
    return (1.0 - phi) * nav


def equity_true(phi, rho, nav=NAV0):
    return (1.0 - phi + rho * phi) * nav


def race_extraction(phi, rho, nav=NAV0):
    """Max extraction: race runs until liquid is exhausted,
    f = 1-phi of supply redeemed at published price."""
    f = 1.0 - phi
    return f * phi * (1.0 - rho) * nav


def stayer_price(phi, rho, nav=NAV0):
    """DOWN price of those who stay after the race exhausts liquid:
    only the frozen claim (recovery rho) over the remaining supply."""
    if phi <= 0.0 or phi >= 1.0:
        # no freeze, or nobody could redeem: everyone holds the claim
        return equity_true(phi, rho, nav) / SUPPLY
    remaining_supply = SUPPLY * phi
    return rho * phi * nav / remaining_supply


def mint_transfer(phi, rho, mint_usd=0.10 * NAV0):
    """Mint during freeze at published price (US$ 100): new money's
    loss vs its pro-rata share of true equity after the mint."""
    new_down = mint_usd / (NAV0 / SUPPLY)
    true_after = equity_true(phi, rho) + mint_usd
    price_after = true_after / (SUPPLY + new_down)
    return mint_usd - new_down * price_after


def row(key, caso, phi, rho, nav=NAV0, extracao=0.0, fica=None):
    return {
        "key": key,
        "caso": caso,
        "phi_congelado_pct": round(100.0 * phi, 2),
        "recuperacao_pct": round(100.0 * rho, 2),
        "nav_publicado_usd": round(nav, 2),
        "liquido_usd": round(liquid(phi, nav), 2),
        "equity_real_usd": round(equity_true(phi, rho, nav), 2),
        "preco_real_down_usd": round(equity_true(phi, rho, nav) / SUPPLY, 4),
        "max_resgate_liquido_pct_supply": round(100.0 * (1.0 - phi), 2),
        "extracao_corrida_usd": round(extracao, 2),
        "preco_quem_fica_usd": round(fica if fica is not None
                                     else stayer_price(phi, rho, nav), 4),
    }


def main():
    rows = [
        row("T55-A", "sem congelamento", 0.0, 1.0),
        row("T55-B", "phi=100% rho=0 (1 endereco)", 1.0, 0.0),
        row("T55-C", "phi=100% rho=100% (so atraso)", 1.0, 1.0),
        row("T55-D", "phi=50% rho=0 corrida max", 0.50, 0.0,
            extracao=race_extraction(0.50, 0.0)),
        row("T55-E", "phi=25% rho=0 corrida max", 0.25, 0.0,
            extracao=race_extraction(0.25, 0.0)),
        row("T55-F", "phi=10% rho=0 corrida max", 0.10, 0.0,
            extracao=race_extraction(0.10, 0.0)),
        row("T55-G", "phi=50% rho=50% corrida max", 0.50, 0.50,
            extracao=race_extraction(0.50, 0.50)),
        row("T55-H", "phi=50% rho=100% corrida (liquidez)", 0.50, 1.0,
            extracao=race_extraction(0.50, 1.0)),
        row("T55-I", "mint 10% phi=50% rho=0", 0.50, 0.0,
            extracao=-mint_transfer(0.50, 0.0), fica=54_000.0/990.0),
        row("T55-J", "pro-rata in-kind phi=50% rho=0", 0.50, 0.0,
            extracao=0.0, fica=50.0),
        row("T55-K", "pausa total phi=50% rho=0", 0.50, 0.0,
            extracao=0.0, fica=50.0),
        row("T55-L", "phi=100% BTC -50% pos-settle", 1.0, 0.0,
            nav=135_000.0),
        row("T55-M", "phi=100% BTC +50% pos-settle", 1.0, 0.0,
            nav=45_000.0),
    ]
    by = {r["key"]: r for r in rows}

    # --- self-checks ---
    # Reference untouched without a freeze
    assert by["T55-A"]["liquido_usd"] == 90_000.0
    assert by["T55-A"]["preco_real_down_usd"] == 100.0
    # Single address frozen, no recovery: published 90k, liquid 0
    assert by["T55-B"]["nav_publicado_usd"] == 90_000.0
    assert by["T55-B"]["liquido_usd"] == 0.0
    assert by["T55-B"]["equity_real_usd"] == 0.0
    assert by["T55-B"]["max_resgate_liquido_pct_supply"] == 0.0
    # Full recovery is pure delay: equity whole, liquidity zero
    assert by["T55-C"]["equity_real_usd"] == 90_000.0
    assert by["T55-C"]["liquido_usd"] == 0.0
    # Race: phi=50% rho=0 -> first half takes 45k, extraction 22.5k,
    # stayers zero. phi=25% -> 16,875; phi=10% -> 8,100, stayers
    # still zero (race exhausts liquid however small phi is)
    assert by["T55-D"]["extracao_corrida_usd"] == 22_500.0
    assert by["T55-D"]["preco_quem_fica_usd"] == 0.0
    assert by["T55-E"]["extracao_corrida_usd"] == 16_875.0
    assert by["T55-F"]["extracao_corrida_usd"] == 8_100.0
    assert by["T55-F"]["preco_quem_fica_usd"] == 0.0
    assert by["T55-F"]["max_resgate_liquido_pct_supply"] == 90.0
    # Half recovery halves the extraction; stayers keep US$ 50
    assert by["T55-G"]["extracao_corrida_usd"] == 11_250.0
    assert by["T55-G"]["preco_quem_fica_usd"] == 50.0
    # Full recovery: zero value extraction, all the delay on stayers
    assert by["T55-H"]["extracao_corrida_usd"] == 0.0
    assert by["T55-H"]["preco_quem_fica_usd"] == 100.0
    # Mint 9k at published during phi=50% rho=0: buys 90 DOWN worth
    # 90 * 54,000/990 = 4,909.09 true; transfer 4,090.91 to incumbents
    assert abs(by["T55-I"]["extracao_corrida_usd"] + 4_090.91) < 0.01
    # Defences: pro-rata in-kind and full pause both zero the race
    assert by["T55-J"]["extracao_corrida_usd"] == 0.0
    assert by["T55-K"]["extracao_corrida_usd"] == 0.0
    # BTC moves do not unfreeze: crash gain trapped, rally trapped
    assert by["T55-L"]["nav_publicado_usd"] == 135_000.0
    assert by["T55-L"]["liquido_usd"] == 0.0
    assert by["T55-M"]["nav_publicado_usd"] == 45_000.0
    assert by["T55-M"]["liquido_usd"] == 0.0
    # Splitting caps phi only if the freeze is uncorrelated:
    # extraction falls with phi but never reaches zero above phi=0
    assert (by["T55-D"]["extracao_corrida_usd"]
            > by["T55-E"]["extracao_corrida_usd"]
            > by["T55-F"]["extracao_corrida_usd"] > 0.0)

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "results_t55_congelamento_emissor.csv")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("T55 issuer freeze of collateral (freeze migrates to backing)")
    for r in rows:
        print(f"{r['key']} {r['caso']:<36} pub US$ "
              f"{r['nav_publicado_usd']:>10,.2f}  liq US$ "
              f"{r['liquido_usd']:>10,.2f}  real US$ "
              f"{r['equity_real_usd']:>10,.2f}  corrida US$ "
              f"{r['extracao_corrida_usd']:>9,.2f}  fica US$ "
              f"{r['preco_quem_fica_usd']:>7,.2f}")
    print("Self-checks: OK")


if __name__ == "__main__":
    main()
