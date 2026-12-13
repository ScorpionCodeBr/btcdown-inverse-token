# T15 — Inverse via BTC put options instead of a perpetual short

**Date:** 2026-12-11
**Status:** radical thesis, local only — not decided, not uploaded, no mainnet, no real money.
**Simulation:** `simulation/sim_t15_puts.py` (Black-Scholes, stdlib only, all self-checks pass).
**Base case (T15-B):** deep in-the-money puts, strike 1.33x spot at roll, 30-day expiry, IV 60%, spread 50 bps on premium. Conventions: NAV0 US$ 90,000, DOWN0 US$ 100, supply 900, BTC P0 US$ 90,000 — same as `simulate.py`.

## Resumo em PT-BR (5 linhas)

A tese T15 troca o short perpétuo 2x por puts compradas de BTC: o vault segura BTC e compra puts bem dentro do dinheiro, com delta total de −1x, sem funding e sem liquidação. Na simulação ela sobrevive ao dia de +50% (NAV −23,6% em vez de zero) e ao de +100% (NAV −4,9% em vez de zero), mas deixa de ser −1x nas altas fortes. O custo anual num ano lateral realista é −20,65%, bem melhor que os −54,20% da liquidação diária no perp, mas bem pior que os ~−7,6% do pacote USDC semanal. O maior risco é a quebra da promessa: o token vira um inverso só para quedas e movimentos pequenos, não um −1x de verdade.

## 1. Thesis in one paragraph

The vault holds BTC collateral and buys BTC put options instead of holding a 2x perpetual short. The puts' negative delta replaces the short: with `c` BTC held and `n` puts (each on 1 BTC), the vault keeps `c + n * delta_put = -NAV / S`, the -1x target, by re-hedging daily. There is no funding rate (nothing is shorted), no liquidation (a long put's worst case is losing its premium), and no async keeper execution (buying a put is a single trade). The price is threefold: the hedge costs the volatility risk premium (implied vol minus realized vol) plus spreads; the hedge weakens exactly when the token needs it most, because a put's delta collapses toward 0 as BTC rises; and liquid BTC options live on Deribit (centralized), not on-chain. The simulation's verdict: T15 fixes the liquidation cliff and the funding bleed, but it stops being a -1x token on large rallies — it becomes a different payoff.

## 2. Mechanism

### 2.1 Why deep in-the-money, not at-the-money

The strike choice is the whole design. Priced by Black-Scholes (r = 0, IV 60%, 30 days):

| Put | Value | Delta | Time value |
|---|---|---|---|
| ATM, K = US$ 90,000 | US$ 6,168.55 | -0.4657 | US$ 6,168.55 (all of it) |
| Deep ITM, K = US$ 120,000 (1.33x spot) | US$ 30,348.57 | -0.9437 | US$ 348.57 |

An ATM put is almost all time value: the vault would need ~29% of the NAV in puts to reach -2 delta, and that premium decays to zero in 30 days on a flat market (~-29% of NAV per month). Measured below as variant T15-A: -94.04% in a sideways year. Rejected.

A deep ITM put is almost all intrinsic value (US$ 30,000 of US$ 30,348.57): its delta is -0.94, so it behaves almost like a linear short, and only the US$ 348.57 of time value is cost. The large premium is capital, not cost — it moves 1:1 with spot. At inception the vault holds 0.4735 BTC + 1.5614 puts; the premium is US$ 47,386.90 (52.7% of NAV).

### 2.2 Inception, re-hedge, roll, re-strike

- **Inception:** deposit 1 BTC; sell part of it for the puts. Solve `(c, n)` from the two equations — total delta `-NAV/S` and total value `NAV` — which gives `n = 2*NAV / (V - delta*S)` and `c = -NAV/S - n*delta`.
- **Daily re-hedge:** mark the puts, then adjust `(c, n)` to restore exactly -1x delta, funded by selling/buying BTC. Each trade pays a 50 bps spread on the traded premium plus the Deribit fee (0.03% of traded notional, capped at 12.5% of premium — fee schedule checked 2026-12-11).
- **Roll at expiry (30 days):** puts settle to intrinsic value — if BTC is below the strike the vault receives `(K - S)` per put (the payoff that funds the NAV gain); if above, they expire worthless and the premium is gone. Fresh puts are bought struck at 1.33x the current spot. Delivery fee 0.015% on ITM settlement.
- **Re-strike rule (load-bearing, not cosmetic):** the puts are also rolled whenever `S/K` leaves `[0.60, 0.90]` — a ±20% move from the strike reference (at inception `S/K = 0.75`). Below 0.60 the puts are so deep in the money (delta → -1) that the delta equation demands *negative* BTC holdings: the vault cannot short spot, so it must roll. Above 0.90 delta collapses and the re-hedge demands an exploding number of nearly worthless puts (without the rule, a +60%/day path demands 27,301 puts; a rally into expiry demands 11,032). With the rule, the maximum notional in any simulated path is 10.07 puts. Each re-strike costs spread + fee on both legs (sell old, buy new) — about 1.15% of NAV in the -50% day, 4.42% across three re-strikes in the 10-day crash.

### 2.3 What happens on a +50% BTC day

BTC US$ 90,000 → US$ 135,000 in one day. The puts (K = US$ 120,000) fall from US$ 30,348.57 to ~US$ 3,203 as they go out of the money, and their delta collapses from -0.94 to -0.22. The NAV ends at **US$ 68,740 (-23.62%)**, redemption **0.5092 BTC** — not the -1x target of US$ 45,000 / 0.33 BTC, and not the perp's LIQ NAV of zero. The vault survives the day that liquidates the perp short, re-strikes into fresh puts (K = US$ 179,550), and is -1x again the next day — but the day's tracking error (-23.6% instead of -50%) is already booked. The convexity that saves the vault is the same convexity that breaks the promise.

### 2.4 What happens at expiry

Two measured cases (30-day paths, puts expiring on day 30):

- **Crash to US$ 45,000, then flat:** puts expire deep in the money and settle to US$ 14,850 each (K = US$ 59,850 after the day-1 re-strike). Final NAV **US$ 136,627 (+51.81%)**, redemption **3.0362 BTC** — the payoff arrives as cash, the vault rolls into fresh puts, nothing breaks. Perp gross on the same path: US$ 135,000.
- **Rally to US$ 135,000, then flat:** puts expire in the money too (K = US$ 179,550 after the re-strike) and settle to US$ 44,550 each. Final NAV **US$ 68,307 (-24.10%)**, redemption **0.5060 BTC**. The vault does not lose the whole premium — only the time value (US$ 526 per put) decays; the intrinsic value comes back at settlement.

## 3. Simulation results (verified by running `sim_t15_puts.py`)

T15-B base case vs the perp on the same paths (gross -1x, and net of full daily taker settlement at 0.18% of NAV/day):

| Path | T15 NAV | T15 change | Perp gross | Perp net | T15 redemption |
|---|---|---|---|---|---|
| BTC -50% in 1 day | US$ 137,494 | +52.77% | US$ 135,000 | US$ 134,757 | 3.0554 BTC |
| BTC +50% in 1 day | US$ 68,740 | -23.62% | US$ 45,000 (LIQ 0) | US$ 44,919 | 0.5092 BTC |
| Sideways ±10%, 10 days | US$ 87,390 | -2.90% | US$ 82,110 | US$ 80,644 | 0.9710 BTC |
| BTC -10%/day, 10 days | US$ 231,620 | +157.36% | US$ 233,437 | US$ 229,269 | 7.3809 BTC |
| BTC +60%/day, 2 days | US$ 55,589 | -38.23% | US$ 14,400 (LIQ 0) | US$ 14,348 | 0.2413 BTC |
| BTC +100% in 1 day | US$ 85,592 | -4.90% | US$ 0 | US$ 0 | 0.4755 BTC |
| Sideways ±2%, 30 days | US$ 88,162 | -2.04% | US$ 88,947 | US$ 84,267 | 0.9796 BTC |
| Crash to expiry (30d) | US$ 136,627 | +51.81% | US$ 135,000 | US$ 127,897 | 3.0362 BTC |
| Rally to expiry (30d) | US$ 68,307 | -24.10% | US$ 45,000 | US$ 42,632 | 0.5060 BTC |
| Flat, 365 days | US$ 79,982 | -11.13%/yr | US$ 90,000 | US$ 46,629 | 0.8887 BTC |
| Sideways ±2%, 365 days | US$ 71,411 | -20.65%/yr | US$ 79,553 | US$ 41,216 | 0.8093 BTC |

Read it as asymmetry, not as noise:

- **On crashes it tracks -1x well:** +52.77% vs the +50% target on the -50% day; +157.36% vs +159.37% on the 10-day crash. As BTC falls the puts go deeper in the money, delta → -1, and the hedge *strengthens*.
- **On rallies it under-delivers by design:** -23.62% vs the -50% target on the +50% day; -4.90% vs -100% on the +100% day. As BTC rises the puts go out of the money, delta → 0, and the hedge *evaporates*. The vault survives every rally that kills the perp — and that survival is the tracking error.
- **On sideways whipsaw it beats the perp gross:** -2.90% vs -8.77% on the ±10% 10-day path. Long gamma pays when the market whipsaws: the puts gain more on down moves than they lose on up moves. At realistic ±2% volatility the edge disappears (-2.04% vs -1.17% gross), because theta outweighs the smaller gamma gains.

Cost split, sideways year (365 days, ±2%): theta **-US$ 7,073 (-7.86%)**, gamma P&L **+US$ 2,888 (+3.21%)**, execution costs **-US$ 4,331 (-4.81%, of which rolls US$ 2,924)**. Net hedge P&L -9.46% of NAV; the remaining ~-11.2% of the -20.65% drag is the directional decay — the same decay the perp gross shows (-11.61%). T15 does **not** avoid volatility decay: tracking -1x with daily re-hedging decays whatever the instrument is. Long gamma only offsets part of it.

Flat year (365 days, no moves — pure theta + rolls): theta -US$ 6,504 (-7.23%), gamma US$ 0, costs -US$ 3,514 (-3.90%, rolls US$ 3,134). Total **-11.13%/yr** vs perp net -48.19%/yr.

### 3.1 Sensitivities (sideways year, 365 days)

| Change from base | Final NAV | Annual drag |
|---|---|---|
| Base (IV 60%, spread 50 bps, K 1.33x, 30d) | US$ 71,411 | -20.65%/yr |
| IV 45% (realized vol near implied) | US$ 74,816 | -16.87%/yr |
| IV 80% (live 30D DVOL was ~73% on 2026-12-11) | US$ 60,089 | -33.23%/yr |
| Zero spread (frictionless) | US$ 74,634 | -17.07%/yr |
| Spread 100 bps on premium | US$ 68,332 | -24.08%/yr |
| Strike 1.20x spot | US$ 61,721 | -31.42%/yr |
| Strike 1.50x spot | US$ 73,432 | -18.41%/yr |
| 90-day expiry, rolled quarterly | US$ 67,913 | -24.54%/yr |

Three lessons: (1) the cost is mostly the vol premium — at IV 45% the drag is -16.87%, at IV 80% it is -33.23%, and the live DVOL of ~73% puts the honest current number near the bad end; (2) the spread matters as much as theta — zero spread saves 3.6 points a year, 100 bps costs 3.4 more, and the 50 bps base is a guess for deep ITM strikes, not a quote; (3) longer expiry is *worse*, not better: a 90-day deep ITM put carries US$ 2,734.16 of time value (7.8x the 30-day US$ 348.57), because at fixed moneyness a longer-dated put is less deep in volatility units (d1 closer to 0). The 30-day expiry is the sweet spot in this model.

### 3.2 Rejected variant T15-A: at-the-money puts

Same sideways year with ATM puts (K = spot at roll): final NAV **US$ 5,367 (-94.04%/yr)**. Theta -US$ 46,283, gamma +US$ 18,349, execution costs -US$ 51,726 — the ATM strike needs a re-strike almost every day (365 in the year) under the same band rule, so spreads eat what theta leaves. On the +50% day the ATM vault ends at US$ 100,287 (**+11.43%** — it *gains* on a rally, the opposite of the promise). ATM is rejected on cost and on tracking, not on one of them.

## 4. Annual cost comparison (realistic sideways year, ±2%/day)

| Design | Annual drag | What is in the number |
|---|---|---|
| Perp gross (decay only — unattainable) | -11.61% | Volatility decay, no execution costs |
| Perp net, full daily taker settlement | -54.20% | Decay + 0.18% of NAV/day |
| Weekly maker, wBTC 2x + 2026 funding (Teses 3+5) | ~-3.5%/yr | Decay -11.61% + execution -3.1% + funding +11.2% |
| USDC package, weekly maker 1x (§10) | ~-7.6%/yr | Decay -11.61% + execution -1.55% + funding +5.6% |
| **T15-B, deep ITM puts (IV 60%)** | **-20.65%/yr** | Decay ~-11.2% + theta -7.86% + gamma +3.21% + costs -4.81% |
| T15-B at IV 80% (near live DVOL) | -33.23%/yr | Same split, dearer puts |

T15 is much cheaper than liquidating a perp every day (-20.65% vs -54.20%) and much more expensive than the corrected perp designs (-3.5% to -7.6%/yr). Its cost is the volatility risk premium: implied vol is what the puts cost, realized vol is what the gamma P&L pays back, and the gap is the bleed. If realized vol ever equalled implied vol, theta + gamma would cancel (Black-Scholes PDE) and only spreads would remain — the IV 45% run (-16.87%) is the closest approach in the sensitivities, and even there the spread bill (US$ 4,580) dominates.

## 5. What it fixes vs what it breaks

**Fixes:**
- The +50% liquidation cliff (C1) disappears. The vault survives +50%, +60%/day and +100% days with NAV US$ 68,740 / US$ 55,589 / US$ 85,592, where the perp is terminal at zero.
- Funding-rate exposure disappears. There is no short paying or receiving funding — no M2 regime risk, no negative-funding bleed.
- Async execution (Tese 4) shrinks to a single trade. Buying a put does not create a keeper order that executes later at another price; there is no pending-order state and no double-adjustment.
- The USDC→wBTC settlement swap (TODO 11) disappears in the Deribit form: coin-settled BTC options settle in BTC.
- Lazy settlement (Tese 1) becomes unnecessary: there is no daily full settlement to be lazy about — the puts are simply held and marked.

**Breaks:**
- The -1x promise, on large rallies. -23.62% instead of -50% on the +50% day; -4.90% instead of -100% on the +100% day. The token is -1x for small moves and crashes, and progressively less inverse as BTC rises.
- The fee model gets no revenue to pay for time: theta + spreads are time-based costs with no funding income on the other side (the perp's funding, +11.2%/yr of NAV in 2026, is gone too — T15 gives up the income along with the risk).
- The re-strike rule adds a new failure mode: in a fast market the vault rolls repeatedly (3 re-strikes in the 10-day crash, 4.42% of NAV in execution costs) and each roll is a trade that can fail, gap, or face a wide spread exactly when liquidity is thinnest.
- The vault is no longer a pure smart contract (see §6).

## 6. Honest limits

1. **Venue: there is no liquid on-chain BTC options market.** Checked 2026-12-11: total BTC options open interest is ~US$ 29.5B (puts ~US$ 13.5B) and Deribit holds ~73–78% of it; on-chain options did ~US$ 5B notional in September 2026, about 7% of Deribit's volume, with Derive at ~3.1% of total open interest — Deribit's book is ~25x the on-chain leader's. A vault of any size cannot roll deep ITM puts on-chain today. On Deribit, the vault needs an off-chain account, API keys and custody: a smart contract cannot hold a Deribit account, so T15 needs a trusted executor — a centralization step the GMX design avoids and the Hyperliquid design only partly avoids. This is the biggest *implementation* blocker; it is separate from the tracking problem, which is the biggest *product* risk.
2. **Deep ITM liquidity is the thin part of the book.** The OI figures above are dominated by near-the-money strikes. A 1.33x strike holds a small share of open interest, and its spread is a guess in this model (50 bps on premium), not a quote. If the real spread on deep ITM strikes is 100+ bps, the sideways-year drag goes from -20.65% to -24.08% or worse.
3. **IV risk is the whole cost.** The drag is -16.87%/yr at IV 45% and -33.23%/yr at IV 80%; the live 30D DVOL was ~73% on 2026-12-11, with 30-day realized vol at 84.8% on the same read — the current market prices puts as if the next month is more volatile than the last. The base case (IV 60%) is cheaper than the market that day.
4. **The model is Black-Scholes with constant vol.** No vol smile/skew (Deribit's 25-delta risk reversal was about -16 points on 2026-12-11 — puts are dearer than calls), no jumps, no gap risk between the daily marks, no pin risk at expiry, no counterparty risk on the venue. All of those make the real design worse, not better.
5. **The +100% day is a feature and a bug in the same number.** NAV -4.90% where the promise says -100% means the holder loses almost nothing on the move that should hurt most — which sounds good until the same holder realizes the token does not do what it says on rallies, and that the re-strikes that keep it alive are paid from the NAV.
6. **Mint/redeem pricing needs the options mark, not just the oracle.** The NAV now depends on a Deribit mark price (or an on-chain options AMM quote) in addition to the BTC spot oracle — a second price feed with its own staleness and manipulation surface, and the mark-vs-spot divergence problem of Tese 1 (M5) returns in a new form.
7. **No backtest on real history (M9 applies here too).** All paths are the same hand-built scenarios 1–6 and 18 as the perp simulation. Nothing here has met a real BTC price series.

## 7. What it needs from the owner to advance

1. **Decide whether the payoff change is acceptable.** T15 is -1x on small moves and crashes, ~-0.5x on a +50% day and ~-0.05x on a +100% day. Is that still DOWN — an inverse token with a built-in floor — or does it need a different promise and a different name for the behavior? This is a product decision, not an implementation detail, and it comes before any venue work.
2. **Decide the venue, because it decides whether T15 is buildable at all.** Deribit (deep, centralized, needs an off-chain executor with keys and custody) vs on-chain (Derive/Aevo — thin, ~7% of Deribit's volume) vs waiting for on-chain options liquidity that does not exist today. Without this decision there is no adapter to write — the perp design at least has GMX and Hyperliquid to build against.
3. **Decide T15 against the §10 package, not in isolation.** The USDC + weekly batch + Hyperliquid maker package costs ~-7.6%/yr on the same sideways year, keeps -1x exact, and already doubles the liquidation boundary to ~+100% (1x short). T15's only edges over the package are surviving moves beyond +100% per period and having no funding exposure. If the owner accepts the package, T15 is a more expensive way to buy the same survival.
4. **If it advances:** measure the real deep ITM spread and the real DVOL term structure before sizing anything; run the model on real BTC history 2020–2026 with the +50% and +100% days in it; and write the re-strike rule (band, max rolls per period, what happens if a roll fails) as a pre-committed policy, not a discretionary call.

## Sources (checked 2026-12-11)

- Deribit BTC options open interest ~US$ 29.5B total, puts ~US$ 13.5B (SignalPlus, 2026-12-11 03:23 UTC); Deribit ~73–78% of crypto options open interest (CoinPerps / WPLegible, Nov 2026 snapshots); 30D DVOL ~73.2%, ATM IV ~67.4%, 30-day realized vol 84.8% (CondorEdge / Darvas, 2026-12-11).
- Deribit fees: options 0.03% of underlying per side, capped at 12.5% of premium; delivery 0.015% on ITM settlement, free on daily options (Deribit fee page via SerpAstra / FintechRankings, Nov 2026).
- On-chain options: September 2026 notional ~US$ 5B, ~7% of Deribit; Derive ~3.1% of total open interest, ~92% of on-chain premium; Deribit's book ~25x the on-chain leader (TechFlame / Castle Labs / DefiLlama data, Q3 2026).
- Project numbers: `RELATORIO_VIABILIDADE.md` §§4–6, §10; `ADVERSARIAL_REVIEW_2026-12-09.md` (C1, M2, M4, M5, M9); `DECISOES_TESES_1_4_7.md`; `simulation/simulate.py` scenarios 1–6, 18, 20–22.
