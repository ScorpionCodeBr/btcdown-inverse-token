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
- [x] Final full-suite + simulation re-verification (2026-12-15,
      fresh clone): simulation exit 0, reference OK (BTC -50% => NAV
      US$ 135,000, DOWN US$ 150); forge 230 passed / 0 failed /
      1 skipped; personal-data scan of the tracked tree clean
      (no owner name in tracked files; exclusions untracked)
- [x] Human-use pass (2026-12-15): fresh clone + corrected quickstart
      (both pinned deps — `forge-std` was missing from every install
      instruction) + simulation + suite all pass; RUNBOOK_V2 deploy
      exposed the size limit below
- [ ] Shrink/split `BTCDownVaultV2` below the EIP-170 runtime limit:
      measured 32,779 bytes (optimizer_runs 200; 32,024 at runs = 1;
      32,306 deployed on anvil)
      vs 24,576 allowed, so it cannot deploy on a standard EVM chain
      yet — local anvil needs `--disable-code-size-limit`
      (docs/RUNBOOK_V2.md). External libraries / module split are the
      candidate paths; re-run the human-use deploy without the flags
      to close this

## Post-v1.0 honest limits (not gates, not waiting on anyone)
Real perp adapter/venue behaviour, external audit, public testnet,
mainnet, real funding history, and governance/timelock. The five
parameter sub-decisions are adopted (docs/OWNER_DECISIONS.md).
