# BTCDOWN Inverse (DOWN)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/ScorpionCodeBr/btcdown-inverse-token)](https://github.com/ScorpionCodeBr/btcdown-inverse-token/stargazers)

🇧🇷 Versão em português: [README.pt-BR.md](README.pt-BR.md)

**Short bitcoin from your own wallet — no exchange account, no margin, no liquidation call at 3 a.m.**

DOWN is an ERC-20 token that targets -1x the daily return of BTC. You buy it, hold it in self-custody like any crypto, and a vault does the shorting for you. It rises when BTC falls and falls when BTC rises. Backed by BTC (wBTC/tBTC) in a vault, with redemption always in BTC.

> **Status: educational MVP, not audited. Do not deploy on mainnet and do not use real money.**
>
> **Disclaimer: we believe in the power of bitcoin.** BTCDOWN is not rooting for BTC to fall — it uses the window of a fall to build cash and buy bitcoin on the dip, as soon as a rise is perceived. In other words: we use the falls to increase our bitcoin stock.

## Quickstart — under 5 minutes

```bash
git clone https://github.com/ScorpionCodeBr/btcdown-inverse-token.git
cd btcdown-inverse-token

# 1. See the math: 7 scenarios, no install needed
python3 simulation/simulate.py

# 2. Run the test suite (needs Foundry: https://getfoundry.sh)
forge install OpenZeppelin/openzeppelin-contracts@v5.0.2
forge test
```

Expected output: the simulation prints all 7 scenarios and saves `simulation/results.csv`; the tests report **95 passed, 0 failed, 1 skipped** (the skipped entry is the Arbitrum fork contract — 2 fork tests — which needs `ARBITRUM_RPC_URL`; with it set, 97 passed) (last verified 2026-12-08, Foundry 1.10.1, OpenZeppelin 5.0.2, forge-std 1.9.4).

## What it is

- A tokenized -1x daily inverse of BTC: hold DOWN, get the opposite of BTC's daily move.
- A vault that holds BTC as margin for a perpetual short of 2x the NAV — 2x, not 1x, because the BTC collateral is already long 1x, so the net is +1 − 2 = −1.
- Redemption always in BTC: burn DOWN, receive NAV divided by the BTC price.
- Open source with no hidden owner and no promise of return.

## What it is not

- **Not a savings product.** In a sideways, volatile market DOWN decays: −8.77% over 10 days in the simulated scenario, even with BTC ending at the same price.
- **Not safe from going to zero.** If BTC rises a lot, DOWN can go to zero. A 100% rise in one period without rebalancing zeroes the NAV; daily rebalancing shrinks that window to a single day, but does not eliminate it.
- **Not audited, not production-ready.** The real perp adapter (GMX/Hyperliquid) is still a stub, the owner is centralized in the MVP, and there is no TWAP: the vault uses the primary oracle's spot price, with 1-hour freshness and a maximum 1% divergence between the two price sources.
- **Not financial advice, and not a bet against bitcoin.** See the disclaimer above.

## Why this matters

| | Short on an exchange | DOWN |
|---|---|---|
| Where the position lives | Exchange account | Your wallet |
| Who can freeze it | The exchange | Nobody, it's an ERC-20 |
| Margin and liquidation | You manage it | The vault manages it |
| Needs an account | Yes | No, just a wallet |
| Transferable | No | Yes, like any token |

You don't need to know how to trade perps to hold a bearish thesis. And you can hold that thesis for weeks or months without trading every day: in a steady fall the token compounds in your favor — BTC −10% a day for 10 days takes the NAV to +159.37% in the simulation. But be honest with yourself: in a sideways, volatile market it has decay, and if BTC rises a lot DOWN can go to zero. It's a bet, not savings — and the bad numbers are in this repo along with the good ones.

## How it works in 1 paragraph

You deposit BTC into the vault and receive DOWN. The vault uses that BTC as margin to hold a perpetual short of 2x the NAV. The price of DOWN is the vault's NAV divided by the supply, and redemption is always in BTC: burn DOWN and receive NAV divided by the BTC price. At each settlement the short's PnL and the accrued funding are settled in wBTC in the vault (`settlePnl` and `settleFunding`), so the vault balance tracks the NAV, redemption can be paid, and the mint/redemption price includes funding. Every day the vault rebalances: it realizes the PnL, resets the reference price and readjusts the short to 2x the NAV. Holding idle BTC wouldn't gain from a fall — that's why the backing works as short margin.

## Numerical example

A deposit of 1 BTC at US$ 90,000 mints 900 DOWN at US$ 100 (NAV of US$ 90,000).

| BTC | NAV | DOWN | Redemption |
|---|---|---|---|
| US$ 90,000 | US$ 90,000 | US$ 100 | 1 BTC |
| US$ 45,000 (−50%) | US$ 135,000 | US$ 150 | 3 BTC |
| US$ 135,000 (+50%) | US$ 45,000 | US$ 50 | 0.33 BTC |

If BTC doubled in a single period without rebalancing, the NAV would go to zero. With daily rebalancing that doesn't happen all at once, but the token has volatility decay: with BTC sideways and swinging 10% for 10 days, the NAV falls 8.77% even with BTC ending at the same price. Details and formulas in `WHITEPAPER.md` and `docs/ECONOMICS.md`.

## Repo structure

```
README.md                  this file
README.pt-BR.md            versão em português
WHITEPAPER.md              full whitepaper
GOOD_FIRST_ISSUES.md       starter tasks for new contributors
CONTRIBUTING.md            how to contribute
CODE_OF_CONDUCT.md         community rules
SECURITY.md                how to report a vulnerability
docs/
  ARCHITECTURE.md          architecture and flows
  ECONOMICS.md             formulas, fees, funding, decay
  RISKS.md                 risks, no shortcuts
  ROADMAP.md               phases 0 to 4
contracts/
  BTCDown.sol              ERC-20 DOWN (mint/burn only by the vault)
  BTCDownVault.sol         core: deposit, redeem, NAV, rebalance, pause
  ChainlinkOracle.sol      IOracle adapter over a Chainlink feed (+ L2 sequencer check)
  interfaces/              IOracle, IPerpAdapter
  adapters/
    MockPerpAdapter.sol    simulated perp, functional, for tests
    GMXAdapter.sol         STUB — all functions revert (TODO)
  mocks/                   MockOracle, MockWBTC (tests only)
test/
  BTCDownVault.t.sol       Foundry tests (83 tests)
  ChainlinkOracle.t.sol    sequencer-uptime-feed tests (12 tests)
  BTCDownVaultFork.t.sol   fork tests on Arbitrum (2 tests, skipped without ARBITRUM_RPC_URL)
script/
  Deploy.s.sol             Foundry deploy (testnet/local)
simulation/
  simulate.py              -1x NAV simulation (stdlib only)
  README.md                how to run
  results.csv              simulation output (generated)
foundry.toml  .gitignore  LICENSE (MIT)
```

## How to run the simulation

```bash
python3 simulation/simulate.py
```

It prints the 7 scenarios (50% fall, 50% rise, volatile sideways, prolonged fall, prolonged rise, 100% rise in one day — NAV zero, volatile sideways with funding −10 bps/day) and saves `simulation/results.csv`. The script checks at the end whether scenarios 1 and 2 match the reference example, whether scenario 6 zeroes the NAV, and whether scenario 7 ends below scenario 3 with the expected numbers.

Verified result: 50% fall ⇒ NAV US$ 135,000, DOWN US$ 150, redemption 3 BTC; 50% rise ⇒ NAV US$ 45,000, DOWN US$ 50, redemption 0.33 BTC; volatile sideways for 10 days ⇒ NAV −8.77%; 100% rise in one day ⇒ NAV US$ 0, DOWN US$ 0, redemption 0 BTC (terminal vault); volatile sideways with funding −10 bps/day ⇒ NAV −10.60%, DOWN US$ 89.40, redemption 0.8940 BTC.

## How to run the tests (Foundry)

```bash
forge install OpenZeppelin/openzeppelin-contracts@v5.0.2
forge test
```

The tests cover mint (1 BTC ⇒ 900 DOWN), redemption after a 50% fall (3 BTC) and after a 50% rise (0.33 BTC), NAV after −50% and +50%, rebalancing, pause and the 0.10% fee (a fee above 10 bps reverts `FeeTooHigh`, exactly 10 bps is accepted, and 0 is allowed — the 0.05% floor is policy, not enforced), plus PnL and funding settlement in wBTC (including funding settled on every deposit and redeem), NAV after emergency close, total redemption and orphan funding, insurance-fund reconciliation when the NAV zeroes, redemption burning DOWN directly from the redeemer's balance (no DOWN transfer or allowance to the vault), and the
second price source (divergence above 1% reverts, exactly 1% is accepted, stale secondary source reverts, future timestamp is treated as stale, zero price from either source reverts with `ZeroPrice`), the oracle's own guards (a feed with decimals other than 8 reverts `WrongDecimals` in the constructor, and a zero or negative answer reverts `InvalidAnswer` instead of being cast to a huge uint256), the L2 sequencer check (sequencer down or inside the 1-hour grace period after it recovers reverts `SequencerDown` / `GracePeriodNotOver`, including a future or zero `startedAt`), the exposure limits (a single deposit above `maxDepositUsd` reverts `DepositTooLarge`, a deposit that would take the NAV above `navCapUsd` reverts `NavCapExceeded`, the exact limits are accepted, and lowering the caps never blocks a redemption), and the keeper (only the owner or the keeper set with `setKeeper` can rebalance, `rebalanceNeeded()` is true after 1 day or on a price move above 5% — exactly 5% is not enough — `checkUpkeep` never reverts on a stale price, and a deposit resets the 1-day timer), the circuit breaker (a deposit reverts `CircuitBreakerTripped` while the price moved more than 15% from the reference — exactly 15% does not trip — redemptions are never blocked by it, and a rebalance clears it), and a redemption that would pay out zero wBTC reverts `InsufficientOutput` instead of burning DOWN for nothing, and the zero-address guards (the vault and oracle constructors revert `ZeroAddress` on a zero address, and withdrawing more than the insurance fund holds reverts `InsufficientInsuranceBalance`), and the token's access control (mint/burn only by the vault revert `OnlyVault`, `setVault` only by the owner and reverting `ZeroAddress` on a zero address, and locked after the first set — a second set reverts `VaultAlreadySet`). First run on 2026-12-07 with Foundry 1.10.1, OpenZeppelin 5.0.2 and forge-std 1.9.4: **95 tests, 0 failures, plus 2 fork tests** (real wBTC + real Chainlink price on Arbitrum; the second covers redemption after a 50% drop with real wBTC — deposit 1 wBTC, halve the price, redeem 3 BTC — skipped without `ARBITRUM_RPC_URL`, passes with it). Dependencies in `lib/` (via `forge install`, ignored by git).

## Deploy (testnet/local, never mainnet)

```bash
export WBTC=<address> ORACLE=<address> ORACLE_SECONDARY=<address>
# Optional: KEEPER=<address> MAX_DEPOSIT_USD=<whole USD> NAV_CAP_USD=<whole USD>
forge script script/Deploy.s.sol --rpc-url <url> --broadcast
```

Without `PERP_ADAPTER`, the deploy uses the MockPerpAdapter. Without `KEEPER` / the limits, the deploy leaves the keeper unset (only the owner rebalances) and the vault uncapped — the launch values are a governance decision, not a script default.

## Risk warnings

- DOWN can go to zero if BTC rises a lot.
- Volatility decay in a sideways market: −8.77% over 10 days in the simulated scenario.
- Negative perp funding erodes the NAV.
- Contracts not audited, centralized owner in the MVP, real adapter (GMX / Hyperliquid) still a stub.
- Read `docs/RISKS.md` before any use.

## Contribute in 3 steps

1. **Run it** — `python3 simulation/simulate.py`, then `forge test`. If something fails or confuses you, that is already a useful issue.
2. **Pick a task** — start with [`GOOD_FIRST_ISSUES.md`](GOOD_FIRST_ISSUES.md): small, well-scoped tasks with acceptance criteria and exact file pointers. No need to ask for permission to take one; comment on the issue (or open one) saying you're on it.
3. **Open a PR** — follow [`CONTRIBUTING.md`](CONTRIBUTING.md). Small PRs get reviewed faster; one task per PR.

What's most missing, and where your help changes the game:

- **The real adapter (the biggest gap):** today GMX is just a stub. Implementing the GMX v2 or Hyperliquid adapter is the step that takes the project off paper. This is a large task — see `docs/ROADMAP.md` Phase 2 and the TODOs in `contracts/adapters/GMXAdapter.sol`.
- **Run and harden the tests:** the Foundry tests pass, but they still need expanding, including on an Arbitrum fork.
- **Rebalancing keeper:** done on 2026-12-08 — a decentralized keeper (Chainlink Automation or Gelato) via `setKeeper`, with a 1-day trigger or a price deviation above 5%. The second price source (Pyth) already exists: the vault reverts if the sources diverge by more than 1%.
- **Security review:** read the vault with a critical eye, find a flaw, propose a fix. No external audit exists yet — your review counts. Please report vulnerabilities privately first; see [`SECURITY.md`](SECURITY.md).

You don't need to be an expert in everything. Know Solidity, DeFi, oracles, testing or simulation? There's a task for you. Technical discussion is welcome, and criticism of the model too — if the math is wrong, it's better to discover it now, in public, than later.

## Docs

- [Whitepaper](WHITEPAPER.md) — the full design
- [Architecture](docs/ARCHITECTURE.md) — contracts, flows, deferred decisions
- [Economics](docs/ECONOMICS.md) — formulas, fees, funding, decay
- [Risks](docs/RISKS.md) — read before any use
- [Roadmap](docs/ROADMAP.md) — phases 0 to 4, and what is not promised
- [Simulation](simulation/README.md) — how to run and extend the model
