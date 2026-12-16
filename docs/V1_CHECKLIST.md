# v1.0 closing checklist — BTCDOWN (adopted design)

Denominator: v1.0 reachable with code, documentation, simulation and
labelled emulation only ("só nós e código"). Real venue, audit, testnet,
mainnet, real money and external actors are post-v1.0 limits, never gates.

## Done against the emulated venue
- [x] USDC collateral, 1x short, weekly batching, lazy settlement
      (`BTCDownVaultV2`, docs/REDESIGN_USDC_1X.md, docs/WEEKLY_BATCH.md)
- [x] Maker execution by deviation, async ladder, notional reconciliation
      gate incl. bucket-sum and known-orders (docs/MAKER_EXECUTION.md,
      docs/RECONCILIATION_GATE.md)
- [x] Insurance fund (25% fee split), depeg deposit pause (q<0.98),
      opt-in BTC exit swap — mechanisms shipped, values council-adopted
- [x] Parameter calibration in labelled emulation (docs/CALIBRATION.md)
- [x] Win-in-the-fall / stop-in-the-rise intelligence measured vs pure
      weekly -1x incl. whipsaw/funding (docs/INTELLIGENCE.md), implemented
      opt-in and off by default, async maker resize, crank cadence in
      docs/RUNBOOK_V2.md
- [x] Multi-week end-to-end acceptance, pure and intelligence-enabled
      (docs/ACCEPTANCE.md)
- [x] Local operational package: DeployV2 (anti-mainnet guard) + runbook
- [x] Five sub-decisions adopted by decision council: stop-only
      intelligence, 10% band, depeg pause q<0.98, stablecoin payout,
      25% insurance split (docs/OWNER_DECISIONS.md)
- [x] Docs consistency sweep: README/README.pt-BR/WHITEPAPER lead with the
      adopted design; legacy wBTC/2x/daily labelled history only

## Remaining for 100%
- [ ] Final full-suite + simulation re-verification recorded here with
      counts, and a last personal-data/secret scan of the publishable tree
- [ ] Human-use pass on this machine: fresh clone, run simulation and
      suite, follow RUNBOOK_V2 local deploy end to end, fix any friction

## Post-v1.0 honest limits (not gates, not waiting on anyone)
Real perp adapter/venue behaviour, external audit, public testnet,
mainnet, real funding history, and governance/timelock. The five
parameter sub-decisions are adopted (docs/OWNER_DECISIONS.md).
