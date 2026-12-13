# Thesis T16 — Peer-to-peer hedge via DLC (Discreet Log Contract) instead of a perp

**Status:** radical thesis, local only. Not decided, not implemented, not
audited, no partnership, no return promised. All numbers below were
produced by `simulation/sim_t16_dlc.py` (run 2026-12-11, exit 0,
reference example OK); nothing is asserted without a simulation run
behind it, except where marked as a stated assumption.

**Resumo em PT-BR (5 linhas):**
A T16 troca o short na corretora de perpétuos por um contrato DLC com um provedor de hedge: o vault trava BTC real com o provedor numa multisig Taproot 2-de-2 no Bitcoin, e o oráculo liquida pelo preço no vencimento (7 dias). Some a liquidação de +50% que mata o desenho atual — o vault só morre a +100% na semana — e some a taxa de funding, mas entra um prêmio pago ao provedor (precedente do Satoshi Dollar: 1–8% ao ano, padrão 3%) e o ganho na queda fica limitado ao colateral travado. Na simulação, o DLC sobrevive ao dia de +50% que zera a perp, mas captura só ~75% do ganho do modelo num crash de 10 dias e custa ~6,6% do NAV ao ano com prêmio de 3%. O maior risco não é técnico: é não haver quem queira ser a contraparte.

## 1. The idea in three sentences

The vault stops renting its short from a perp venue and buys it
peer-to-peer: it locks real BTC with a hedge provider in a Taproot 2-of-2
DLC on Bitcoin L1, both sides pre-sign the payout transactions (CETs) for
every price outcome, and an oracle attestation at maturity (7 days) picks
the winner. There is no venue, no funding rate, no margin, no liquidation
by a keeper, no async order execution, no borrow fee and no price impact
on a central book. The cost moves from venue fees and funding to a premium
paid to the provider and to a capped upside: the vault can only ever
receive the BTC locked in the contract.

## 2. Mechanism

### 2.1 One DLC leg

Conventions (same as `simulation/simulate.py`): NAV0 = US$ 90,000,
DOWN0 = US$ 100, BTC P0 = US$ 90,000, supply 900 DOWN (1 BTC deposited).

- **Setup.** Vault locks V BTC, provider locks C_p BTC, total T = V + C_p,
  in a 2-of-2 Taproot address. Both sides pre-sign the CETs covering the
  price outcomes; the oracle attests the BTC price at maturity.
- **Payout.** The vault's BTC payout at price P is the BTC that buys the
  model NAV: `V_vault(P) = NAV(P) / P`, `NAV(P) = NAV_leg * (2 - P/P_ref)`,
  capped to `[0, T]`. Below the covered range the vault takes all T BTC
  (upside capped); above 2x P_ref it takes 0 (the model's own zero).
- **Covered range.** Set by the provider's collateral: the lowest price
  fully covered is `P_min = P_ref * 2 / (2 + C_p/V)`. With V = 1 BTC and
  C_p = 2 BTC, P_min = US$ 45,000 (-50%) and the top of the range is
  2x P_ref = US$ 180,000 -- exactly the model's zero, so the top cap
  costs nothing against the model.
- **Roll.** At maturity (7 days, the SATD tenor) the DLC settles, the vault
  re-locks its BTC with a (possibly new) provider at the new reference
  price, and the provider's collateral is re-sized to the same multiple
  of the vault's BTC. Premium and on-chain fees are paid out of the NAV
  at each roll.
- **Tenor.** Inside one leg the payoff is linear from the leg's reference
  price -- there is no daily re-anchoring. A 1-day tenor reproduces the
  daily model exactly (asserted in the simulation); a 7-day tenor
  compounds less on directional moves and decays less sideways (section 3).

### 2.2 Oracle

The DLC oracle is **not** the vault's Chainlink/Pyth feed. A DLC oracle
signs Schnorr attestations over a specific event outcome (price at a
time). The reusable precedent is the Satoshi Dollar spec
(`satoshi-dollar/DLC_ORACLE_SPEC.md`): a **5-of-7 FROST threshold oracle
set over a 1-hour TWAP**, 7-day maturity, +/-30% roll trigger, refund path
at maturity + 48h. T16 reuses that oracle set and its construction; the
payout function is the only new part (inverse instead of a dollar peg).

### 2.3 Who holds the vault's key

The EVM vault (Arbitrum) cannot hold a Bitcoin key, so the vault side of
the DLC needs an off-chain operator. This is a **liveness** dependency,
not a custody one: the funding output is 2-of-2, the CETs are pre-signed
at setup, and settlement needs only the oracle attestation -- the operator
cannot steal (neither side can spend alone) and a live DLC still settles
if the operator disappears. The operator is needed at setup (to sign the
funding tx and CETs) and for mutual early close. Mitigation: a threshold
operator set (e.g. 3-of-5 keepers with FROST) instead of one key.

### 2.4 Cross-chain reporting

DOWN is an ERC-20 on Arbitrum; the DLC lives on Bitcoin L1. The EVM
vault must learn the settlement outcome -- either the oracle set's
attestation is also delivered on-chain to the vault, or a watcher
committee submits the Bitcoin settlement proof (SPV). This is a new trust
layer the single-chain GMX design does not have, but it is the **same
shape of problem as the Hyperliquid bridge** (adversarial review M7):
the Hyperliquid-first design already crosses chains to reach its margin
account. T16 does not invent a new category of trust; it moves it.

### 2.5 Mint and redeem inside a leg

The vault's BTC is locked until maturity or mutual close, so a redemption
mid-leg cannot be paid from locked funds. Three ways, in order of
preference: (a) **weekly batching** -- mint/redeem settle at the roll,
which is the natural cadence of this design and converges with Tese 12;
(b) a **liquidity buffer** (e.g. 10% of NAV in unhedged BTC) serving
small redemptions instantly; (c) **mutual early close** with the
provider, who charges a spread (working assumption 25-100 bps of the
closed notional, not verified -- a parameter, not a quote). The +/-30%
roll trigger (SATD precedent) is a request for an early close, not a
guarantee: it is credible when the provider is winning (price rising --
they lock in their gain) and not credible when the provider is losing
(price falling -- they stall until maturity). The early-roll trigger is
one-sided, and the vault's crash upside is the side it fails to protect.

## 3. Numbers (verified by `simulation/sim_t16_dlc.py`)

### 3.1 Coverage vs provider collateral (vault locks 1 BTC)

| Provider C_p (BTC) | Total locked (BTC) | P_min (USD) | P_min move | Max redemption (BTC) |
|---|---|---|---|---|
| 1.0 | 2.00 | 60,000 | -33.3% | 2.00 |
| 2.0 | 3.00 | 45,000 | -50.0% | 3.00 |
| 3.0 | 4.00 | 36,000 | -60.0% | 4.00 |
| 4.0 | 5.00 | 30,000 | -66.7% | 5.00 |
| 6.44 | 7.44 | 21,327 | -76.3% | 7.44 |
| 8.0 | 9.00 | 18,000 | -80.0% | 9.00 |

Coverage is bought with the provider's locked capital, and the premium
scales with it (section 3.3). C_p = 2 BTC is the reference choice: it
covers a -50% week, which is also the largest daily BTC fall since 2014
(-37.2%, 12 Mar 2020) with room to spare.

### 3.2 Price paths: model vs DLC vs perp LIQ

Reference example reproduced exactly inside the range: -50% day ->
NAV US$ 135,000, DOWN US$ 150, redemption 3 BTC; +50% day -> NAV
US$ 45,000, DOWN US$ 50, redemption 0.3333 BTC; +100% day -> NAV 0.

| Path | Model NAV (daily, gross) | DLC (2x) | DLC (2.2x) | Perp LIQ |
|---|---|---|---|---|
| S1 -50% in 1 day | 135,000 | 135,000 | 135,000 | 135,000 |
| S2 +50% in 1 day | 45,000 | **45,000** | 45,000 | **0** |
| S3 sideways +-10%, 10d | 82,110 | 88,364 | 88,364 | 82,110 |
| S4 -10%/day x10 (to 31,381) | 233,437 | 164,137 | 174,068 | 233,437 |
| S5 +60%/day x2 | 14,400 | **0** | 0 | 0 |
| S6 +100% in 1 day | 0 | 0 | 0 | 0 |

Three readings:

1. **The +50% cliff is gone (S2).** The DLC survives the day that
   liquidates the perp design (adversarial review C1). The vault only
   dies at +100% inside one leg -- the model's own zero.
2. **The crash gain is smaller (S4).** DLC(2x) ends at US$ 164,137 vs
   the model US$ 233,437, from two separable effects: (a) the week-1 cap
   (price fell below US$ 45,000, so the vault kept only the 3 BTC locked)
   costs ~US$ 9,930 -- DLC(2.2x), which never caps, ends at US$ 174,068;
   (b) weekly re-anchoring compounds less than the daily model
   (US$ 174,068 vs US$ 233,437 -- the weekly leg captures ~75% of the
   daily model's crash gain).
3. **The weekly tenor is a trade-off, not a free win.** On the sideways
   path (S3) the same weekly tenor helps: DLC US$ 88,364 vs model
   US$ 82,110 -- fewer re-anchorings, less decay. On S5 (+60%/day x2)
   the weekly DLC dies while the daily model survives at US$ 14,400:
   the +100% death boundary now applies to the whole week, not to one
   day. The +/-30% early-roll trigger is the mitigation, and it depends
   on provider cooperation (section 2.5).

Tenor sensitivity (C_p = 2.2x, no premium, no fees):

| Path | Model | Tenor 1d | Tenor 3d | Tenor 7d |
|---|---|---|---|---|
| S3 sideways 10d | 82,110 | 82,110 | 86,757 | 88,364 |
| S4 crash 10d | 233,437 | 233,437 | 203,269 | 174,068 |

Tenor 1d reproduces the model exactly (asserted in the simulation).
Shorter tenors compound more on directional moves, decay more sideways,
and pay the roll cost more often.

### 3.3 Premium cost (annual drag, % of NAV)

Premium is charged on the provider's locked collateral (SATD precedent:
stability fee 1-8% APY, default 3%, on the locked amount --
`satoshi-dollar/DLC_ORACLE_SPEC.md`). Annual cost as % of NAV =
rate x C_p / V (V = 1 BTC). On-chain fees are a stated assumption:
US$ 10/roll (funding tx + settlement tx) x 52 = US$ 520/yr = 0.58%/yr
of a US$ 90,000 NAV. They are fixed in USD, so they bite harder on a
small vault -- the DLC has a minimum viable scale, and the vault should
run **one** DLC per roll for the whole vault, not one per depositor.

| Premium APY | C_p=2 | C_p=4 | C_p=6.44 | C_p=2 incl. on-chain |
|---|---|---|---|---|
| 1% | 2.00%/yr | 4.00%/yr | 6.44%/yr | 2.58%/yr |
| 3% (SATD default) | 6.00%/yr | 12.00%/yr | 19.32%/yr | **6.58%/yr** |
| 8% | 16.00%/yr | 32.00%/yr | 51.52%/yr | 16.58%/yr |

**Breakeven vs the out-of-box package.** Package section 10 net
(execution -1.55%/yr + funding +11.2%/yr at the 2026 run-rate) =
+9.65%/yr before decay. DLC net = -(rate x 2) - 0.58%. Breakeven
premium rate = **-5.11% APY** on collateral (negative: the provider
would have to PAY the vault 5.1%/yr for the DLC to match the package on
carry). At the 3% SATD-default premium the DLC costs -6.58%/yr. In a
negative-funding year (funding -5%/yr on notional, package net
-6.55%/yr) the DLC at 3% is a wash. **The DLC's case is not carry; it
is survival and regime-independence.** Its carry is ~-6.6%/yr in every
funding regime; the package's carry is -1.55% plus funding, which was
+11.2% in 2026 and can go negative.

### 3.4 Provider Monte Carlo (locks 2 BTC = US$ 180,000, 1 week)

BTC lognormal, annual vol 50%. The provider's payoff is a 2x leveraged
long (slope 4 in USD). 200,000 draws, seed 42.

| BTC drift | Mean return/wk | Median | P5 | P95 | P(loss > 50%) | P(cap binds, P < 45k) |
|---|---|---|---|---|---|---|
| -20%/yr | -0.75% | -1.20% | -22.71% | +22.80% | 0.0015% | 0.0000% |
| 0%/yr | -0.01% | -0.52% | -21.97% | +23.55% | 0.0020% | 0.0000% |
| +50%/yr | +1.93% | +1.41% | -20.26% | +25.73% | 0.0010% | 0.0000% |

Reading: with zero drift the provider expects ~0% -- the premium is
what pays them for the lock-up and the total-loss tail, not for the
expected payoff itself. With a +50%/yr drift they expect ~+1.9%/week,
which is why a bull takes the trade. A -50% week (cap binds) is a
~0.00% event at 50% vol -- the cap almost never binds in one week,
which is why C_p = 2 BTC is a reasonable reference choice. The
provider's weekly P5 is about -22%: they can lose a fifth of their
collateral in a bad week, which is what the premium must compensate.

### 3.5 Oracle stress (one attestation, C_p = 2 BTC)

| Case | Vault should get | Vault gets | Who loses |
|---|---|---|---|
| True 45k, oracle says 90k | 3.0000 BTC | 1.0000 BTC | Vault loses 2.0000 BTC (US$ 90,000) |
| True 90k, oracle says 45k | 1.0000 BTC | 3.0000 BTC | Provider loses 2.0000 BTC (US$ 180,000) |
| True 135k, oracle says 90k | 0.3333 BTC | 1.0000 BTC | Provider loses 0.6667 BTC (US$ 90,000) |
| True 90k, oracle says 135k | 1.0000 BTC | 0.3333 BTC | Vault loses 0.6667 BTC (US$ 60,000) |

A wrong attestation moves the full hedge gain from one side to the
other -- the oracle is a total-loss vector for whoever it rules against.
The 5-of-7 FROST threshold (SATD precedent) is the mitigation: no single
oracle can move the funds. If the oracle does not attest at all, the
refund path returns the funds (SATD: maturity + 48h) and the vault is
unhedged until a new DLC is set up -- no loss of funds, but a dead week.

### 3.6 Roll-failure stress (no provider at the day-7 roll)

Sideways path: NAV at day 7 = US$ 81,000 (0.8182 BTC). Hedged to day 10:
US$ 88,364. Unhedged to day 10 (BTC ends at 90k): US$ 73,636 -- gap
US$ 14,727. Crash path: NAV at day 7 (capped) = US$ 129,140 (3.0 BTC).
Hedged to day 10: US$ 164,137. Unhedged to day 10: US$ 94,143 -- the
unhedged vault LOSES US$ 34,997 exactly when the token should gain. A
failed roll leaves the vault long BTC (+1x) instead of inverse (-1x)
until a new provider is found, and the cost lands in the worst week to
be unhedged -- a crash week.

## 4. Comparison

| | Current design (wBTC + perp 2x) | Package section 10 (USDC + weekly maker) | T16 DLC (native BTC + provider) |
|---|---|---|---|
| Execution cost/yr | -48.2% (taker, daily) | -1.55% | ~-0.58% on-chain |
| Funding / premium | +11.2%/yr income (2026, regime-dependent) | +11.2%/yr income (2026, 1x) | -6.0%/yr premium (3% APY, C_p=2) |
| Net carry before decay | about -37%/yr | about +9.65%/yr | about -6.58%/yr |
| Liquidation boundary | ~+50% per period (C1) | ~+100% per period | +100% per leg (model zero) |
| Death on S5 (+60%/day x2) | Yes (day 1) | No (weekly leg, ~+100%) | Yes (no re-anchor inside the week) |
| Sideways decay, 10d | -8.77% (model) | -8.77% (same model) | -1.82% (DLC 88,364 vs 90,000) |
| Crash gain, S4 | +159.37% (model) | +159.37% (model) | +82.4% (DLC 164,137) |
| Collateral identity | wBTC (BitGo custody) | USDC (Circle, depeg risk) | **Native BTC, Taproot multisig** |
| Redemption | In wBTC, no swap | Buy wBTC at exit (swap cost) | In native BTC, no swap |
| Venue / counterparty | GMX/Hyperliquid | Hyperliquid | Hedge provider (OTC market) |
| Oracle | Chainlink (+Pyth TODO) | Same | DLC oracle set (5-of-7 FROST) |
| Async execution | Yes (GMX keeper) | ~1 block (Hyperliquid) | No (settles at maturity) |
| Mint/redeem | Anytime | Weekly batch (T12) | Weekly batch / buffer / early close |

The DLC is the only design that keeps the "backed by BTC" identity while
removing the +50% liquidation cliff: T11 buys the same cliff removal by
abandoning BTC collateral for USDC. The DLC pays for it with a fixed
~6.6%/yr premium and a capped, slower-compounding crash gain.

## 5. Honest limits

1. **Who is the counterparty, and at what premium?** This is the thesis's
   biggest unknown. There is no deep DLC provider market today. The
   premium is a parameter in the simulation (1-8% APY, SATD precedent),
   not a market quote. If providers are scarce, the premium is higher
   than 3%, or the roll fails (section 3.6).
2. **The premium is bounded below by the perp funding rate if providers
   hedge.** A provider who hedges their leveraged-long DLC exposure by
   shorting the perp pays funding there, so the premium they charge the
   vault must cover it. The DLC removes the vault's direct exposure to
   funding and liquidation, but if providers hedge on perps, the funding
   cost re-enters through the premium. The DLC only truly escapes the
   perp market if providers are natural (unhedged) longs.
3. **Capped upside and slower compounding.** The vault's crash gain is
   capped by the locked funds and compounds only at the roll (S4:
   US$ 164,137 vs model US$ 233,437). Deeper coverage costs a higher
   premium, so the cap is a price, not a bug -- but it is a price the
   holder pays exactly in the crash the token exists for.
4. **Oracle is a total-loss vector.** One wrong attestation moves up to
   2 BTC between the sides (section 3.5). The 5-of-7 threshold mitigates
   a single bad oracle, not a compromised set or a common-mode failure.
5. **The vault side needs an off-chain operator.** An EVM contract cannot
   hold a Bitcoin key. The operator is liveness, not custody (section
   2.3), but a single operator is a single point of failure for rolls --
   it needs a threshold set, which is new infrastructure.
6. **Cross-chain reporting.** The Arbitrum vault must learn the Bitcoin
   settlement. Same shape as the Hyperliquid bridge problem (M7), but
   still a new trust layer vs the single-chain GMX design.
7. **Scale.** On-chain fees are fixed per roll, so a small vault pays a
   high percentage (US$ 520/yr is 0.58% of US$ 90,000 but 5.8% of
   US$ 9,000). And a provider's absolute fee is small on a small vault
   (3% on US$ 180,000 = US$ 5,400/yr) -- possibly too small to attract a
   professional provider.
8. **CET discretization.** The outcome set is discretized (a 1% price
   step leaves up to ~0.5% of NAV of payout rounding, by arithmetic --
   not simulated). Small, but it is a real cost the model does not have.
9. **The S4 lesson from the sibling project.** The Satoshi Dollar
   adversarial review found its hedge provider ruinous by SATD's own
   data (-30% move costs the provider 60% of a vault's stake per roll).
   The designs differ (SATD has symmetric collateral and a dollar peg;
   T16 has asymmetric collateral and an inverse payoff), so the number
   does not transfer -- but the lesson does: **provider economics decide
   whether the market exists**, and they must be verified with a real
   provider, not assumed.
10. **S5 kills it anyway.** Two +60% days inside one week zero the DLC
    just like the perp LIQ. The weekly tenor moves the death boundary
    from +50%/day to +100%/week; it does not remove it. The +/-30%
    early-roll trigger only helps if the provider cooperates.

## 6. What it shares with Satoshi Dollar (reuse, not reinvention)

- DLC vault construction: Taproot 2-of-2, pre-signed CETs, refund path
  (`satoshi-dollar/DLC_ORACLE_SPEC.md` sections 2-3).
- Oracle set: 5-of-7 FROST threshold signatures over a 1-hour TWAP
  (same spec, section 1-2).
- Roll mechanics: 7-day maturity, +/-30% roll trigger, state machine
  (PROPOSED -> FUNDED -> ACTIVE -> SETTLING -> SETTLED / ROLLING).
- Premium precedent: stability fee 1-8% APY, default 3% (same spec).
- Prototype environment: the SATD Signet setup
  (`satoshi-dollar/prototype/`) is the place a T16 leg would first run.
- The difference is only the payout function: SATD pays the user
  `M / P1` BTC (a dollar peg); T16 pays the vault `NAV(P) / P` BTC (an
  inverse). Same machinery, opposite payoff.

## 7. What it would need from o responsável pelo projeto to advance

1. **Decide whether T16 competes with the section 10 package or replaces
   it.** T16 is an alternative to the package (USDC + weekly batch +
   Hyperliquid maker), not a complement: it buys the same liquidation
   fix with native BTC instead of USDC, at a fixed premium instead of
   funding income. The Phase 2 gate (package first, then Teses 1, 4, 7)
   should decide T16 alongside the package, not after it.
2. **Accept weekly mint/redeem batching as the natural cadence** (or fund
   a redemption buffer, or accept the early-close spread). The hedge only
   settles weekly; instant entry/exit is not free in this design.
3. **Set the premium budget:** what APY on the provider's collateral may
   the vault pay (the simulation uses the SATD range 1-8%, default 3%)?
   Above ~5% APY the DLC loses to the package even on a bad funding year.
4. **Authorize a Signet prototype of one DLC leg** (reuse the SATD
   prototype environment): one vault, one provider, one 7-day leg, no
   real money. The prototype must answer the two questions the
   simulation cannot: is there a provider at the SATD-default 3%, and
   does the roll actually happen on schedule?
5. **Decide whether the oracle set and the provider network are shared
   with Satoshi Dollar.** Sharing halves the infrastructure cost and
   doubles the failure correlation: a compromised oracle set would hit
   both projects at once.

## 8. Sources and reproduction

- `simulation/sim_t16_dlc.py` -- run: `python3 simulation/sim_t16_dlc.py`
  (exit 0, reference example OK, tenor-1d reproduces the model exactly).
  Results: `simulation/results_t16_dlc.csv`.
- `simulation/simulate.py` (scenarios 1-6, 20-22) and
  `RELATORIO_VIABILIDADE.md` sections 4-6 and 10 for the comparison
  numbers (perp -48.2%/yr, package -1.55%/yr, funding +11.2%/yr 2026).
- `ADVERSARIAL_REVIEW_2026-12-09.md` C1 (liquidation +50%), M2
  (funding 2026), M7 (no Hyperliquid adapter / bridge).
- `satoshi-dollar/DLC_ORACLE_SPEC.md` for the DLC machinery reused here
  (Taproot 2-of-2, 5-of-7 FROST oracle set, 1h TWAP, 7-day maturity,
  +/-30% roll trigger, refund maturity + 48h, stability fee 1-8% APY
  default 3%).
- BTC daily-move facts: largest daily gain since 2014 +25.2%
  (7 Dec 2017); largest daily fall -37.2% (12 Mar 2020) -- adversarial
  review, sources checked 2026-12-09.

*Local only. No GitHub upload, no deploy, no real money, no mainnet.
No return, audit or partnership is promised.*
