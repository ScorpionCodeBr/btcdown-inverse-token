# T17 — Monthly -1x target instead of daily

**Resumo em PT-BR (5 linhas):** a T17 troca o alvo de −1x diário por −1x mensal: rebalanceia só 1x por mês (ou por banda de 20%) e o custo de execução despenca.
Maker mensal é −0,72%/ano, contra −1,55%/ano do pacote USDC semanal e −48% a −67%/ano da liquidação diária.
O preço é o rastreamento: no meio do mês o token não é mais −1x do dia — a sensibilidade deriva para −1,5x com +20% no mês e −0,375x com −45%, e o limite de liquidação passa a ser +50% no mês, não no dia.
Num mês de alta constante de +2%/dia o vault 2x é liquidado no dia 21; com banda de 20% ele sobrevive, e com short 1x (USDC) o limite vai a +100% no mês.
Veredito: resolve o custo, mas muda o produto — só vale como série mensal separada, com a deriva declarada, ou com banda.

## The thesis in three lines

1. DOWN currently targets -1x the **daily** BTC return, rebalancing every day — and paying full settlement costs (0.18% of NAV per day at taker, -48.2%/year) for the privilege.
2. T17 targets -1x the **monthly** BTC return instead: rebalance once per 30 days (or when the price moves more than a wide 20% band from the month's reference), so the short is closed and reopened 12 times a year instead of 365.
3. The tradeoff is tracking error, not cost: mid-month the token is exactly -1x the return **since month start**, which means its **daily** sensitivity drifts every day — and the liquidation boundary becomes +50% **per month**, not per day.

## The model

Same NAV formula as the main design (and the same formula under USDC collateral — Tese 11):

```
NAV(P) = NAV0 * (2 - P / P0)     P0 = reference price at the start of the month
```

The new quantity is the **effective daily leverage**: with r = P/P0 the month-to-date price ratio, one more day with BTC return d moves the NAV by `-r / (2 - r) * d`. The holder's daily sensitivity is therefore `lambda = -r / (2 - r)`, not -1x:

| BTC month-to-date | Effective daily leverage | What the holder actually holds |
|---|---|---|
| -50% (r = 0.50) | -0.33x | one-third of the promised inverse |
| -14.3% (r = 0.857) | -0.75x | band edge (promise starts breaking) |
| 0% (r = 1.00, month start) | -1.00x | exactly the promise — for one day |
| +11.1% (r = 1.111) | -1.25x | band edge (promise starts breaking) |
| +20% (r = 1.20) | -1.50x | 50% more inverse than promised |
| +40% (r = 1.40) | -2.33x | more than double the promised inverse |
| +50% (r = 1.50) | NAV zero | 2x short liquidated (see below) |

The promise "-1x" is therefore true **only at month-end, by construction**. On most days of most months the token is something else. That is the whole thesis in one table.

## What it saves: execution cost

Annualised drag, execution only (same fee conventions as `simulate.py`: Hyperliquid taker 0.045%/side, maker 0.015%/side; verified by `sim_t17_mensal.py`):

| Design | Per settlement | Settlements/yr | Drag/yr |
|---|---|---|---|
| Daily full settlement, taker, 2x (current design) | 0.18% of NAV | 365 | **-48.19%** |
| Daily taker + borrow 2 bps/day, 2x | 0.22%/day | 365 | -55.24% |
| Daily full stack (taker + borrow + impact), 2x | 0.30%/day | 365 | **-66.60%** |
| Weekly maker, 2x (Tese 3) | 0.06% | 52 | -3.07% |
| Weekly maker, 1x — USDC package (Tes­es 11+12) | 0.03% | 52 | **-1.55%** |
| **Monthly maker, 2x (T17)** | 0.06% | 12 | **-0.72%** |
| **Monthly taker, 2x (T17)** | 0.18% | 12 | **-2.14%** |
| **Monthly maker, 1x — T17 + USDC package** | 0.03% | 12 | **-0.36%** |
| Monthly taker, 1x — T17 + USDC package | 0.09% | 12 | -1.07% |

Monthly targeting beats even the USDC weekly package on execution cost alone (-0.72% vs -1.55% at maker, 2x short; -0.36% with the 1x short). And it kills intra-month volatility decay entirely: a sideways month ending flat costs **0.00% gross** at any volatility, against -1.17% (±2%/day), -6.91% (±5%/day) and -24.06% (±10%/day) for the daily-rebalanced token (scenarios T17-M1/M2/M3, same paths as main scenarios 18/23/3). The decay does not disappear — it is replaced by the leverage drift above.

**What T17 does NOT save.** Only per-settlement turnover costs (position fees, impact) fall with frequency. Three costs do not:

- **Borrow fee is time-based.** It accrues daily on the open notional whether the vault rebalances or not: at 2 bps/day on the 2x notional it is -13.59%/year on its own (0.5 bps/day: -3.58%; 5 bps/day: -30.59%). Monthly taker 2x **plus** borrow at 2 bps/day is **-15.43%/year** — the saving evaporates on any venue that charges borrow. On Hyperliquid there is no borrow fee (funding instead), so the saving is real there; on GMX-style venues it is mostly not. The 2 bps/day borrow figure is an illustrative sensitivity parameter from scenario 19, not a venue quote — and the adversarial review (C3) notes GMX borrow can exceed the open/close fee for positions held over 24 hours, so 2 bps/day may be optimistic.
- **Funding is time-based too** (it accrues on the open notional), but in the short's favour at the 2026 rate: scenario T17-M9 (sideways ±2% month, funding +1.53 bps/day on the notional ≈ 5.6%/year, the M2-corrected 2026 rate) receives **US$ 826.20** in a month against a single US$ 54.00 maker settlement — funding pays for the monthly settlement ~15x over, and the net month ends at **US$ 90,772.20 (+0.86%)**.
- **The USDC→wBTC swap (TODO 11) is volume-based**, a percentage of realised PnL: realising a month's PnL at once costs the same percentage as realising it daily. It does not fall with frequency.

## What it costs: tracking error

30-day months, NAV0 = US$ 90,000, DOWN US$ 100, BTC US$ 90,000. "Monthly" is the T17 model (gross), "daily" is the current daily-rebalanced product on the same path (gross). All numbers verified by running `simulation/sim_t17_mensal.py` (all checks pass).

| Scenario | BTC in the month | Monthly NAV | Daily NAV | Days outside [-1.25x, -0.75x] |
|---|---|---|---|---|
| T17-M1 sideways ±2% (sc. 18 path) | 0.00% | US$ 90,000 (0.00%) | US$ 88,947 (-1.17%) | 0 of 30 |
| T17-M2 sideways ±5% (sc. 23 path) | 0.00% | US$ 90,000 (0.00%) | US$ 83,781 (-6.91%) | 0 of 30 |
| T17-M3 sideways ±10% (sc. 3 path) | 0.00% | US$ 90,000 (0.00%) | US$ 68,345 (-24.06%) | 0 of 30 |
| T17-M4 steady fall -2%/day | -45.45% | **US$ 130,906 (+45.45%)** | US$ 163,023 (+81.14%) | **23 of 30** |
| T17-M5 steady rise +2%/day | +81.14% | US$ 16,977 gross, **LIQ US$ 0 (day 21)** | US$ 49,094 (-45.45%) | 15 of 21 |
| T17-M5b same rally, 1x short (USDC) | +81.14% | US$ 16,977 (-81.14%), LIQ survives | US$ 49,094 (-45.45%) | 25 of 30 |
| T17-M6 V-shape (-30%, back to flat) | 0.00% | US$ 90,000 (0.00%) | US$ 88,485 (-1.68%) | 17 of 30 |
| T17-M7 rise +1.25%/day | +45.16% | **US$ 49,355 (-45.16%)** | US$ 61,710 (-31.43%) | 22 of 30 |
| T17-M8 M5 rally + 20% band | +81.14% | **US$ 42,875 (-52.36%)**, 3 settlements | US$ 49,094 (-45.45%) | 15 of 30 |

Three honest readings:

1. **In a steady crash the monthly token underpays.** M4: the holder gets exactly -1x the month (+45.45%) while daily compounding would have paid +81.14%. The leverage fades as the month goes on — by day 30 it is **-0.375x**, so a buyer entering late in a crash month buys one-third of an inverse token. The monthly target is a worse crash instrument than the daily one, by 35.7 percentage points in this path.
2. **In a steady rally the monthly token loses more — and can die.** M7 (+45% in a month, no liquidation): monthly -45.16% vs daily -31.43%. Daily compounding cushions a rally because each day's loss shrinks the next day's base; the linear monthly formula has no such cushion. M5 (+2%/day): the monthly token is liquidated on **day 21** (day 20: NAV US$ 46,264.73, leverage -2.891x; day 21: cumulative +51.6% crosses the +50% boundary, LIQ NAV US$ 0) while the daily token survives at US$ 49,094.
3. **On round trips the monthly token wins.** M6 (V-shape, -30% then back to flat): monthly ends exactly flat (US$ 90,000); daily loses -1.68% to decay. Monthly targeting is the better product for a holder who expects the month to end where it started, and the worse product for a holder who expects a trend.

**Where the promise breaks.** Take "the token is -1x" to mean its effective daily leverage stays within [-1.25x, -0.75x] — a 25% tolerance. That band breaks at **+11.1% month-to-date** on the upside and **-14.3%** on the downside. BTC moves ±11% within a month routinely, so in a trending month the token spends most of its days outside its own promise: 23 of 30 days in M4, 22 of 30 in M7, 15 of the 21 days it survives in M5. In sideways months it stays inside (0 days outside in M1–M3) because the month-to-date move never gets far from zero — the drift is a trend phenomenon, not a volatility phenomenon.

## The liquidation boundary: per month, not per day

This is the thesis's sharpest edge. The boundary is 1/short_multiple **from the period reference**:

- **2x short (wBTC collateral): +50% per month.** A +50% BTC rise inside one month liquidates the short. The daily product's boundary is +50% **per day** — and BTC's largest daily gain since 2014 is +25.2% (adversarial review, C1), so a one-day liquidation is unlikely. A +50% **month** is a different animal: BTC has posted calendar months above +50% in the 2013 and 2017 bull runs, so a monthly liquidation is a realistic event, not a tail case. M5 shows the mechanism: a boring +2%/day grind — no crash, no gap — kills the vault on day 21.
- **1x short (USDC collateral, Tese 11): +100% per month.** M5b survives the same +81.14% month with LIQ NAV US$ 16,977.46 (net US$ 16,950.46 after the single 0.03% maker settlement). The cost is the same leverage drift — worse, in fact: by month-end the effective leverage reaches **-9.602x** (r = 1.81), and 25 of 30 days are outside the promise band. Surviving is not the same as tracking.
- **The 20% band variant (T17-M8) is the mitigation that works.** Re-anchoring whenever the price moves ±20% from the reference: the M5 rally survives at US$ 42,875.08 (-52.36%, net US$ 42,776.34) with 3 settlements in the month, max leverage capped at **-1.561x**, and no liquidation. It still loses more than the daily product (-45.45%) — each re-anchor locks in the loss — but it converts death into a bad month. On sideways paths the band never triggers (M8b: 1 settlement, same as pure monthly). Cost of the band: 3 maker settlements in a trending month ≈ 0.18% of NAV, ~-2.14%/year if every month trends — still far below the weekly package.

## Structural requirements (not optional)

1. **Monthly batching of mint/redeem is forced, not chosen.** A mid-month entrant has a different reference price than the existing holders, and the vault's single short cannot track two references. Either mint/redeem happen only at the monthly rebalance (Tese 12, but monthly instead of weekly — a stricter product cost than the weekly package's T+7 wait), or the vault needs per-cohort accounting (tranches per entry month — a complexity explosion). And if mint/redeem keep settling on every operation, user flow reintroduces daily settlements and T17 saves nothing (same mechanism as finding m6: settlement frequency is set by user flow, not by design).
2. **The keeper and the circuit breaker need redefining.** The keeper's 5% deviation trigger would fire on any 5% month-to-date move — under T17 that trigger is meaningless and must be disabled or re-based on the band. The 15% circuit breaker, anchored on the last rebalance, would block deposits for the rest of the month after any >15% move — a month-long deposit freeze in volatile months.
3. **The product is a different product.** A monthly -1x token is a bet on where BTC ends the month, not a hedge for holding through the month. It should be disclosed as such — including the live effective leverage — or it will be sold as "-1x" to buyers who are holding -0.375x or -2.9x on the day they buy.

## Honest limits

- Daily closes only: intraday moves between closes are not modelled — the +50% boundary is per daily close and optimistic (maintenance margin and liquidation fees pull it lower), exactly as in main scenarios 20–22.
- Funding is modelled at a constant daily rate (2026: +1.53 bps/day on the notional); real funding correlates with the price path (M8) and can charge the short during crashes.
- The borrow sensitivity uses the illustrative 2 bps/day parameter from scenario 19, not a venue quote; GMX borrow varies with utilisation and can be larger.
- No mint/redeem flow is modelled; the cost saving assumes monthly batching (see § Structural requirements).
- No real-history backtest: these are hand-built 30-day paths, not BTC history 2020–2026 (M9). Before any decision, T17 needs the same backtest the main design still owes — in particular, how often a +50% calendar month actually occurred, and how often the 20% band would have triggered.
- The USDC 1x variant inherits the USDC depeg risk (scenario 25: -13% of NAV with BTC flat) and the redemption-swap cost (scenario 26); neither is in the -0.36%/year figure, which is execution cost only.

## Verdict

T17 solves the cost problem almost completely on a no-borrow venue: monthly maker settlement at -0.72%/year (2x) or -0.36%/year (1x, USDC) is cheaper than the USDC weekly package's -1.55%/year, funding at the 2026 rate pays for it ~15x over, and intra-month decay disappears. But it does so by changing what the product **is**: -1x only at month-end, a worse crash instrument (-45% where daily pays +81%), a fragile rally instrument (liquidated on day 21 of a +2%/day month at 2x), and a token whose daily sensitivity drifts to -0.375x or -2.9x inside an ordinary trending month. The band variant (20%) fixes the death and caps the drift at -1.56x, at the price of locking in losses sooner. **Recommendation: not a drop-in replacement for daily DOWN. Viable only as a separate monthly series ("DOWN-M") with the effective leverage disclosed live, or as T17 + 20% band — and only after the real-history backtest (M9) prices how often the monthly boundary would actually have killed it.**

## What it needs from the owner (o responsável pelo projeto)

1. **Accept that the product becomes monthly** — a bet on where BTC ends the month, not a daily hedge — or reject T17 and keep the daily target.
2. **Accept monthly batching of mint/redeem** (up to T+30 wait to enter/exit), which T17 forces; without it the cost saving does not exist.
3. **Band or no band?** Pure monthly (cheapest, dies in a +2%/day month) or ±20% band (survives, locks in losses sooner, ~3 settlements in a trending month)?
4. **2x short (wBTC, boundary +50%/month) or 1x short (USDC package, boundary +100%/month)?** The 1x variant survives the rally but its leverage drifts to -9.6x by month-end.
5. **Order the real-history backtest (M9)** for T17 — frequency of +50% calendar months and of band triggers — before any of the above is decided.

---

*Local-only radical thesis, simulated in `simulation/sim_t17_mensal.py` (run it: `python3 simulation/sim_t17_mensal.py` — all checks pass). No contract, whitepaper, README or decision-material file was changed. No GitHub upload, no deploy, no real money.*
