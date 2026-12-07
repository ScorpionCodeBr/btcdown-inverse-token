# Good First Issues

Starter tasks for new contributors. Each one is small, well-scoped, and consistent with the project's status: an **educational MVP — no mainnet deploy, no real money**. Pick one, comment on the issue (or open one) saying you're on it, and open a PR when it's done. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the workflow.

> Test function names in `test/BTCDownVault.t.sol` are in Portuguese on purpose — leave them as they are, and name any new test the same way.

## 1. Test: rebalancing while paused must revert

**Why:** `rebalance()` in `contracts/BTCDownVault.sol` is guarded by `whenNotPaused`, but no test pins that behavior in isolation. The only coverage is a comment inside the emergency-close test, where the vault is paused as a side effect.

**Do:**
- In `test/BTCDownVault.t.sol`, add a test that deposits, calls `pause()` as the owner, then expects `rebalance()` to revert, then calls `unpause()` and confirms `rebalance()` works again.
- Follow the style of `testPausaBloqueiaDepositoEResgate`: one behavior per test, explicit numbers in assertions.

**Acceptance criteria:**
- New test passes; `forge test` still reports 0 failures.
- The test fails if `whenNotPaused` is removed from `rebalance()` (verify by temporarily removing it, then restoring it).

**Files:** `test/BTCDownVault.t.sol`, `contracts/BTCDownVault.sol` (read-only reference: `rebalance()`, `pause()`, `unpause()`).

## 2. ~~Test: a zero price from either oracle must revert with `ZeroPrice`~~ — ✅ done 2026-12-07

Tests `testPrecoZeroNaFontePrimariaReverte` and `testPrecoZeroNaFonteSecundariaReverte` in `test/BTCDownVault.t.sol` now pin the guard in `_currentPrice()`: a zero price from either source reverts with `ZeroPrice` on `currentPrice()` and on `deposit()`. Verified that both tests fail if the guard is removed (without it, the secondary-zero case falls into a division-by-zero panic instead of the clear error). Suite is now 40 tests, 0 failures.

**Why (original):** `_currentPrice()` in `contracts/BTCDownVault.sol` reverts `ZeroPrice()` when the primary or the secondary oracle returns 0 — but no test covers it. A zero price slipping through would corrupt every NAV computation downstream.

**Do:**
- In `test/BTCDownVault.t.sol`, add two tests: one with the primary `MockOracle` price set to 0, one with the secondary set to 0. Each should expect a revert with `BTCDownVault.ZeroPrice.selector` when calling a price-dependent function (e.g. `currentPrice()`).
- Check how `testDivergenciaAcimaDe1PorCentoReverte` sets the mock prices and mirror that setup.

**Acceptance criteria:**
- Both new tests pass; `forge test` still reports 0 failures.
- Each test fails if the corresponding `if (price == 0) revert ZeroPrice();` line is removed (verify by temporarily removing it, then restoring it).

**Files:** `test/BTCDownVault.t.sol`, `contracts/BTCDownVault.sol` (read-only reference: `_currentPrice()`), `contracts/mocks/MockOracle.sol`.

## 3. Simulation: add scenario 6 — BTC rises 100% in one day

**Why:** the whitepaper and `docs/RISKS.md` say a 100% rise in one period without rebalancing zeroes the NAV and the vault becomes terminal. The simulation covers 5 scenarios but not this one, so the most extreme documented case has no runnable number behind it.

**Do:**
- In `simulation/simulate.py`, add a 6th scenario: BTC US$ 90,000 → US$ 180,000 in one day, no rebalance before the move. Print the NAV, DOWN price, and redemption, and state in the output that the NAV is zero.
- Update `simulation/README.md`: describe the new scenario with its expected numbers, and note that the scenario documents the terminal-vault case from `docs/RISKS.md` §1.
- Keep the script standard-library-only, and keep the end-of-script self-check green.

**Acceptance criteria:**
- `python3 simulation/simulate.py` prints all 6 scenarios, saves `simulation/results.csv`, and exits successfully.
- The README numbers match the script output exactly.

**Files:** `simulation/simulate.py`, `simulation/README.md`.

## 4. Simulation: model funding as an optional parameter

**Why:** `simulation/README.md` lists funding as a limitation — the simulation doesn't model it — while the vault settles funding in wBTC on every operation. A funding parameter turns "funding erodes the NAV" from a sentence into a number.

**Do:**
- In `simulation/simulate.py`, add an optional funding-rate parameter (e.g. a daily rate in basis points, default 0 so existing scenarios are unchanged). Apply it to the NAV in the daily loop and show its effect in at least one scenario.
- Update `simulation/README.md`: document the parameter, give one worked example (e.g. −10 bps/day for 10 days), and update the Limitations section to say funding is now modeled optionally rather than not at all.

**Acceptance criteria:**
- With the default (0), all existing scenario numbers are unchanged.
- With a non-zero funding rate, the NAV moves in the expected direction and the README example matches the script output.
- The script stays standard-library-only; the end-of-script self-check stays green.

**Files:** `simulation/simulate.py`, `simulation/README.md`.

## 5. Add a CI workflow that runs the tests and the simulation

**Why:** there is no CI workflow (`.github/workflows/` doesn't exist), so nothing verifies a PR automatically, and the README can't carry an honest build badge. This is the task that unlocks that badge.

**Do:**
- Add `.github/workflows/test.yml` (GitHub Actions): on push and pull requests, install Foundry, install dependencies, run `forge test`, and run `python3 simulation/simulate.py`.
- Pin the Foundry version used (1.10.1 or newer) and keep the workflow to the two checks above — no deploys, no secrets, no mainnet.
- After this lands, a follow-up PR can add the build badge to the README; do not add the badge in this PR, since it only becomes honest once the workflow exists on `main`.

**Acceptance criteria:**
- The workflow file is valid YAML and uses only public actions with pinned versions.
- `forge test` and `python3 simulation/simulate.py` both pass locally as the workflow would run them.
- No secrets, RPC URLs, or API keys anywhere in the workflow.

**Files:** `.github/workflows/test.yml` (new).

## 6. Format the code with `forge fmt`

**Why:** `forge fmt --check` currently reports diffs (e.g. in `contracts/adapters/GMXAdapter.sol`). Clean formatting makes every future diff easier to review.

**Do:**
- Run `forge fmt`, then run `forge test` to confirm nothing changed in behavior.
- Commit only the formatting changes — no logic edits, no renames, no comment rewrites in the same PR.

**Acceptance criteria:**
- `forge fmt --check` reports no diffs.
- `forge test` still reports 40 passed, 0 failed (or the current count, if other PRs landed first — say so in the PR).

**Files:** whatever `forge fmt` touches (currently at least `contracts/adapters/GMXAdapter.sol`).

## 7. Fork test on Arbitrum with real wBTC and Chainlink oracle (medium)

**Why:** `docs/ROADMAP.md` Phase 1 lists this as the remaining hardening step before any public testnet, and every test today runs against mocks. A fork test checks the vault against the real token and the real oracle interface.

**Do:**
- Add a fork test file (e.g. `test/BTCDownVaultFork.t.sol`) that runs against an Arbitrum RPC URL taken from an environment variable (e.g. `ARBITRUM_RPC_URL`), using the real wBTC address and Chainlink BTC/USD feed.
- The test must **skip cleanly when the variable is unset**, so `forge test` still passes with no RPC URL and no network access. Never commit an RPC URL or API key.
- Start with one behavior: deposit with the real wBTC and the real oracle price, and assert the minted DOWN matches the NAV formula. More behaviors can follow in later PRs.

**Acceptance criteria:**
- `forge test` passes with no RPC URL set (fork test skipped).
- With `ARBITRUM_RPC_URL` set, the fork test runs and passes.
- No secrets committed; `docs/ROADMAP.md` Phase 1 checkbox for this item can be marked done in the PR.

**Files:** `test/BTCDownVaultFork.t.sol` (new), `docs/ROADMAP.md`.

---

## Bigger than a first issue?

The real GMX v2 / Hyperliquid adapter (`contracts/adapters/GMXAdapter.sol`, TODOs 1–10) is the project's biggest gap and is **not** a starter task — but if you want to take a piece of it, open an issue first and propose a slice (e.g. one TODO with a fork test). The keeper for daily rebalancing (Chainlink Automation or Gelato) is the same: discuss before building. See `docs/ROADMAP.md` Phases 1–2.
