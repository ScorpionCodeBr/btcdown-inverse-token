# Risks — BTCDOWN Inverse

Read before any use. This project is not audited, has no mainnet
deploy, and should not receive real money.

## 0. Adopted design (2026-12-15) — the current risks

The current design is USDC collateral, a 1x short and weekly batching
(WHITEPAPER.md §0, docs/OWNER_DECISIONS.md). Its risks:

- **A rise still zeroes it, on the epoch clock.** Per weekly epoch
  `NAV(P) = NAV0 * (2 - P/P0)`: a +100% BTC rise inside one epoch
  takes the NAV to zero, and a real perp would liquidate the 1x
  short well before that boundary: with the shipped 10% cash buffer
  and no intra-epoch top-up the emulated liquidation point is about
  +81% (docs/CALIBRATION.md); the real venue's exact margin rules are
  post-v1.0. The 10% deviation crank is the defence, if someone cranks. Weekly batching also means
  deposits/redemptions price at the epoch settlement, not on demand:
  a holder cannot exit intra-epoch at a live price.
- **Depeg hits the collateral itself.** NAV marks cash and margin at
  the stablecoin price q; new deposits pause while q < 0.98
  (redemptions never pause), but a permanent depeg is a permanent
  NAV loss — the pause stops new money entering, it does not make
  existing holders whole.
- **Funding and sideways bleed.** Negative funding is paid by the
  short and erodes NAV even with BTC flat. In labelled emulation
  (seeded GBM, docs/INTELLIGENCE.md) the pure weekly -1x lost
  -8.5%/26 weeks sideways at +10%/yr funding received, worse at
  zero/negative funding (-13.0%/-17.3%); the adopted stop-only
  intelligence bled -4.7% sideways — better than pure, worse than
  the rejected take-profit variant (-0.9%), the accepted cost of
  keeping the full fall gain. Emulation, not market evidence — the market evidence is
  docs/REAL_HISTORY.md (2020-2026, real settled funding): sideways
  26-week median -11.5% pure / -8.7% stop-only, and stop-only's worst
  fall window loses 18.8% while BTC falls.
- **Intelligence is path insurance, not -1x.** With the stop-only
  rules on, exposure cuts on a rising reversal and re-enters only
  on trend resumption or after 4 weeks; whipsaw around the
  thresholds can exit before a renewed fall and miss it. It depends
  on someone cranking (`crankIntelligence` is permissionless and
  unpaid): if nobody cranks, the stops do not fire.
- **Execution is emulated.** Maker fills, lazy settlement and the
  reconciliation gate are verified only against the emulated venue;
  a real venue's async fills, partial fills, liquidation and
  insolvency behaviour are post-v1.0 limits. On the emulated venue
  an insolvent full close (debt above margin+cash at NAV <= 0) caps
  the cash settlement at the posted margin and writes down the
  excess (`InsolventCloseWriteDown` event) so the terminal state is
  actually terminal — labelled emulation of venue liquidation/ADL,
  not a promise that a real venue socializes the same excess.
- **Insurance is thin and senior by design.** 25% of fees accrue
  slowly (docs/OWNER_DECISIONS.md #5: ~13 bps/yr at 10% weekly
  flow); the earmark sits outside NAV in collateral units, so it
  does not automatically top up a redemption shortfall. After a
  terminal/emergency full close the surviving earmark is swept
  back from venue margin to vault cash and stays withdrawable by
  the owner while holder NAV is zero (pinned by
  `testSeguroSeniorSobreviveAoNavTerminal`).
- **Oracle and owner key.** Mint/redeem pricing trusts fresh oracle
  reads with a 1% divergence pause (no TWAP — spot manipulation
  within agreement still passes, §4 below); pause, fees, intelligence
  enable/disable, emergency close and insurance withdrawal depend
  on the owner key. No audit, no timelock/governance yet.

Sections 1–9 below describe the **legacy** wBTC-collateral / 2x /
daily design. They are superseded as the product design and kept as
labelled history (the oracle §4 and counterparty §5 analysis still
informs §0); never read them as the current design.

## 1. Liquidation by a BTC rise (legacy design — superseded, see §0)

DOWN loses when BTC rises, by design. On a real perp the short is liquidated at about a 50%
rise in a single period, not 100%: the margin is in dollars (USDC) on both GMX v2 (a short
takes stablecoin collateral — wBTC posted as margin is swapped to USDC) and Hyperliquid, so a
2x short loses the whole margin at +50% and the NAV goes to zero. The +100% zero is the
model's floor, not the liquidation. The daily rebalance resets this window each day but doesn't
eliminate it: the boundary is per period, so a slower rise spread over days survives as long as
no single period crosses +50% (a +60% rise over two days at +25.2% then +27.8% leaves the NAV
at 48,605.04 — simulation, checked inline). But a rise of 60% a day for 2 days liquidates the
short on day 1 (simulation, scenario 21: LIQ NAV zero from day 1, not the gross model's
US$ 14,400 of scenario 5), and a single +50% day is already terminal (scenario 20: LIQ NAV
zero, not the gross model's US$ 45,000). A +45% day survives just below the boundary (scenario
22: NAV US$ 49,500) — five points of rise separate keeping 55% of the NAV from keeping
nothing. There is no protection against
a strong, fast rise beyond frequent rebalancing: no partial-liquidation
mechanism is designed or implemented — a mechanism that would trim the short
before the NAV zeroes is an unexplored idea, not a planned feature. Once the NAV zeroes, the vault is terminal: new
deposits revert with an explicit error (`NavZero`, see `BTCDownVault.sol`)
and DOWN never becomes worth anything again — only a new vault restarts the token.

## 2. Volatility decay (legacy — see §0)

In a sideways, volatile market DOWN loses even with BTC ending at the
same price: -8.77% over 10 days in the simulated 10% swing scenario.
Whoever holds DOWN for weeks in a directionless market loses value. The token is
a short-term directional bet, not a store of value.

## 3. Negative funding (legacy — see §0)

If perp funding stays negative for a long time, the short pays funding
every day and the NAV is eroded even with BTC flat or falling slightly. The
funding is settled in wBTC and passed to the NAV on every vault operation
(`settleFunding`, inside `_settle`); the pending amount zeroes on settlement,
so it is not counted twice. If the funding owed at settlement exceeds the
whole NAV, the NAV floors at zero instead of going negative — the holders
lose everything to funding even with BTC flat, the short closes (2x a zero
NAV), and the vault becomes terminal: no new deposit is accepted (`NavZero`
on the zero DOWN price).

## 4. Oracle (legacy — see §0)

A wrong or stale price produces mint and redemption at the wrong price. Mitigations
in the design: reject a price older than 1 hour from either source (a
timestamp in the future is also treated as stale) and revert
if the two sources (Chainlink and Pyth) diverge by more than 1%. There is no TWAP or
price average: the vault uses the primary source's spot price, so a manipulated spot
price that is fresh and within 1% agreement between the sources
still passes — the protection is against divergence and staleness, not against
spot-price manipulation itself (see "Deferred decisions" in
`docs/ARCHITECTURE.md`).
An attack on the oracle or a Chainlink/Pyth failure affects the NAV directly.
On Arbitrum (L2) there is one more oracle caveat: if the sequencer is down,
the Chainlink feed stops updating while its last price stays "fresh" for up
to 1 hour, so the vault could mint/redeem at a stale price during an outage.
The mitigation is implemented in the `ChainlinkOracle` adapter, which also
reads the L2 Sequencer Uptime Feed and reverts while the sequencer is down
or within the 1-hour grace period after it comes back up — see WHITEPAPER.md
§8. The fork test deploys the adapter with the real Arbitrum uptime feed
(`0xFdB631F5EE196F0ed6FAa767959853A9F217697D`, verified on-chain and against
docs.chain.link; the address remembered from memory was wrong and had no code
on Arbitrum — the docs corrected it).

## 5. Perp counterparty (legacy — see §0)

The short lives on a decentralized perp (GMX v2 or Hyperliquid in the design).
Risks: order execution failure, liquidation of the short on a price gap,
insolvency or pause of the platform, divergence between the perp's mark price
and the oracle's. The real adapter is still a stub — this is the project's biggest
TODO.

Async execution breaks the vault's core assumption. The NAV formula
(`storedNavUsd * (2 * referencePrice - price) / referencePrice`) assumes
the short is exactly 2x the NAV the moment `adjustShort` returns — and
`currentNavUsd` never reads the real notional back (it only checks whether
it is zero, for the closed-short case). On GMX v2 an order is only
*created* by the vault's call; a keeper executes it later, at a different
price, or not at all (price moved past max slippage, insufficient
collateral, keeper never picks it up). Three consequences follow. First,
between the call and the execution the vault is mis-hedged while it
already prices mints and redemptions as if it were hedged at 2x — DOWN
is minted/redeemed at a price the real position does not support.
Second, a failed order fails silently: `adjustShort` returning does not
mean the position changed, and the next `_settle` keeps computing the
NAV from the formula, so the vault can stay under- or over-hedged for
operations afterwards with nothing in the accounting flagging it. Third,
a second operation while an order is still pending can create a second,
overlapping order and double-adjust the short. The mock settles
synchronously, so no test can catch any of this — the interface itself
has no way to express "adjustment pending" or "adjustment failed"
(see TODO 7 of `GMXAdapter` and the `@dev` note on
`IPerpAdapter.adjustShort`). Any real adapter must either execute
synchronously, reconcile the real notional against the target before
the next mint/redeem (and revert or pause on mismatch), or hold new
operations until the pending order settles — which shape that takes is
an open Phase 2 design decision, not decided here.

Settlement on a real perp is not free. The vault settles the PnL and the
funding on every operation (deposit, redeem, rebalance, emergency close),
and the mock adapter does that as a plain wBTC transfer at no cost. On GMX
v2, realizing PnL requires closing and reopening (part of) the position:
the position fee is 0.05–0.07% each way on the 2x NAV notional, so one full
settlement costs about 0.20–0.28% of the NAV — before borrow fees, funding,
price impact (up to ~50 bps on BTC), async execution at a different price,
and the fact that short profits are paid in USDC, not wBTC, so they need a
swap to reach the vault. None of this is in the simulation or in the fee
model, and the 0.10% mint/redemption fees do not fund rebalance costs paid
from the NAV. How to fix it is an open design decision (internal review,
2026-12-08): settle lazily or only partially, or price the full-turnover
costs into the model — not decided here. Note the cost scales with the
number of operations, not just with rebalances: every deposit and every
redemption triggers a settlement too.

## 6. wBTC custody (legacy — see §0)

The backing is wBTC (or tBTC — only through an 8-decimal wrapper:
tBTC has 18 decimals and the vault only accepts 8-decimal collateral,
so it cannot be plugged in directly; the constructor reverts
`WrongDecimals` otherwise, see WHITEPAPER.md §10 item 6). wBTC depends
on a custodian (BitGo) and can depeg from BTC. tBTC reduces custody, but
has its own bridge and contract risks. The vault doesn't control this risk.

## 7. Smart contract (legacy — see §0)

Unaudited contracts, with a centralized owner in the MVP (pause, fees,
rebalancing and insurance depend on a single key). Bugs in `deposit`,
`redeem` or `rebalance` can lock funds or allow incorrect minting.
The token's vault is locked after the first set (`setVault` reverts
`VaultAlreadySet` on a second call, decided 2026-12-08), so the owner
cannot redirect minting to another vault — but the owner still holds
pause, fees, keeper, limits and insurance.
The NAV accounting was designed to settle the PnL before each
mint and redemption, but that doesn't replace an audit and fork tests.

## 8. Liquidity and redemption (legacy — see §0)

If the vault doesn't have enough wBTC for a large redemption (for example,
after the short has consumed margin), the redemption reverts and fails — it
does not execute at a worse price: the amount is fixed by the NAV formula and
`safeTransfer` fails if the balance is short, so the holder keeps their DOWN.
The insurance fund does not automatically cover a redemption shortfall: no
function tops up a redemption from it — it can only be withdrawn by the owner
in an emergency (`withdrawInsurance`), so it is limited and doesn't guarantee
full coverage.

## 9. Regulatory (legacy — see §0)

A leveraged inverse token can be treated as a security or
derivative in several jurisdictions. This project offers no legal
advice and should not be offered to the public without legal analysis.

## Summary (legacy — see §0)

DOWN can go to zero. Don't put in money you can't afford to lose —
and, at this stage, don't put in any money at all: it is an educational skeleton.
