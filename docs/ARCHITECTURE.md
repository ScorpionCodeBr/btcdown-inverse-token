# Architecture — BTCDOWN Inverse

## Overview

The system has 4 parts: the DOWN token, the vault, the oracle and the perp adapter.
The vault is the only one that can mint and burn DOWN. The adapter is pluggable: the
vault doesn't know whether the short is on GMX, Hyperliquid or a mock — it just
calls `adjustShort`, `closeAll`, `settlePnl` and `settleFunding`, and reads
notional, entry and pending funding.

```
User --deposits wBTC--> Vault --minting--> DOWN (ERC-20)
   ^                          |  (short 2x the NAV via adapter)
   |                          v
   +--redeems wBTC <--- Decentralized perp (GMX v2 / Hyperliquid)
   Chainlink/Pyth BTC/USD oracle --> Vault (price, rebalancing)
```

## Contracts

| Contract | Role |
|---|---|
| `contracts/BTCDown.sol` | ERC-20 DOWN, mint/burn only by the vault. |
| `contracts/BTCDownVault.sol` | Core: deposit/mint, burn/redeem, NAV, rebalance, pause, fees, insurance. |
| `contracts/interfaces/IOracle.sol` | BTC/USD price, 8 decimals, with freshness. The vault reads two sources (primary and secondary) and rejects divergence greater than 1%. |
| `contracts/interfaces/IPerpAdapter.sol` | Pluggable interface for the perpetual short. |
| `contracts/adapters/MockPerpAdapter.sol` | Simulated perp, functional, for tests. |
| `contracts/adapters/GMXAdapter.sol` | Stub: all functions revert, with TODOs. |
| `contracts/mocks/MockOracle.sol` | Controllable oracle for tests. |
| `contracts/mocks/MockWBTC.sol` | Fake wBTC, 8 decimals, for tests. |

## Flows

**Mint (deposit).** The user approves wBTC and calls `deposit(amount)`. The vault
(1) settles the PnL and funding up to the current price (`_settle`: records the live NAV
and resets the reference to the current price), (2) calculates the USD value
of the deposit, (3) mints DOWN at the current price less the 0.10% mint fee,
(4) adds the value to the stored NAV and (5) adjusts the short to 2x the NAV.

**Redemption (redeem).** The user calls `redeem(downAmount)`. The vault settles,
calculates the USD value, converts it to wBTC at the current price less the 0.10%
redemption fee, burns the DOWN, transfers the wBTC and readjusts the short to 2x
the remaining NAV. Redemption is always in BTC, never in dollars. Settlement
includes `settlePnl` and `settleFunding`: the short's profit comes into wBTC in the
vault before payment, so redemption can be paid (see "Why
settle the PnL in wBTC" below), and accrued funding enters the NAV before
calculating the price — without it, whoever redeems escapes their share of the funding
to pay, or loses their share of the funding to receive (see "Why settle
funding on every deposit/redeem" below). If redemption zeroes the supply, the
remaining NAV (accumulated redemption fee, with no holders) is swept to
the insurance fund and the short is closed — without it, the next depositor
would capture the old holders' fees for free by minting at a fixed US$ 100.

**Rebalancing.** `rebalance()` (owner only in the MVP) settles the PnL and the
perp's pending funding in wBTC (both inside `_settle`) and adds the realized value
to the NAV, resets the reference to the current price and readjusts the
short to 2x the NAV. Cadence: 1x a day, or hourly in high
volatility. The pending funding zeroes on settlement (`settleFunding`), so
the same funding is not added to the NAV twice — adding it without settling
would leave the NAV unbacked by wBTC and count the same value at every
rebalance. With no holders (supply zero), realized funding goes to the
insurance fund instead of the NAV: orphan funding only arises if it accrues
after a total redemption (redemption settles funding before paying),
and the next rebalance or close sends it to the fund — without
that, the next depositor would capture that value for free by minting at a
fixed US$ 100.

## Why settle on every deposit/redeem

Without settlement, a deposit made after the price moved would be added
to the old NAV on the wrong basis and the NAV would be distorted. After settlement
the factor (2 - P/P0) is 1, so adding or subtracting the USD value is exact.
The same applies to total redemption: the live NAV is captured before the burn,
because after burning everything the supply is zero.

## Why settle the PnL in wBTC (`settlePnl`)

The NAV from the formula already includes the short's profit or loss, but the
vault's wBTC balance only tracks the NAV if the PnL is actually settled in wBTC.
Without it, a redemption after a BTC fall would ask for more wBTC than the vault
has: with 1 BTC deposited at US$ 90,000 and BTC at US$ 45,000, redeeming
900 DOWN is worth US$ 135,000 = 3 BTC, but the vault would only have 1 BTC — redemption
would revert for insufficient balance. That is why `_settle()` calls
`perpAdapter.settlePnl(price)` on every deposit, redeem and rebalance:
the short's profit comes into wBTC in the vault and the loss goes out, and the vault's balance
starts tracking the NAV (BTC balance × P = NAV, apart from fees
and rounding). The loss withdrawn is limited to the vault's balance —
beyond 2x the reference price the position would have been liquidated by the perp
before the loss exceeded the collateral. `closeAll` (emergency
close) also settles the PnL before zeroing the position, at the current price.
The vault approves the adapter in the constructor for the loss withdrawal; the
adapter is immutable and chosen at deploy.

## Why settle funding on every deposit/redeem

Perp funding accrues continuously between operations, but only enters the
NAV when it is settled in wBTC (`settleFunding`). If deposit and redeem
settled only the PnL, the mint and redemption price would exclude the accrued
funding — and whoever entered or exited would transfer value with the old
holders. Example (1 BTC deposited at US$ 90,000, BTC at US$ 45k, funding of
US$ 9,000 receivable): without settling funding on deposit, 1 BTC would mint
300 DOWN at US$ 150 (NAV of US$ 135,000) instead of 281.25 DOWN at US$ 160
(NAV of US$ 144,000) — the depositor would capture US$ 2,250 of the funding (25%
of it, their pro-rata share) when it was settled at the next
rebalance. In the opposite direction, with US$ 9,000 of funding to pay, a total
redemption would leave with 3 BTC instead of 2.8 BTC, leaving the debt to the
remaining holders (or to nobody, with supply zero). That is why `_settle()`
settles PnL and funding on every operation — deposit, redeem, rebalance
and emergency close — and the mint/redemption price always includes the
accrued funding. Cost of the design: the real adapter needs to support
frequent funding settlements (see TODO 10 of GMXAdapter); on GMX v2
funding is settled when reducing the position, so that needs its own design.
Between operations, the NAV read (`currentNavUsd`) still doesn't include the funding
accrued since the last operation — it only enters when the next operation
settles it.

## Scale and precision

Oracle price: 8 decimals. Internal USD and DOWN price: 18 decimals.
wBTC: 8 decimals. Initial DOWN reference price: US$ 100.

## Security (MVP)

Pausable (deposits, redemptions and rebalancing lock on pause),
ReentrancyGuard, Ownable, SafeERC20, checks-effects-interactions on redemption
(burn before transfer). Stale price (older than 1 hour, or with
a timestamp in the future) reverts with `StalePrice`.
Extreme emergency: `emergencyCloseAndPause()` closes the short and pauses.
The close settles first (`_settle`, which settles PnL and funding).
After the close the NAV becomes the wBTC balance times the price
(see `currentNavUsd`), because with no short open the linear formula no longer
applies — without that, the NAV would keep following the open-short formula and, if the price
rose again, would go to zero with the vault full of BTC, locking the funds.
The vault stays paused until the owner calls `unpause()` — while paused,
deposit, redeem and rebalance revert, including redemption. Only after
`unpause()` does the first deposit, redeem or rebalance after the close
record that NAV and reopen the short at 2x.
Insurance fund: `insuranceFundWBTC` is bookkeeping on the vault's single
wBTC balance, not a segregated account. A short loss (or funding paid)
larger than the NAV backing eats the fund's wBTC, because the adapter
withdraws from the total balance, capped at it — that only happens once
the NAV is already zero (beyond 2x the reference price the loss exceeds
the collateral). `_settle` reconciles the fund to the actual balance
whenever the NAV is zero, so the public view never overstates what the
vault holds and `withdrawInsurance` for the full amount works.

### Triage of `forge lint` warnings (2026-12-07)

`forge build` emits linter warnings (43 before this triage). The
fixable ones were fixed: `nonReentrant` became the first
modifier on deposit, redeem, rebalance and `emergencyCloseAndPause`
(OpenZeppelin and linter recommendation — the reentrancy lock must
engage before any other check), and the constructors of
GMXAdapter and MockPerpAdapter now revert `ZeroAddress` on a
zero address (the vault constructor already checked). The rest are
false positives, triaged one by one:

- `reentrancy-no-eth` / `reentrancy-events` (13): all functions that
  call the adapter have `nonReentrant`, and the adapter is immutable and chosen
  at deploy; the only external call that moves value is to the adapter, the
  wBTC and DOWN — none of them is controlled by the user. The linter doesn't
  credit the lock; the real risk is covered.
- `unsafe-typecast` (11): all casts are guarded by a sign check
  (`funding > 0` / `< 0` before `uint256(funding)`) or by
  domain (prices with 8 decimals and notionals in 18-decimal USD, far
  below 2^255 before `int256`).
- `divide-before-multiply` (5): all expressions multiply before
  dividing (`(usdValue * 1e18) / pricePerDown`, fees, USD/wBTC conversions);
  the only rounding is the final floor, in 1-wei dust,
  already handled by the total-redemption sweep.
- `block-timestamp` (6): the comparisons are the price-freshness check
  (`MAX_PRICE_AGE` = 1 hour) on both sources and in the mock's `isFresh` — 3
  before (one per source, plus the mock's) and 3 new since 2026-12-07: the
  `updatedAt > now_` comparison in each source and in the mock, which treats a
  timestamp in the future as stale (without it, `block.timestamp - updatedAt`
  would underflow and panic instead of reverting `StalePrice`). The timestamp is
  captured once in `now_` so both checks see the same
  instant; timestamp manipulation by a validator is on the order of seconds,
  not hours.
- `arbitrary-send-erc20` (2, mock): the `transferFrom` uses `from = vault`
  (immutable, fixed), not an arbitrary address — it is the design of
  the loss settlement, with allowance given by the vault in the constructor.
- `missing-events-arithmetic` (3, mock): `_shortNotionalUsd` /
  `_entryPrice` are internal state of a test mock; the real adapter
  emits the perp's own events.
- `unused-return` (1): the return of `settlePnl` in `_settle` is not used
  on purpose — the PnL is already reflected in the NAV formula
  (`storedNavUsd = currentNavUsd()`); what matters in the call is the
  wBTC movement, not the returned value.

## Deferred decisions (not invented here)

Real GMX/Hyperliquid adapter, decentralized keeper for rebalancing,
governance with timelock and audit. TWAP or price averaging on the oracle
is also deferred: today the vault uses the primary source's spot price, with
1-hour freshness and maximum 1% divergence between the two sources (see
`docs/RISKS.md` §4). See `docs/ROADMAP.md`.
