# BTCDOWN Inverse (DOWN) — Whitepaper

**Version:** 0.2 (adopted design in §0; §§1–11 are the superseded legacy MVP, kept as labelled history)
**Date:** 7 December 2026; §0 added 15 December 2026
**Suggested network:** Arbitrum
**Status:** not audited, no mainnet deploy, no audit and no
partnership. Not investment advice and promises no return.

## 0. Adopted design (2026-12-15) — this is the current design

The project owner adopted the credible package on 2026-12-15. DOWN is an
ERC-20 with elastic supply targeting -1x BTC per weekly epoch, judged by
net-of-cost profit while BTC falls:

- **USDC collateral** (not wBTC). A depeg therefore hits the collateral
  itself; new deposits pause while the stablecoin trades below
  q = 0.98 (council-adopted — docs/OWNER_DECISIONS.md).
- **1x perpetual short** of the NAV (unleveraged -1x; the model's NAV
  zero is +100% within an epoch, but a real perp liquidates sooner:
  about +81% emulated with the 10% cash buffer and no top-up,
  docs/CALIBRATION.md). Per epoch,
  `NAV(P) = NAV0 * (2 - P/P0)`, `DOWN price = NAV / supply`; a pure `1/P`
  price is impossible to back with finite collateral and is not promised.
- **Weekly batching** of deposits/redemptions at the epoch price, lazy
  settlement (NAV carries unrealized PnL and accrued funding; only the
  delta trades), maker execution triggered by deviation, and notional
  reconciliation against the venue's actual position (emulated venue in
  v1.0; real venue/audit/testnet/mainnet are post-v1.0 limits).
- **Redemption** pays the stablecoin by default, with an opt-in exit swap
  to BTC; mint/redemption fees 0.05%–0.10%, oracle pause above 1%
  divergence, insurance fund fed by 25% of fees (council-adopted).
- **Intelligence (council-adopted stop-only thresholds):** full 1x
  through a fall (no take-profit cut), stop/reduction on a rising
  reversal, quiet in sideways markets, measured against pure weekly
  -1x including whipsaw and funding (docs/INTELLIGENCE.md,
  docs/OWNER_DECISIONS.md). **Opt-in and off by default, never a
  routine deploy step:** replayed on real 2020-2026 history
  (2026-12-17, docs/REAL_HISTORY.md) the pure design finished net
  positive in every 26-week window where BTC fell at least 20%
  (median +44.7%, worst +2.6%), while stop-only's worst fall window
  lost 18.9% and the 2021-05..07 crash paid +6.4% instead of +56.7%
  pure. Sideways the pure design bled a median -11.5% per 26 weeks
  and full-history buy-and-hold was -97.7%: a tactical fall
  instrument, never savings. Enabling is an explicit owner act over
  the live hedge; disabling restores pure weekly -1x. Cranks are
  unpaid, so stops and the deviation defence fire only if someone
  cranks.

Everything in §§1–11 below describes the **legacy** BTC-collateral / 2x /
daily design. It is superseded as a product design and kept only as
labelled history and measured comparison — never as the current design.

## 1. Summary (legacy design — superseded, see §0)

BTCDOWN Inverse is an ERC-20 token called DOWN that bets on bitcoin
falling: it rises when BTC falls and falls when BTC rises, targeting -1x
the daily return of BTC. DOWN is backed by bitcoin — the user deposits
wBTC into a vault and receives DOWN, and redemption is always in BTC: burn
DOWN and receive NAV divided by the BTC price. Only 8-decimal collateral is
accepted: the vault's constructor reverts `WrongDecimals` on any collateral
token or oracle with other decimals, so tBTC — with 18 decimals — cannot be
plugged in directly and needs an 8-decimal wrapper first.

The initial reference price is US$ 100 per DOWN when BTC is at
US$ 90,000. The supply is elastic: DOWN is only minted on deposit and only
burned on redemption.

**Disclaimer: we believe in the power of bitcoin. The idea behind BTCDOWN is not
to root for bitcoin to fall — it is to use the window of a fall to build
cash and buy bitcoin on the dip, as soon as a rise is perceived. In
other words: we use the falls to increase our bitcoin stock. Redemption of
DOWN is always in BTC, so the gain from the fall comes back in bitcoin.**

## 2. Problem

Anyone who believes bitcoin will fall has few simple ways to bet on
that inside the crypto world. Opening a short on a perp requires an account, margin,
liquidation management and funding payments. Leveraged inverse tokens
existed on centralized exchanges — Binance's BTCDOWN, for example,
was delisted on 28 February 2024 — and there is no native cryptocurrency
inversely proportional to bitcoin: no altcoin has a reliable -1 correlation
with BTC, and stablecoins don't gain from a fall, they just sit still.
DOWN tries to be that bet, transparently and on-chain:
a token any wallet can hold, with verifiable backing and price.

## 3. The backing paradox

Holding idle BTC in a vault generates no dollar gain when BTC falls,
because the backing has fallen too. A token 100% backed by idle BTC can only
replicate BTC, never invert it. For the token to gain in dollars from a fall,
the backing needs to be used as margin to open a short.

That is why the DOWN vault doesn't hold BTC idle: it uses the BTC as
collateral to hold a perpetual short position. The backing is still
BTC — redemption is in BTC and the reserves are auditable on-chain — but the
value of the token comes from the combination of the collateral and the short.

## 4. Mathematical model

The BTC collateral is already a 1x long position. For the net to be -1x, the
vault holds a short of 2x the NAV:

```
net = +1 (collateral long) - 2 (short) = -1
```

Generalisation: for an inverse target of -Lx, the required short is
(1 + L) times the NAV. For -1x, 2x the NAV. For -2x, 3x the NAV. This project
implements only -1x.

Between rebalances, with P0 equal to the period's reference price,
NAV0 equal to the NAV at the start of the period and P equal to the current price:

```
NAV(P) = NAV0 * (2 - P / P0)
DOWN_price = NAV / supply
redemption_in_BTC = NAV / P
```

The formula comes from the vault's dollar accounting: NAV is the value of the BTC in the vault
plus the short's profit. With 1 BTC of collateral and a short of 2 BTC,
NAV = P + 2*(P0 - P) = 2*P0 - P. At the example's scale, NAV0 = P0, so
NAV(P) = NAV0 * (2 - P/P0).

If P reaches 2*P0 in a single period, the NAV goes to zero. That is the limit of the linear
model — see section 9. But it is the model's limit, not the liquidation: on a real perp the
short is liquidated at about +50% in one period, because the margin is in dollars (USDC) on
both GMX v2 and Hyperliquid — a 2x short loses the whole margin at +50% — so the vault is
already terminal long before +100%, and the +100% row of the table in section 5 is unreachable
in practice (simulation scenarios 20–22: the +50% day ends at a LIQ NAV of zero, the +60%-a-day
path liquidates on day 1, and a +45% day survives just below the boundary). Once the NAV hits zero, the vault is terminal: new
deposits revert with an explicit error (`NavZero`) and DOWN never becomes worth
anything again. There is no "revival" with new money — accepting a deposit
after zero would make the old DOWN, which is worth zero, worth something again
at the new depositor's expense. Only a new vault restarts the token.

## 5. Numerical example

Initial deposit: 1 BTC at US$ 90,000, minting 900 DOWN at US$ 100 each.
Initial NAV: US$ 90,000. Fees zeroed in this example; with the standard 0.10%
fee the values would be slightly lower.

| BTC | NAV | DOWN | Redemption of 900 DOWN |
|---|---|---|---|
| US$ 90,000 (start) | US$ 90,000 | US$ 100 | 1 BTC |
| US$ 45,000 (-50%) | US$ 135,000 | US$ 150 | 3 BTC |
| US$ 135,000 (+50%) | US$ 45,000 | US$ 50 | 0.33 BTC |
| US$ 180,000 (+100% in a single period) | US$ 0 | US$ 0 | 0 BTC |

In the 50% fall, DOWN gains 50% in dollars and the redemption triples in BTC,
because the token is worth more in dollars and BTC is worth less. In the 50% rise, the
process is the mirror image in reverse — in the model. On a real perp the +50% row is the
model's number only: that day's rise liquidates the short (the margin is in USDC, so the 2x
short loses the whole margin at +50%) and the LIQ NAV is zero, not US$ 45,000; the +100% row
is unreachable in practice, because the vault is already terminal at +50% (simulation
scenarios 20–22).

## 6. Mint and redemption

**Mint (deposit).** The user approves wBTC and calls `deposit(amount)`. The vault
settles the PnL up to the current price, calculates the USD value of the deposit, mints
DOWN at the current price less the mint fee and adds the value to the NAV. Then,
it readjusts the short to 2x the NAV.

**Redemption (redeem).** The user calls `redeem(downAmount)`. The vault settles
the PnL, calculates the USD value, converts it to wBTC at the current price less the
redemption fee of 0.10%, burns the DOWN, transfers the wBTC and readjusts the short to 2x
the remaining NAV.

**Total redemption.** If redemption zeroes the supply, the remaining NAV is only accumulated
redemption fee (and rounding dust) with no holders — for
example, US$ 135 after redeeming everything with a 0.10% fee. That value is swept
to the insurance fund and the short is closed, so the next depositor
doesn't capture the old holders' fees for free by minting at a fixed US$ 100
(without the sweep, the new cycle's price/DOWN would go to US$ 100.40 with no
market move) and so no short is left open with no holders.
The new cycle starts clean, at US$ 100 per DOWN.

Settlement before each mint and redemption is essential: without it, a deposit
made after the price moved would be added to the old NAV on the wrong basis
and the NAV would be distorted. After settlement, the factor (2 - P/P0) is 1,
so adding or subtracting the USD value is exact. The live NAV is also
captured before the burn in a total redemption, because after burning everything
the supply is zero. Settlement includes `settlePnl`: the short's profit or loss
is settled in wBTC with the vault, so the vault's wBTC balance
tracks the NAV and redemption can be paid — without it, redeeming 900
DOWN after a 50% fall would ask for 3 BTC with only 1 BTC deposited in the vault
(see `docs/ARCHITECTURE.md`). Settlement also includes `settleFunding`:
accrued funding enters the NAV before calculating the mint or
redemption price — without it, whoever enters or exits transfers value with the old
holders (e.g.: with US$ 9,000 of funding receivable and NAV of US$ 135,000,
a deposit of 1 BTC would mint 300 DOWN at US$ 150 instead of 281.25 DOWN
at US$ 160, capturing US$ 2,250 of other people's funding).

## 7. Rebalancing

Rebalancing realizes the period's PnL, resets P0 to the current price
and readjusts the short to 2x the NAV. Cadence: 1x a day, or hourly in
high volatility. It also settles the perp's pending funding in wBTC
(`settleFunding`) and adds the realized value to the NAV; the pending amount zeroes on
settlement, so the same funding is not counted twice. Adding
funding to the NAV without settling it in wBTC would leave the NAV unbacked — the
redemption would ask for more BTC than the vault has — and the funding would be added
again at every rebalance, because nothing would mark it as consumed. The
funding is settled on every vault operation (deposit, redeem,
rebalance and emergency close), not just on rebalance —
the mint and redemption price needs to include the accrued funding (see §6).

With no holders (supply zero), realized funding doesn't go to the NAV: the
redemption settles the funding before paying, so orphan funding only arises
if it accrues after total redemption (short closed, no new holders)
— in that case the next rebalance or emergency close sends it
to the insurance fund (received funding comes in as wBTC; paid funding comes out of the fund,
limited to its balance), like the orphan fees from total redemption. Without this
rule, adding the funding to `storedNavUsd` with no holders would create orphan NAV and
the next depositor would capture that value for free by minting at a fixed US$ 100
(e.g.: funding of US$ 9,000 with BTC at US$ 45k would leave the new cycle's price/DOWN
at US$ 120, not US$ 100).

Rebalancing prevents an accumulated rise in BTC from zeroing the vault all at once,
but it charges volatility decay: DOWN's return is -1x per day,
not -1x over the whole period. Simulation (`python3 simulation/simulate.py`):

- **Sideways volatile BTC for 10 days** (swinging +10% and -9.09%, ending
  at US$ 90,000, a 0% change): the NAV falls 8.77%, DOWN goes from US$ 100
  to US$ 91.23 and redemption to 0.9123 BTC. Each 2-day cycle
  multiplies the NAV by 0.9818.
- **Prolonged fall** (BTC -10% a day for 10 days, to US$ 31,381.06,
  -65.13%): the NAV rises 159.37% to US$ 233,436.82, DOWN goes to US$ 259.37
  and redemption to 7.4388 BTC.
- **Prolonged rise** (BTC +60% a day for 2 days, to US$ 230,400,
  +156%): the NAV falls 84% to US$ 14,400, DOWN goes to US$ 16 and redemption
  to 0.0625 BTC. Without rebalancing the NAV would have zeroed; with it, it doesn't zero
  in the gross model, but the loss is large — and on a real perp the +60% day 1 already
  crosses the +50% liquidation boundary, so the short is liquidated and the LIQ NAV is
  zero from day 1 (simulation scenario 21): the real loss is −100% on day 1, not −84%
  over 2 days.

## 8. Oracle, fees and funding

**Oracle.** Two BTC/USD price sources: primary Chainlink and secondary
Pyth in production. The vault rejects a price older than 1 hour from either
source — and a timestamp in the future is also treated as stale, so
the check doesn't underflow and panic instead of reverting `StalePrice` —
and reverts (`PriceDivergence`) if the sources diverge by more than
1% — the limit is strict, a divergence of exactly 1% is accepted. Rejection
is fail-closed: while they diverge, every operation and every price read
reverts, the equivalent of a pause, and it recovers on its own when the sources
agree again, with no owner action. The price used is always the primary
source's. The Chainlink adapter also rejects an incomplete round
(`answeredInRound < roundId`, reverting `IncompleteRound`): an answer not
computed in the latest round is not trusted as the current price. In
production the oracle is never a manually set price; the
`MockOracle` exists only for tests (in the tests, two instances of the mock
play the role of the two sources).

**L2 sequencer.** On Arbitrum the price feed stops updating while the
sequencer is down, but its last price stays "fresh" for up to 1 hour — so
the vault could mint and redeem at a stale price during an outage. The
`ChainlinkOracle` adapter also reads the Chainlink L2 Sequencer Uptime Feed
and reverts (`SequencerDown`) while the sequencer is down, and for 1 hour
after it comes back up (`GracePeriodNotOver`, Chainlink's example grace
period), so the vault cannot transact on a price frozen by an outage. Any
non-zero answer from the uptime feed counts as down, a `startedAt` of
zero (feed never initialized) or in the future is not trusted either, and
an incomplete round on the uptime feed (`answeredInRound < roundId`)
reverts `IncompleteRound` like on the price feed — an "up" answer not
computed in the latest round may hide a pending status change. The
check is fail-closed, like the freshness check. On chains without a
sequencer feed (e.g. Ethereum L1) the adapter is deployed with
`address(0)` and no sequencer check runs.

**Fees.** Mint: 0.10% (10 bps), charged in DOWN. Redemption: 0.10% (10 bps),
charged in wBTC. Project range: 0.05% to 0.10%; the maximum allowed by the
contract is 10 bps — and only the maximum is enforced on-chain: the 0.05%
floor is the intended operating range (governance policy), not a bound, and
the owner can set fees down to 0 (a fee holiday). There is no performance fee in the MVP. The fees exist
to pay for rebalancing and to make arbitrage against the oracle harder.

**Funding.** Funding paid or received by the short is settled in wBTC on
every vault operation — deposit, redeem, rebalance and emergency close
(`settleFunding`, inside `_settle`) — and the realized value is
added to the NAV, except with no holders (supply zero), when the funding goes to
the insurance fund instead of the NAV, so it doesn't create orphan NAV that the next
depositor would capture for free. Positive funding (short receives) helps
DOWN; prolonged negative funding erodes the NAV even with BTC flat. If the
funding owed exceeds the NAV, the NAV floors at zero (it cannot go negative)
and the vault becomes terminal — no new deposit is accepted.

## 9. Honest limits

A pure inverse of the type price equals 1 divided by the BTC price is
impossible to back with finite BTC: if BTC went to zero, the token would have
to be worth infinity. The linear model with daily rebalancing is the honest
maximum: -1x per day, with limited upside and decay in a sideways market.

DOWN is not a stablecoin, not an investment with a promised return, has no
dollar backing and doesn't protect against a rise in BTC — it loses when BTC rises,
by design. Whoever buys DOWN is betting on bitcoin falling, and
can lose everything if BTC rises a lot.

## 10. Risks

Summary of the risks; the detail is in `docs/RISKS.md`.

1. **Liquidation by a BTC rise:** a rise of about 50% in one period liquidates the short and zeroes the NAV on a real perp — the margin is in dollars (USDC), so a 2x short loses the whole margin at +50%. The +100% zero is the model's floor, not the liquidation (simulation scenarios 20–22).
2. **Volatility decay:** -8.77% over 10 sideways days in the simulated scenario.
3. **Negative funding:** erodes the NAV even with BTC flat.
4. **Oracle:** a wrong or stale price produces mint and redemption at the wrong price.
5. **Perp counterparty:** execution failure, liquidation of the short, platform
   pause. The real adapter is still a stub — the project's biggest TODO.
   Closing the short in an emergency changes the NAV regime: with no short open the
   vault only holds BTC and the NAV becomes the wBTC balance times the price
   (see `docs/ARCHITECTURE.md`); the close settles the PnL and the pending
   funding before pausing; it also works when the vault was already paused
   first (the natural incident sequence — stop the flows, then close the
   short), instead of reverting and leaving the short open. The vault stays paused until the owner calls
   `unpause()` — while paused, deposit, redeem and rebalance revert,
   including redemption, even with the short already closed and no market
   risk. Only after `unpause()` does the first deposit, redeem or rebalance
   record that NAV and reopen the short at 2x.
   Two model-vs-real-perp gaps are documented in `docs/RISKS.md` §5 and are
   in neither the simulation nor the fee model. First, settlement on a real
   perp is not free: realizing PnL means closing and reopening (part of) the
   position — on GMX v2 the position fee is 0.05–0.07% each way on the 2x NAV
   notional, so one full settlement costs about 0.20–0.28% of the NAV, before
   borrow fees, funding, price impact (up to ~50 bps on BTC), async execution
   at a different price, and the fact that short profits are paid in USDC, not
   wBTC, so they need a swap. The 0.10% mint/redemption fees do not fund
   rebalance costs paid from the NAV, and the cost scales with the number of
   operations — every deposit and redemption triggers a settlement too.
   Second, async execution breaks the vault's core assumption: the NAV formula
   assumes the short is exactly 2x the NAV the moment `adjustShort` returns,
   but on GMX v2 the vault's call only creates the order — a keeper executes
   it later, at a different price, or never. Between the call and the execution
   the vault is mis-hedged while already pricing mints and redemptions as if
   hedged; a failed order fails silently, so the vault can stay under- or
   over-hedged with nothing in the accounting flagging it; and a second
   operation with an order pending can double-adjust the short. The mock
   settles synchronously, so no test catches this. How to close either gap —
   lazy or partial settlement vs. pricing full-turnover costs into the model,
   and synchronous execution vs. reconciling the real notional vs. holding new
   operations until the pending order settles — is an open decision that gates
   Phase 2, not decided here (see §12 and `docs/ROADMAP.md`).
6. **wBTC custody:** dependence on a custodian; tBTC is the alternative
   under evaluation — and it cannot be plugged in directly: tBTC has
   18 decimals and the vault only accepts 8-decimal collateral (the
   constructor reverts `WrongDecimals` otherwise), so it needs an
   8-decimal wrapper first.
7. **Smart contract:** unaudited code, centralized owner in the MVP.
8. **Liquidity and redemption:** a large redemption can fail if the vault doesn't have
   enough wBTC; the insurance fund is limited.
9. **Regulatory:** an inverse token can be treated as a derivative in
   several jurisdictions.

## 11. Governance

In the MVP, the owner (a single key) can pause, set fees, set the exposure
limits (`maxDepositUsd` per deposit and `navCapUsd` for the total NAV —
both 0 = no limit by default, so the launch values are a governance
decision, not baked into the contract), set the keeper, rebalance and
manage the insurance fund. That is centralized and is recognized as a risk.
`rebalance()` is callable by the owner or by the keeper set with
`setKeeper` (address(0) = no keeper; in production the Chainlink Automation
registry or Gelato executor) — the keeper moves no value to itself and
cannot extract funds, and rebalancing no longer depends on the owner being
online. But extra rebalances are not free to the vault: each call settles
PnL — paid from the NAV on a real adapter, up to ~0.20–0.28% of NAV per
full settlement on GMX under the project's cost model (zero on the mock,
so the cost itself is untested). Keeper guard (2026-12-12, local
hardening of the previously documented keeper gap; 7 regression tests):
a non-owner keeper may call `rebalance()` only while `rebalanceNeeded()`
is true (otherwise `UpkeepNotNeeded`, the check `performUpkeep` always
made), so a compromised keeper cannot force repeated settlements; and a
keeper rebalance does not re-anchor a tripped circuit breaker — only an
owner rebalance clears it, while the keeper still settles and resizes
the hedge during the move. The owner may rebalance at any time. **Circuit breaker (decided 2026-12-08, implemented
the same day; anchor fixed 2026-12-09):** while the BTC price moved more than 15% from the
price at the last rebalance, deposits revert `CircuitBreakerTripped` — no new
money enters at a possibly manipulated or flash-moved price. Redemptions
are never blocked by it, and only an owner rebalance re-anchors a tripped
breaker and clears it (a keeper rebalance re-anchors only while it is not
tripped, as part of the normal cadence) — a redemption, even a dust one, does not (before the 2026-12-09 fix the
breaker was anchored on the NAV reference, which every operation resets, so
a dust redemption cleared it). Exactly 15% does not trip. The terminal NAV-zero state outranks the
breaker: with holders and a zero live NAV, deposits revert `NavZero`
instead. The NAV is read live, not inferred from the price alone: with the
short closed (after an emergency close and `unpause()`), the NAV is the
wBTC balance times the price, so a price above 2x the close price does not
mean terminal there — the breaker handles that case (US$ 110k, +22% from the
US$ 90k anchor), and a rebalance
re-anchors it. **Vault lock (decided 2026-12-08, implemented the same
day):** `BTCDown.setVault` can only be called once — after the first set it
reverts `VaultAlreadySet`, so the owner cannot redirect minting to another
vault and mint unbacked DOWN; a vault upgrade means deploying a new token +
vault pair. The planned path is: multisig, then governance with timelock, with
parameters (fees, rebalancing cadence, limits) changeable only with
an execution delay. No parameter change is made without announcement.
The insurance fund is separate wBTC, with no DOWN minting, and can only be
withdrawn by the owner in an emergency. With the NAV at zero, every wBTC
left in the vault is insurance remainder: a short loss (or funding paid)
larger than the NAV backing eats the fund's wBTC — the adapter withdraws
from the vault's total balance, capped at it — and `_settle` reconciles
`insuranceFundWBTC` to the actual balance, so the fund never overstates
what the vault holds (see `docs/ARCHITECTURE.md`).

## 12. Roadmap

- **Phase 0 (this delivery):** whitepaper, contracts with a functional mock,
  tests, simulation and deploy script.
- **Phase 1:** compile and test with Foundry, tests on an Arbitrum fork,
  second price source, rebalancing keeper (done 2026-12-08: keeper role
  with `setKeeper`, 1-day schedule and 5% deviation trigger via
  `rebalanceNeeded()`, Chainlink Automation `checkUpkeep`/`performUpkeep` —
  legacy vault only; the adopted design batches weekly with a 10%
  deviation crank, §0),
  exposure limits (done 2026-12-08:
  per-deposit cap and total NAV cap in the vault, enforced on deposit only —
  redemptions are never limited; circuit-breaker decided 2026-12-08 and
  implemented the same day: deposits revert `CircuitBreakerTripped` while
  the price moved more than 15% from the reference, redemptions are never
  blocked by it, and a rebalance resets the reference and clears it).
- **Phase 2:** the approved direction (2026-12-15) is implemented in
  software against an emulated venue and closed as v1.0 (USDC
  collateral, a 1x short target — model zero +100% per epoch,
  emulated liquidation about +81% — weekly batching, lazy settlement,
  maker execution triggered by deviation, and notional reconciliation;
  real-history evidence 2026-12-17, docs/REAL_HISTORY.md). The real
  adapter for a chosen venue, tested on a fork, remains a post-v1.0
  limit, not done. The legacy design in §§1-11 (BTC
  collateral, 2x short, daily full settlement) is superseded as a product
  design and kept as the tested educational skeleton. See
  `docs/ROADMAP.md`.
- **Phase 3:** external audit, bug bounty, governance with timelock,
  public proof of reserves.
- **Phase 4:** public testnet with small amounts, observation, and only then
  evaluate mainnet with a low NAV cap. See `docs/ROADMAP.md`.

There is no date, expected return, exchange listing, partnership or contracted audit.
Each phase only starts once the previous one is verified.

## 13. Conclusion

DOWN is a simple, transparent bet on bitcoin falling. As approved on
2026-12-15, the product direction is USDC collateral with a 1x perpetual
short (unleveraged -1x exposure), weekly batching, lazy settlement, maker
execution by deviation and notional reconciliation; the BTC-backed 2x
design described in the body of this paper is the superseded legacy MVP.
The design openly owns its limits: limited upside, decay in
a sideways market and risk of going to zero in a strong rise. It is an educational skeleton
to be tested, audited and only then — if it passes everything — taken to a
public testnet. Until then, it should not receive real money.
