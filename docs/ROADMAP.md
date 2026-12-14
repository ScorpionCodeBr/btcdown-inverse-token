# Roadmap — BTCDOWN Inverse

## Phase 0 — Skeleton (this delivery, complete)

- Whitepaper, README and docs on architecture, economics, risks and roadmap.
- Contracts: DOWN, vault, interfaces, functional MockPerpAdapter,
  GMXAdapter as a stub, oracle and wBTC mocks.
- Foundry tests covering mint, redemption, NAV after -50% and +50%,
  rebalancing, pause and fee.
- Python simulation with the 26 scenarios (147 now, with the cross-referenced thesis scenarios 27–147), verified numbers.
- Foundry deploy script (testnet/local, no mainnet).

## Phase 1 — Harden the MVP (before any public testnet)

- [x] Install OpenZeppelin and run `forge build` and `forge test` —
  done on 2026-12-07: Foundry 1.10.1 installed, `forge build` OK,
  `forge test` with 28 tests and 0 failures.
- [x] Fork tests on Arbitrum with real wBTC and Chainlink oracle — done on
  2026-12-07: `test/BTCDownVaultFork.t.sol` deposits 1 real wBTC at the real
  Chainlink price and asserts the minted DOWN matches the NAV formula; new
  `contracts/ChainlinkOracle.sol` adapter wraps the feed. Skipped without
  `ARBITRUM_RPC_URL`, passes with it (verified against the public RPC).
  On 2026-12-07 the adapter also gained the L2 Sequencer Uptime Feed check
  (reverts while the sequencer is down or within the 1-hour grace period
  after it recovers; 9 tests in `test/ChainlinkOracle.t.sol` at the time —
  13 now), and the fork
  test now deploys it with the real Arbitrum uptime feed. On 2026-12-08 a
  second fork test was added in the same file: redemption after a 50% drop
  with real wBTC — a second vault with controllable mock oracles seeded at
  the live Chainlink price (the live feed cannot move on a fork), deposit
  1 wBTC, halve the price, redeem 3 BTC, vault left with no wBTC. Suite
  at the time: 94 tests pass with the RPC set (92 offline + 2 fork tests).
  Current suite (last verified 2026-12-13): 139 pass offline, 0 failures,
  1 skipped (the fork contract — 2 fork tests); 141 with the RPC set.
- [x] Second price source (Pyth) and automatic pause if the divergence
  between sources exceeds 1% — done on 2026-12-07: the vault reads two sources
  (`oracle` + `secondaryOracle`), reverts `PriceDivergence` above 1%
  (strict limit, exactly 1% is accepted) and `StalePrice` if either source
  becomes stale; 4 new tests, `forge test` with 35 tests and 0 failures.
- [x] Decentralized keeper (Chainlink Automation or Gelato) for
  daily rebalancing, with a price-deviation limit to rebalance
  outside the schedule too — done on 2026-12-08: `setKeeper`
  (owner only, address(0) revokes) allows a keeper besides the owner
  to call `rebalance()`; `rebalanceNeeded()` is true 1 day after the
  reference was last reset (any deposit/redeem also resets it, via
  `_settle`) or when the price moved more than 5% from the reference
  (exactly 5% is not enough); `checkUpkeep`/`performUpkeep` expose
  the Chainlink Automation interface (`checkUpkeep` never reverts — a
  stale/divergent price reads as "not needed"; `performUpkeep` is
  keeper-gated and re-checks the need first). In production the keeper
  is the Automation registry (or Gelato executor) address. The keeper
  moves no value to itself and cannot extract funds — but extra
  rebalances are not free to the vault: each call settles PnL, paid from
  the NAV on a real adapter, up to ~0.20–0.28% of NAV per full settlement
  on GMX under the project's cost model (zero on the mock, so no test
  measures the cost itself). Keeper guard added 2026-12-12 (local, 7
  regression tests; suite 131 → 138 offline): a non-owner keeper may
  rebalance only while `rebalanceNeeded()` is true (otherwise
  `UpkeepNotNeeded`), and a keeper rebalance never clears a tripped
  circuit breaker — only the owner re-anchors it, while the keeper still
  settles/resizes the hedge. This closes the keeper gap documented under
  Tese 4, question 6, without deciding Tese 4 itself. 18 new tests (access, event, revoke, schedule,
  deviation, no-holders, upkeep interface, deposit resetting the
  timer); suite at the time: 92 tests offline, 94 with the Arbitrum RPC.
- [x] Limits: maximum deposit per address at the start, total NAV cap,
  pause circuit-breaker for a daily BTC move above a threshold — done
  on 2026-12-08 (first two parts): `setLimits` in the vault caps a single
  deposit (`maxDepositUsd`) and the total NAV (`navCapUsd`), both 0 = no
  limit by default, enforced on deposit only — redemptions are never
  limited, so lowering a cap below the current NAV cannot trap funds.
  8 new tests (revert above each cap, exact cap accepted, redemption
  with the cap below the NAV, owner-only setter, event); suite at the
  time: 58 tests offline, 60 with the Arbitrum RPC (85/87 at the time,
  after the keeper, done 2026-12-08, and the circuit-breaker, done
  2026-12-08). The limits are a launch guard, not a
  sybil-proof cap (one actor can split across addresses), and the launch
  values are a governance decision. The circuit-breaker (third part) is
  done 2026-12-08, decided by the project owner's delegation to Muse: deposits revert
  `CircuitBreakerTripped` while the BTC price moved more than 15% from the
  price at the last rebalance (exactly 15% does not trip), redemptions
  are never blocked by it, and only an owner rebalance re-anchors a tripped
  breaker and clears it (keeper guard, 2026-12-12) — a redemption, even a dust one, does not
  (fixed 2026-12-09, adversarial finding M1: the breaker used to be anchored
  on the NAV reference, which every operation resets). The terminal NAV-zero state outranks the breaker:
  with holders and BTC at or above 2x the reference, deposits revert `NavZero`.
  6 new tests (deposit blocked at +16% and at -16%, exactly 15% allowed,
  redemption works while tripped, rebalance clears it, dust redemption does
  not clear the breaker); 2 pre-existing tests adapted at implementation
  (the emergency-close deposit and the funding-before-mint deposit now
  re-anchor with a rebalance first, or run inside the 15% band); the
  emergency-close deposit test updated 2026-12-09 (US$ 100k → US$ 110k:
  +11% from the US$ 90k anchor no longer trips) and 3 more pre-existing
  tests adapted the same day (the full-redemption sweep, the emergency
  close with zero supply and the unpause-reopening test now rebalance
  before the new deposit at the moved price).

- [x] Token vault locked after the first set — done 2026-12-08, decided by
  the project owner's delegation to Muse: `BTCDown.setVault` reverts `VaultAlreadySet`
  on any second call, so the owner cannot redirect minting to another vault
  and mint unbacked DOWN; a vault upgrade means deploying a new token +
  vault pair. 1 new test (`testSetVaultTravaAposPrimeiroSet`, guard verified
  by temporarily removing the lock); suite at the time: 92 tests offline,
  94 with the Arbitrum RPC.

## Phase 2 — Real adapter

> **Gate (2026-12-10):** Phase 2 does not start until the project owner decides
> the §10 out-of-the-box package first, then Teses 1, 4 and 7 — in that order
> (see `DECISOES_TESES_1_4_7.md`, local decision material). Deciding Tese 1
> before the package would pay for the most expensive redesign and then throw
> it away if the package is accepted, since the package dispenses Tese 1.
> In particular, the venue order below is **not** settled: the list reads
> "GMX first, Hyperliquid as alternative", but the Tese 4 decision material
> (question 5) keeps the venue open — GMX first means full async execution
> (heavy Tese 4), Hyperliquid first (Tese 14) shrinks the async problem to
> ~1 block and makes the reconciliation a cheap check. Deciding the Tese 4
> mechanism before the venue would size the solution for the worst case
> without knowing whether it exists. Likewise, the async-execution form
> (revert / pause / hold, Tese 4 question 2) and the keeper gap (question 6)
> are Phase 2 design decisions, not settled here.

- [ ] Implement the GMXAdapter (TODOs listed in
  `contracts/adapters/GMXAdapter.sol`): orders, position reading,
  PnL with mark price, funding, async execution.
- [ ] Hyperliquid alternative via its own adapter, comparing fees,
  liquidity and latency with GMX. No Hyperliquid adapter exists yet —
  not even a stub (adversarial finding M7, disposed 2026-12-11):
  choosing Hyperliquid first also requires a bridge + margin-account
  custody design and a written fallback if the bridge or the
  centralised sequencer halts, before Phase 2 code; the ~1-block
  execution claim covers execution inside Hyperliquid only, not
  getting margin there or back for BTC redemption.
- [ ] Adapter integration tests on a fork, including order execution
  failure and price gap.
- [ ] Decide the collateral: wBTC or tBTC (or both, with a limit per type).
      tBTC has 18 decimals and the vault only accepts 8-decimal collateral,
      so it can only back DOWN through an 8-decimal wrapper — a direct
      plug-in reverts `WrongDecimals` in the constructor (see WHITEPAPER.md
      §10 item 6).

## Phase 3 — Security and governance

- [ ] Full external audit (vault, token, adapters) and fixing of the
  findings; a second audit after relevant changes.
- [ ] Bug bounty.
- [ ] Governance with timelock: replace the owner with a multisig, then with a DAO;
  fees and parameters with an execution delay.
- [ ] Public on-chain proof of reserves and a dashboard for NAV, short and funding.

## Phase 4 — Public testnet and, only then, mainnet

- [ ] Deploy on Arbitrum testnet, with small amounts and monitoring.
- [ ] Observation period with real rebalances and a public report.
- [ ] Only move to mainnet if: real adapter tested on a fork, audit
  complete, governance with timelock active and exposure limits defined.
- [ ] Launch with a low NAV cap, increasing gradually.

## What this roadmap does not promise

There is no date, expected return, exchange listing, partnership or contracted audit.
Each phase only starts once the previous one is verified.
