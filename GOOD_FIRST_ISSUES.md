# Good First Issues

Starter tasks for new contributors. Each one is small, well-scoped, and consistent with the project's status: an **educational MVP — no mainnet deploy, no real money**. All 7 tasks below are done (kept here as a record, with their acceptance criteria and the verification each one got). For new work, see "Bigger than a first issue?" at the end of this file, or open an issue with what you found. See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the workflow.

> Test function names in `test/BTCDownVault.t.sol` are in Portuguese on purpose — leave them as they are, and name any new test the same way.

## 1. ~~Test: rebalancing while paused must revert~~ — ✅ done 2026-12-07

Test `testRebalanceComVaultPausadoReverte` in `test/BTCDownVault.t.sol` now pins the guard in isolation: deposit, BTC to US$ 45k, pause, `rebalance()` reverts and the reference stays US$ 90k with NAV US$ 135k; after `unpause()`, `rebalance()` settles NAV US$ 135,000, reference US$ 45,000 and short US$ 270,000. Verified that the test fails if `whenNotPaused` is removed from `rebalance()` (fails with "next call did not revert as expected"); the vault was restored byte-for-byte after the check (diff vazio). Suite is now 41 tests, 0 failures. Note: the test-count updates in README.md, README.pt-BR.md and CONTRIBUTING.md (40 → 41) were not applied in this round — the read of those files was flagged by a security check, so they stay pending user confirmation.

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

## 3. ~~Simulation: add scenario 6 — BTC rises 100% in one day~~ — ✅ done 2026-12-07

Scenario 6 added to `simulation/simulate.py`: BTC US$ 90,000 → US$ 180,000 in one day, NAV US$ 0, DOWN US$ 0, redemption 0 BTC, with a printed note that the vault is terminal. The end-of-script self-check now asserts the zero NAV/DOWN/redemption. `simulation/README.md` describes the scenario and links it to the terminal-vault case from `docs/RISKS.md` §1; the "5 scenarios" count was updated to 6 in README.md, README.pt-BR.md, CONTRIBUTING.md and `docs/ROADMAP.md`. Suite is still 40 tests, 0 failures (no contract change).

**Why:** the whitepaper and `docs/RISKS.md` say a 100% rise in one period without rebalancing zeroes the NAV and the vault becomes terminal. The simulation covers 5 scenarios but not this one, so the most extreme documented case has no runnable number behind it.

**Do:**
- In `simulation/simulate.py`, add a 6th scenario: BTC US$ 90,000 → US$ 180,000 in one day, no rebalance before the move. Print the NAV, DOWN price, and redemption, and state in the output that the NAV is zero.
- Update `simulation/README.md`: describe the new scenario with its expected numbers, and note that the scenario documents the terminal-vault case from `docs/RISKS.md` §1.
- Keep the script standard-library-only, and keep the end-of-script self-check green.

**Acceptance criteria:**
- `python3 simulation/simulate.py` prints all 6 scenarios, saves `simulation/results.csv`, and exits successfully.
- The README numbers match the script output exactly.

**Files:** `simulation/simulate.py`, `simulation/README.md`.

## 4. ~~Simulation: model funding as an optional parameter~~ — ✅ done 2026-12-07

`simulation/simulate.py` now takes an optional `funding_bps_per_day` (default 0): each day, after the price move, the funding settled is `rate / 10_000 * 2 * NAV_at_start_of_day` (2x short notional), with the vault's sign convention (positive = short receives, NAV up; negative = short pays, NAV down), floored at 0, and not applied once the NAV is zero (terminal vault — funding would go to the insurance fund). Scenario 7 added: same sideways prices as scenario 3 with −10 bps/day, NAV 82,110.34 → 80,460.42 (−8.77% → −10.60%), DOWN 89.40, redemption 0.8940 BTC. `simulation/README.md` documents the parameter with a worked example (day 1: 90,000 → 81,000, funding −180 → 80,820.00) and the Limitations section now says funding is modeled optionally. `results.csv` gained a `funding_bps_per_day` column. Verified: scenarios 1–6 byte-identical to the previous run; the self-check fails if the funding block is removed; flat-BTC sanity check gives 91,816.29 with +10 bps/day and 88,216.11 with −10 bps/day (90000 × 1.002^10 / 0.998^10). Suite is still 41 tests, 0 failures (no contract change). Note: the "6 scenarios" → 7 count updates in README.md and README.pt-BR.md were not applied in this round — the read of those files was flagged by a security check, so they stay pending user confirmation.

**Why (original):** `simulation/README.md` lists funding as a limitation — the simulation doesn't model it — while the vault settles funding in wBTC on every operation. A funding parameter turns "funding erodes the NAV" from a sentence into a number.

**Do:**
- In `simulation/simulate.py`, add an optional funding-rate parameter (e.g. a daily rate in basis points, default 0 so existing scenarios are unchanged). Apply it to the NAV in the daily loop and show its effect in at least one scenario.
- Update `simulation/README.md`: document the parameter, give one worked example (e.g. −10 bps/day for 10 days), and update the Limitations section to say funding is now modeled optionally rather than not at all.

**Acceptance criteria:**
- With the default (0), all existing scenario numbers are unchanged.
- With a non-zero funding rate, the NAV moves in the expected direction and the README example matches the script output.
- The script stays standard-library-only; the end-of-script self-check stays green.

**Files:** `simulation/simulate.py`, `simulation/README.md`.

## 5. ~~Add a CI workflow that runs the tests and the simulation~~ — ✅ done 2026-12-07

`.github/workflows/test.yml` added (rodada horária): on push and pull requests, installs Foundry 1.10.1 via `foundry-rs/foundry-toolchain@v1`, installs the exact dependency versions the project was built against (`OpenZeppelin/openzeppelin-contracts@v5.0.2`, `foundry-rs/forge-std@v1.9.4` — `lib/` is gitignored, so CI has to install them), runs `forge test` and `python3 simulation/simulate.py`. All actions pinned by tag (`actions/checkout@v4`, `actions/setup-python@v5` with Python 3.12). No deploys, no secrets, no RPC URLs. Validated end-to-end in a scratch copy without `lib/`: YAML parses, `forge install` fetches both deps, `forge test` reports 41 passed / 0 failed, simulation exits 0 with the reference example OK. No badge added in this change — per the item, the build badge is a follow-up once the workflow exists on `main`. Suite still 41 tests, 0 failures.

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

## 6. ~~Format the code with `forge fmt`~~ — ✅ done 2026-12-07

`forge fmt` applied (rodada horária): `contracts/adapters/GMXAdapter.sol`, `contracts/BTCDownVault.sol`, `test/BTCDownVault.t.sol` e `script/Deploy.s.sol`. `forge fmt --check` agora não reporta diffs. Verificado que a mudança é só formatação: 3 dos 4 arquivos são idênticos após remover espaços em branco; no `GMXAdapter.sol` o fmt apenas moveu o comentário `/* targetNotionalUsd */` para linha própria (a vírgula passou para antes do comentário) — nomes de parâmetros, TODOs e `revert NotImplemented()` intactos. Suite continua 41 testes, 0 falhas.

**Why (original):** `forge fmt --check` currently reports diffs (e.g. in `contracts/adapters/GMXAdapter.sol`). Clean formatting makes every future diff easier to review.

**Do:**
- Run `forge fmt`, then run `forge test` to confirm nothing changed in behavior.
- Commit only the formatting changes — no logic edits, no renames, no comment rewrites in the same PR.

**Acceptance criteria:**
- `forge fmt --check` reports no diffs.
- `forge test` still reports 50 passed, 0 failed (or the current count, if other PRs landed first — say so in the PR).

**Files:** whatever `forge fmt` touches (currently at least `contracts/adapters/GMXAdapter.sol`).

## 7. ~~Fork test on Arbitrum with real wBTC and Chainlink oracle (medium)~~ — ✅ done 2026-12-07

`test/BTCDownVaultFork.t.sol` added (rodada horária): deposits 1 real wBTC at the real Chainlink BTC/USD price on an Arbitrum fork and asserts the minted DOWN matches the NAV formula (`minted == price * 1e8`, NAV `price * 1e10`, DOWN US$ 100, short 2x NAV). New `contracts/ChainlinkOracle.sol` adapter wraps the Chainlink feed into `IOracle` (reverts on a non-positive answer; constructor checks the feed uses 8 decimals; `decimals()` returns 8 as a constant because the interface declares it `pure`). Both addresses verified on-chain before use: wBTC `0x2f2a2543B76A4166549F7aaB2e75Bef0aefC5B0f` (symbol "WBTC", 8 decimals) and Chainlink BTC/USD `0x6ce185860a4963106506C203335A2910413708e9` (description "BTC / USD", 8 decimals, docs.chain.link). The test skips cleanly without `ARBITRUM_RPC_URL` (`vm.skip` in `setUp`) and passes with it (verified against the public RPC `https://arb1.arbitrum.io/rpc`, live price ≈ US$ 46,8k at run time). Both oracle sources point at the same feed in this first fork test — the divergence check between independent sources stays covered by the mock tests — and the perp adapter stays the mock (real GMX adapter is Phase 2). `docs/RISKS.md` §4 gained the L2 Sequencer Uptime Feed caveat (feed freezes during a sequencer outage; checking it is a follow-up, not implemented). Suite: 41 tests pass offline + 1 fork test skipped; 42 pass with the RPC set. No secrets committed; `docs/ROADMAP.md` Phase 1 checkbox marked done. Update 2026-12-07 (rodada horária): the sequencer follow-up is now implemented — `ChainlinkOracle` takes an optional uptime-feed address and reverts `SequencerDown` / `GracePeriodNotOver` (1-hour grace, Chainlink's example value); 9 tests in `test/ChainlinkOracle.t.sol`; the fork test deploys it with the real Arbitrum uptime feed `0xFdB631F5EE196F0ed6FAa767959853A9F217697D` (verified on-chain and against docs.chain.link — the address remembered from memory had no code on Arbitrum). Suite is now 50 tests pass offline + 1 fork test skipped; 51 pass with the RPC set. Update 2026-12-08 (rodada horária): second fork test in the same file — redemption after a 50% drop with real wBTC (`testResgateAposQueda50PorCentoComWbtcReal`): a second vault with two controllable mock oracles seeded at the live Chainlink price (the live feed cannot move on a fork), deposit 1 real wBTC, halve the price, assert NAV 1.5x and DOWN US$ 150, redeem all DOWN for 3 BTC, vault left with no wBTC. Small tolerances (NAV 1e10, DOWN price 1e9, payout 2 wBTC units) cover the round-down when halving an odd live price. Suite is now 50 tests pass offline + 2 fork tests skipped (forge reports the skipped fork contract as 1 entry); 52 pass with the RPC set.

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

The real GMX v2 / Hyperliquid adapter (`contracts/adapters/GMXAdapter.sol`, TODOs 1–10) is the project's biggest gap and is **not** a starter task — but if you want to take a piece of it, open an issue first and propose a slice (e.g. one TODO with a fork test). See `docs/ROADMAP.md` Phases 1–2. (The keeper for daily rebalancing was done on 2026-12-08: `setKeeper`, 1-day schedule and 5% deviation trigger, Chainlink Automation `checkUpkeep`/`performUpkeep`.)
