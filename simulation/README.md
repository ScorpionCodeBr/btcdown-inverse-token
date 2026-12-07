# Simulação — BTCDOWN Inverse

Simulação em Python puro (só stdlib) do NAV -1x com rebalanceamento diário.

## Como rodar

```bash
python3 simulation/simulate.py
```

Não precisa instalar nada. O script imprime as tabelas dos 5 cenários no
terminal e salva `simulation/results.csv`.

## Modelo

Entre rebalanceamentos, com P0 igual ao preço de referência do período:

```
NAV(P) = NAV0 * (2 - P / P0)
preço_DOWN = NAV / supply
resgate_em_BTC = NAV / P
```

A cada dia o PnL é realizado e P0 passa a ser o preço atual. O retorno do
NAV num dia é -1x o retorno do BTC naquele dia.

## Cenários

1. BTC 90.000 -> 45.000 (-50% em 1 dia): NAV 90.000 -> 135.000, DOWN
   100 -> 150, resgate 3 BTC.
2. BTC 90.000 -> 135.000 (+50% em 1 dia): NAV 90.000 -> 45.000, DOWN
   100 -> 50, resgate 0,33 BTC.
3. BTC lateral volátil por 10 dias (termina em 90.000): NAV cai 8,77%
   (decay de volatilidade), DOWN vai a 91,23, resgate 0,9123 BTC.
4. BTC cai 10% ao dia por 10 dias (para 31.381,06): NAV sobe 159,37%
   (para 233.436,82), DOWN vai a 259,37, resgate 7,4388 BTC.
5. BTC sobe 60% ao dia por 2 dias (para 230.400): NAV cai 84% (para
   14.400), DOWN vai a 16, resgate 0,0625 BTC. Sem rebalanceamento o NAV
   teria zerado; com ele, não zera.

O script tem uma checagem no fim que falha se os cenários 1 e 2 não
baterem exatamente com o exemplo de referência.

## Limitações

A simulação não modela taxas (0,10% por operação), funding do perp,
slippage nem falha de execução. Ela mostra a matemática do -1x diário,
não o resultado de um produto real.
