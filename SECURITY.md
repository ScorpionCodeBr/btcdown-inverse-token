# Security Policy

## Status

BTCDOWN Inverse is an **educational MVP, not audited**. Do not deploy it on mainnet and do not use real money with it. There is no bug bounty — yet; see `docs/ROADMAP.md` Phase 3.

## Reporting a vulnerability

**Do not open a public issue for a vulnerability.** A public issue tells an attacker before users can protect themselves.

Instead, report it privately through one of these channels:

1. **GitHub private vulnerability reporting** (preferred): on the repository page, go to **Security → Report a vulnerability**. This creates a private advisory visible only to maintainers.
2. If that is unavailable, open an issue titled `SECURITY: contact requested` with **no details** about the vulnerability, and a maintainer will tell you where to send the report.

Include in your report:

- A description of the vulnerability and which contract/function it affects.
- Steps to reproduce (a Foundry test is ideal; a written sequence is fine).
- The impact you see: who loses what, and under which conditions.
- Whether you believe it is already being exploited, if you have any evidence.

## What happens next

- We will acknowledge your report within **7 days**.
- We will assess it, fix it, add a regression test, and publish the fix. The fix and the test will credit you unless you ask to stay anonymous.
- We will not disclose the details publicly until a fix is available.

## Scope

In scope: `contracts/` (vault, token, adapters, interfaces, mocks as used by tests), `script/Deploy.s.sol`, and the economic assumptions documented in `docs/ECONOMICS.md` and `docs/RISKS.md` when a flaw in them puts funds at risk.

Out of scope: the Python simulation (it models math, not funds), documentation typos, and social-engineering or phishing reports unrelated to the contracts.

## Known risks — read first

Before reporting, check [`docs/RISKS.md`](docs/RISKS.md). The following are **known and documented**, not new vulnerabilities:

- DOWN can go to zero if BTC rises a lot (by design).
- Volatility decay in sideways markets (−8.77% over 10 days in the simulated scenario).
- Negative perp funding erodes the NAV.
- The GMX adapter is a stub; the owner is centralized in the MVP; there is no TWAP — the vault uses spot price with 1-hour freshness and a 1% divergence limit between the two oracle sources.
- wBTC custody risk (BitGo) and tBTC bridge risk.

A report that shows one of these risks is *worse than documented*, or exploitable in a way the docs don't describe, is still welcome — that is new information.
