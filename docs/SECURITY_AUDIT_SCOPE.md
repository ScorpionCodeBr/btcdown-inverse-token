# External Security Audit Scope — BTCDOWN Inverse Token (V2)

This dossier prepares `btcdown-inverse-token` for an independent third-party smart-contract audit prior to any real-value deployment.

## 1. Automated Pre-Audit Coverage (Verified in CI)
- **Live local EVM E2E testnet (`script/runbook_e2e.sh`):** Spins up a fresh `anvil` chain, deploys V2 contracts via `DeployV2.s.sol`, mints mock USDC, queues deposits, advances epochs, simulates a −50% BTC drop, verifies NAV/price math, and settles full redemptions.
- **High-iteration Foundry fuzzing:** `forge test --fuzz-runs 500` on pinned Foundry `1.10.1` + OpenZeppelin `v5.0.2`.
- **Trail of Bits Slither static analysis:** Scans all production contracts (36 contracts) on every push, uploading `btcdown-slither-audit-report` and failing closed on any High-severity finding (`reentrancy-balance` delta checks in `VaultFlowsLib.claim` and `VaultAccountingLib.rebalanceCashInternal` are verified guarded by OpenZeppelin `nonReentrant` on all `BTCDownVaultV2` external entrypoints).
- **Static analysis (Python):** Simulation scanned via `bandit -r simulation/ -lll`.

## 2. In-Scope Contracts & Core Invariants
- `contracts/` (V2 vault, DOWN ERC-20 token, oracle/venue adapter interfaces, weekly epoch batching).
- **Critical invariants for auditors:**
  1. Conservation of collateral across deposit/redemption epochs (no unbacked minting).
  2. Strict oracle & venue mark freshness checks (stale prices must revert settlement).
  3. 1x inverse exposure accounting under extreme volatility (±50% to ±90% single-epoch moves).
  4. Non-custodial keeper/crank bounds and protection against sandwich/front-running across epoch boundaries.

## 3. Zero-Cost & Grant-Funded Audit Pathways
- **Open-source security grants:** [OSTIF](https://ostif.org/), [OpenSats](https://opensats.org/apply), [Gitcoin Grants](https://grants.gitcoin.co/).
- **Community audit contests / peer review:** [Code4rena](https://code4rena.com/), [Sherlock](https://www.sherlock.xyz/), [Cantina](https://cantina.xyz/), or public bug bounty via [Immunefi](https://immunefi.com/) once deployed on a public EVM testnet (e.g., Sepolia / Arbitrum Sepolia).
