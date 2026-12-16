# Contributing to BTCDOWN Inverse

Thanks for helping build the first self-custodied inverse bitcoin token. This is an educational MVP: contributions that make the math clearer, the tests stronger, and the risks more honest are the most valuable ones.

## Ground rules

- **No real money, no mainnet.** Everything here is a simulation or a testnet/local deploy. Never propose a change that puts real funds at risk, and never deploy to mainnet.
- **Real data only in tests that claim it.** The Foundry tests use mocks; the simulation uses fixed scenarios. Don't present mock results as market results.
- **Don't inflate claims.** If a change improves a number, show the number. If it doesn't, say so. The bad numbers stay in the repo along with the good ones.
- **Small PRs, one task each.** A PR that does one thing well gets reviewed faster than a PR that does five things.
- **American English** in code, comments, docs, and PRs. Portuguese lives only in `README.pt-BR.md`.
- **Don't rename identifiers** (contract, function, event, error, and variable names) unless the PR's whole point is a rename and it says so up front — external tooling and the docs reference them.

## Quickstart

```bash
git clone https://github.com/ScorpionCodeBr/btcdown-inverse-token.git
cd btcdown-inverse-token
python3 simulation/simulate.py   # no install needed, prints 169 scenarios
forge install --no-git --shallow OpenZeppelin/openzeppelin-contracts@v5.0.2 foundry-rs/forge-std@v1.9.4
forge test                        # expect: 251 passed, 0 failed, 1 skipped (2 fork tests need ARBITRUM_RPC_URL; with it set, 253 passed)
```

Requires Python 3 (stdlib only) and [Foundry](https://getfoundry.sh) (forge 1.10.1 or newer).

## Where to start

- **New here?** The starter tasks in [`GOOD_FIRST_ISSUES.md`](GOOD_FIRST_ISSUES.md) are all done — the file keeps them as a record, with their acceptance criteria. For new work, open an issue with what you found by running the tests, or propose a slice of the real GMX/Hyperliquid adapter (see [`docs/ROADMAP.md`](docs/ROADMAP.md) Phase 2).
- **Bigger work?** Read [`docs/ROADMAP.md`](docs/ROADMAP.md) first. Phase 1 (harden the MVP) and Phase 2 (real GMX/Hyperliquid adapter) are where the project needs help most.
- **Found a bug or a flaw in the math?** Open an issue first if the fix isn't obvious — a wrong-model discussion is more useful before code than after.

## Workflow

1. Fork the repo and create a branch from `main`: `git checkout -b <short-descriptive-name>`.
2. Make the change. Add or update tests for any behavior change; update the docs when the behavior or the limits change.
3. Run the checks before pushing:
   ```bash
   forge fmt --check   # formatting; run `forge fmt` to fix
   forge test          # all tests must pass
   python3 simulation/simulate.py   # if you touched the simulation
   ```
4. Open a pull request against `main` using the PR template. Describe what changed, why, and what you verified. Link the issue it closes, if any.
5. One reviewer approval is enough for small PRs; larger changes (vault logic, adapter, economics) may ask for a second look.

## Tests

- Tests live in `test/` (Foundry, forge-std) — five files, not one:
  `BTCDownVault.t.sol` (107 tests: vault, NAV, fees, funding, keeper,
  limits, circuit breaker), `ChainlinkOracle.t.sol` (13 tests: sequencer
  uptime feed), `BTCDownVaultFork.t.sol` (2 tests on an Arbitrum fork,
  skipped without `ARBITRUM_RPC_URL`), `Deploy.t.sol` (1 test: deploy
  script) and `GMXAdapter.t.sol` (10 tests: stub fail-closed). Total:
  131 pass offline, 0 failures, 1 skipped; 133 with the RPC set
  (last verified 2026-12-10).
- Test function names are in Portuguese — that is intentional; leave them as they are.
- New tests should follow the existing style: one behavior per test, explicit numbers in assertions (`assertEq` with a message explaining the expected value), and mocks from `contracts/mocks/` rather than real mainnet addresses.
- Fork tests (Arbitrum, real wBTC/Chainlink) are welcome but must be opt-in: guard them so `forge test` still passes with no RPC URL set (skip when the env var is absent), and never commit an RPC URL or API key.

## Simulation

- `simulation/simulate.py` uses only the Python standard library — keep it that way so anyone can run it with no install.
- The script self-checks scenarios 1 and 2 against the reference example at the end. If you add a scenario, add its expected numbers to `simulation/README.md` and keep the self-check green.
- The simulation does not model fees, funding, slippage, or execution failure. If you add one of those, say so explicitly in `simulation/README.md` under Limitations (and remove it from the list).

## Style

- Solidity 0.8.20, OpenZeppelin 5.0.2. Run `forge fmt` before committing.
- NatSpec on every public/external function and on every error and event.
- Comments explain *why*, not *what* — the code already says what it does.

## What we will not merge

- Mainnet deploy scripts or instructions, real-money flows, or anything that moves real funds.
- Price or return claims without a reproducible run (simulation output or test) behind them.
- New dependencies without a reason stated in the PR (the simulation stays stdlib-only; the contracts stay on OpenZeppelin + forge-std).
- Changes that weaken a safety check (oracle freshness, 1% divergence, pause, `NavZero`) without an issue and a design discussion first.

## Code of conduct

Be direct, be honest, and be kind about it. See [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md). Criticism of the model is welcome — personal attacks are not.

## Questions?

Open an issue with the `question` label, or ask in a PR discussion. There are no stupid questions about a vault that can go to zero — asking is how it stays safe.
