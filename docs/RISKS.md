# Risks — BTCDOWN Inverse

Read before any use. This project is an educational MVP, not audited,
and should not receive real money.

## 1. Liquidation by a BTC rise

DOWN loses when BTC rises, by design. If BTC rises 100% in a single
period without rebalancing, the NAV goes to zero and DOWN is worth zero. The
daily rebalance reduces this risk to a single day's rise, but doesn't
eliminate it: a rise of 60% a day for 2 days cuts 84% of the NAV (simulation,
scenario 5: NAV from US$ 90,000 to US$ 14,400). There is no protection against
a strong, fast rise beyond frequent rebalancing and the planned partial
liquidation. Once the NAV zeroes, the vault is terminal: new
deposits revert with an explicit error (`NavZero`, see `BTCDownVault.sol`)
and DOWN never becomes worth anything again — only a new vault restarts the token.

## 2. Volatility decay

In a sideways, volatile market DOWN loses even with BTC ending at the
same price: -8.77% over 10 days in the simulated 10% swing scenario.
Whoever holds DOWN for weeks in a directionless market loses value. The token is
a short-term directional bet, not a store of value.

## 3. Negative funding

If perp funding stays negative for a long time, the short pays funding
every day and the NAV is eroded even with BTC flat or falling slightly. The
funding is settled in wBTC and passed to the NAV on every vault operation
(`settleFunding`, inside `_settle`); the pending amount zeroes on settlement,
so it is not counted twice.

## 4. Oracle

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

## 5. Perp counterparty

The short lives on a decentralized perp (GMX v2 or Hyperliquid in the design).
Risks: order execution failure, liquidation of the short on a price gap,
insolvency or pause of the platform, divergence between the perp's mark price
and the oracle's. The real adapter is still a stub — this is the project's biggest
TODO.

## 6. wBTC custody

The backing is wBTC (or tBTC). wBTC depends on a custodian (BitGo) and can
depeg from BTC. tBTC reduces custody, but has its own bridge and
contract risks. The vault doesn't control this risk.

## 7. Smart contract

Unaudited contracts, with a centralized owner in the MVP (pause, fees,
rebalancing and insurance depend on a single key). Bugs in `deposit`,
`redeem` or `rebalance` can lock funds or allow incorrect minting.
The NAV accounting was designed to settle the PnL before each
mint and redemption, but that doesn't replace an audit and fork tests.

## 8. Liquidity and redemption

If the vault doesn't have enough wBTC for a large redemption (for example,
after the short has consumed margin), the redemption can fail or go through at a worse
price. The BTC insurance fund exists to cover gaps, but it is limited and
doesn't guarantee full coverage.

## 9. Regulatory

A leveraged inverse token can be treated as a security or
derivative in several jurisdictions. This project offers no legal
advice and should not be offered to the public without legal analysis.

## Summary

DOWN can go to zero. Don't put in money you can't afford to lose —
and, at this stage, don't put in any money at all: it is an educational skeleton.
