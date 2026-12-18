# Gas and cost limits — the adopted V2 vault

Measured 2026-12-18. For a contract, response speed is gas on the main
paths plus the absence of unbounded or pathological cost: no call may
get more expensive because third parties piled state into it, and no
backlog may grow into a transaction that no longer fits in a block.
This file records what was measured, what was audited, and what is
still unknown. It is not a quote for any chain: no chain or venue is
chosen, the venue is emulated, and gas units become money only at a
chain's gas price.

## How it was measured

- `forge test --gas-report` over the whole suite (Foundry 1.10.1,
  solc 0.8.20, optimizer 200 runs, as pinned in `foundry.toml`), with
  the mock adapter (`MockLazyPerpAdapter`), mock oracles and mock
  tokens the tests use.
- Directed scaling tests in `test/GasScalingV2.t.sol`, which log their
  numbers (`forge test --match-contract GasScalingV2Test -vv`) and
  assert the scaling claims below, so a future change that introduces
  a per-user or per-epoch term fails the suite.

Foundry's report is execution gas inside tests: it excludes the
21,000 intrinsic cost and calldata of a real transaction, and
warm/cold storage in a test differs from a lone transaction on a live
chain. Read the numbers as the contract's own cost shape, not as a
wallet estimate. Minimums in the raw report are mostly early reverts
(a rejected call is cheap), so the table gives median and maximum.

## Main paths (gas, mock venue)

| Path | Median | Max | Calls in suite |
| --- | ---: | ---: | ---: |
| `queueDeposit` | 149,793 | 156,206 | 130 |
| `queueRedemption` | 123,260 | 123,272 | 40 |
| `cancelDeposit` | 70,817 | 70,817 | 3 |
| `cancelRedemption` | 51,174 | 65,644 | 4 |
| `settleEpoch` (weekly batch, synchronous) | 789,525 | 814,224 | 151 |
| `beginEpochSettlement` (async phase 1) | 584,212 | 663,559 | 16 |
| `finalizeEpochSettlement` (async phase 2) | 366,069 | 403,625 | 13 |
| `retryEpochResize` | 198,393 | 362,615 | 2 |
| `restateEpoch` | 418,330 | 663,197 | 8 |
| `claim` | 105,470 | 105,482 | 133 |
| `claimInBtc` (mock router) | 156,775 | 236,009 | 15 |
| `crankIntelligence` | 338,697 | 370,731 | 25 |
| `beginIntelligenceAdjustment` | 544,013 | 544,013 | 7 |
| `finalizeIntelligenceAdjustment` | 206,635 | 348,084 | 7 |
| `adjustForDeviation` | 204,841 | 322,415 | 12 |
| `beginDeviationAdjustment` | 490,997 | 490,997 | 6 |
| `finalizeDeviationAdjustment` | 206,569 | 352,031 | 7 |
| `emergencyClose` | 229,368 | 268,548 | 6 |
| `enableIntelligence` (one-time, owner) | 495,457 | 535,293 | 21 |

Views (free off-chain via `eth_call`; the cost matters only to an
on-chain integrator calling them inside a transaction): `navUsd`
58,740 median, `downPriceUsd` 66,312, `previewRedemption` 71,448,
`previewDeposit` 22,628, `claimPreview` 20,361, `gateState` 117,572,
`deviationAdjustmentNeeded` 112,401, `exitSwapQuote` 43,615. The NAV
views are not cheap because the one NAV identity is recomputed from
the vault, both oracles and every adapter bucket on each read, across
delegatecalled libraries — deliberate (one identity, computed one
way, never a cached copy that can disagree), and constant.

Deployment: `BTCDownVaultV2` 2,787,306 gas, 12,423 bytes (under the
EIP-170 limit the library split exists for); the libraries deploy
separately and are linked by Foundry.

The weekly batch at roughly 790,000 gas with the mock is the most
expensive routine call. It runs once a week, permissionlessly, and
the crank is unpaid today — what that costs in money, and whether to
pay it, is `docs/CRANK_INCENTIVES.md`, which treats gas price as
labelled sensitivity. No optimization was applied in this pass: the
repeated NAV snapshots inside settlement are the accounting gate
doing its job (price, then reconcile before release), and cutting
verification to save gas on a once-a-week call, on a chain not yet
chosen, would trade quality for speed.

## Unbounded-cost audit

**There is no loop in the contracts.** `grep -rnE 'for ?\(|while ?\('
contracts/` returns nothing — vault V2, all six libraries, the legacy
vault, the oracle, the adapters and the mocks. No arrays grow in
storage; state is mappings keyed by epoch and user, plus scalars.
Every function is O(1) in users, claims, epochs and amounts (256-bit
arithmetic; a huge epoch number or amount reverts or reads an empty
slot, at the caller's own cost). The specific shapes checked:

- **Many requests in one epoch.** Queueing folds each request into two
  aggregate totals (`totalDeposits`, `totalRedemptions`) at queue
  time, paid by the requester. Settlement reads only the totals.
  Measured, same US$ 90,000 total: `settleEpoch` cost **789,901 gas
  with 1 depositor, 789,901 with 25, and 789,901 with 200**; the
  first depositor's `claim` cost **105,846 at all three sizes**
  (exact equality asserted in the test). Dust sybils cannot make the
  batch or anyone else's claim more expensive; they only pay their
  own queueing gas and leave their own storage slots. The redemption
  side is the same two aggregate fields and the same claim function;
  it was inspected, not separately scaled.
- **A backlog of unsettled epochs.** Epochs settle strictly in order,
  one transaction each; no function settles a backlog in a loop, so
  neglect cannot brick the vault past a block gas limit. Measured: a
  year with no crank is 52 transactions, worst epoch **503,856 gas**,
  **26,057,712 gas in total** with the mock, after which the live
  epoch is reachable again. The honest cost is real, though: an empty
  late epoch still runs the full snapshot, gate and resize path
  (settling an epoch is also the weekly rebalance, so it is not a
  no-op by design), and someone must pay those 52 transactions before
  the current epoch can settle. A fast path for flowless in-band
  epochs, or a bounded multi-epoch catch-up, is a design change with
  accounting-gate and intelligence-state consequences; it is recorded
  here as a known cost, not applied silently. On a cheap chain 26
  million gas is a nuisance; at expensive-chain prices it is a real
  liveness bill, which is one more input to the chain choice and to
  `docs/CRANK_INCENTIVES.md`.
- **Claims across many epochs.** One `claim` per epoch, each O(1),
  paid by the claimant; unclaimed amounts never expire. A holder who
  queued in fifty epochs sends fifty transactions (or uses a batching
  wallet). That is their own linear cost, never a denial of service
  against others, and there is no `claimMany` today.
- **State growth.** Epoch records, queued amounts and claimed flags
  are never deleted, because claims never expire. Storage grows with
  use and is paid for by whoever creates it; nothing iterates over
  it, so growth changes no call's cost. There is no minimum deposit:
  a 1-unit dust queue is accepted, costs its sender the full queueing
  gas, and affects nobody else's cost (measured above).
- **External calls.** The only untrusted one is the owner-wired exit
  swap router in `claimInBtc`: a hostile or broken router can burn
  the gas forwarded to it or revert, but only inside the opt-in
  caller's own transaction, the claim stays open on failure, and the
  default stablecoin `claim` never touches the router. Oracles,
  collateral and the adapter are wired, trusted contracts with fixed
  call shapes; `ChainlinkOracle` reads two feeds, no rounds loop.
  Inert crank calls revert early (tens of thousands of gas) at the
  caller's cost.

## Honest limits

- **The real adapter's gas is unknown.** Every number above includes
  `MockLazyPerpAdapter`, whose `resizeShort` is a few storage writes
  (median 91,444 gas when called directly in the suite). A real perp
  venue — order creation, execution fees, asynchronous fills, position
  reads — will cost more, possibly much more, and may charge in the
  chain's native token besides gas. The adapter TODOs
  (`contracts/adapters/GMXAdapter.sol`) are a post-v1.0 limit; when a
  real adapter exists, this table must be remeasured on a fork before
  any crank incentive is sized from it.
- **No chain, no gas price, no block limit.** Whether 790,000 gas a
  week and a possible 26-million-gas catch-up are trivial or painful
  depends entirely on a chain nobody has chosen. Nothing here promises
  a cost in money.
- **Real tokens differ from mocks.** A production dollar stablecoin
  has its own transfer cost (blocklists, proxies), above `MockUSDC`.
  User-path numbers will rise by that difference.
- **Test-context gas.** Intrinsic cost, calldata, cold storage in a
  lone transaction, and any L2 data-availability component are not in
  these numbers.

## Remeasuring

```bash
forge test --gas-report                                   # the table
forge test --match-contract GasScalingV2Test -vv          # scaling, with logs
grep -rnE 'for ?\(|while ?\(' contracts/                  # still no loops
```

If a change moves a main path materially, update this file in the
same commit, with the before/after numbers. An optimization needs an
equivalence proof — same outputs, same rejections, suite green —
never a cut test or a skipped gate.
