# Simulation — BTCDOWN Inverse

Pure Python simulation (stdlib only) of the -1x NAV with daily rebalancing.

## How to run

```bash
python3 simulation/simulate.py
```

Nothing needs installing. The script prints the tables for the 5 scenarios in the
terminal and saves `simulation/results.csv`.

## Model

Between rebalances, with P0 equal to the period's reference price:

```
NAV(P) = NAV0 * (2 - P / P0)
DOWN_price = NAV / supply
redemption_in_BTC = NAV / P
```

Each day the PnL is realized and P0 becomes the current price. The NAV's
return on a day is -1x the BTC return that day.

## Scenarios

1. BTC 90,000 -> 45,000 (-50% in 1 day): NAV 90,000 -> 135,000, DOWN
   100 -> 150, redemption 3 BTC.
2. BTC 90,000 -> 135,000 (+50% in 1 day): NAV 90,000 -> 45,000, DOWN
   100 -> 50, redemption 0.33 BTC.
3. Volatile sideways BTC for 10 days (ends at 90,000): NAV falls 8.77%
   (volatility decay), DOWN goes to 91.23, redemption 0.9123 BTC.
4. BTC falls 10% a day for 10 days (to 31,381.06): NAV rises 159.37%
   (to 233,436.82), DOWN goes to 259.37, redemption 7.4388 BTC.
5. BTC rises 60% a day for 2 days (to 230,400): NAV falls 84% (to
   14,400), DOWN goes to 16, redemption 0.0625 BTC. Without rebalancing the NAV
   would have zeroed; with it, it doesn't zero.

The script has a check at the end that fails if scenarios 1 and 2 don't
match the reference example exactly.

## Limitations

The simulation doesn't model fees (0.10% per operation), perp funding,
slippage or execution failure. It shows the math of the -1x daily,
not the outcome of a real product.
