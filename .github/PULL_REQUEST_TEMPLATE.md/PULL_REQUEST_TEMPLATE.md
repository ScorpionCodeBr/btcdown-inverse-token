## What this PR does

## Why

Link the issue it closes, if any: Closes #

## What I verified

- [ ] `forge test` passes (paste the result: ___ passed, ___ failed)
- [ ] `forge fmt --check` passes
- [ ] `python3 simulation/simulate.py` passes (only if the simulation changed)
- [ ] Docs updated (only if behavior or limits changed)

## Scope check

- [ ] No mainnet deploy, no real-money flow added
- [ ] No safety check weakened (oracle freshness, 1% divergence, pause, `NavZero`) — or the trade-off is discussed in the issue
- [ ] No identifier renamed (contract/function/event/error/variable names) unless the PR says so
- [ ] No new dependency added — or the reason is stated above

## Notes for the reviewer

Anything surprising, any trade-off, anything you are unsure about.
