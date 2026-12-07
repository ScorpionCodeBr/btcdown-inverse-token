# Roadmap — BTCDOWN Inverse

## Phase 0 — Skeleton (this delivery, complete)

- Whitepaper, README and docs on architecture, economics, risks and roadmap.
- Contracts: DOWN, vault, interfaces, functional MockPerpAdapter,
  GMXAdapter as a stub, oracle and wBTC mocks.
- Foundry tests covering mint, redemption, NAV after -50% and +50%,
  rebalancing, pause and fee.
- Python simulation with the 5 scenarios, verified numbers.
- Foundry deploy script (testnet/local, no mainnet).

## Phase 1 — Harden the MVP (before any public testnet)

- [x] Install OpenZeppelin and run `forge build` and `forge test` —
  done on 2026-12-07: Foundry 1.10.1 installed, `forge build` OK,
  `forge test` with 28 tests and 0 failures.
- [ ] Fork tests on Arbitrum with real wBTC and Chainlink oracle.
- [x] Second price source (Pyth) and automatic pause if the divergence
  between sources exceeds 1% — done on 2026-12-07: the vault reads two sources
  (`oracle` + `secondaryOracle`), reverts `PriceDivergence` above 1%
  (strict limit, exactly 1% is accepted) and `StalePrice` if either source
  becomes stale; 4 new tests, `forge test` with 35 tests and 0 failures.
- [ ] Decentralized keeper (Chainlink Automation or Gelato) for
  daily rebalancing, with a price-deviation limit to rebalance
  outside the schedule too.
- [ ] Limits: maximum deposit per address at the start, total NAV cap,
  pause circuit-breaker for a daily BTC move above a threshold.

## Phase 2 — Real adapter

- [ ] Implement the GMXAdapter (TODOs listed in
  `contracts/adapters/GMXAdapter.sol`): orders, position reading,
  PnL with mark price, funding, async execution.
- [ ] Hyperliquid alternative via its own adapter, comparing fees,
  liquidity and latency with GMX.
- [ ] Adapter integration tests on a fork, including order execution
  failure and price gap.
- [ ] Decide the collateral: wBTC or tBTC (or both, with a limit per type).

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
