# Tese 58 — Chave owner comprometida: teto de extração vs teto de destruição

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t58_chave_owner.py` (stdlib only, self-checks
> passam) e `results_t58_chave_owner.csv`; cenário 71 da
> simulação principal cruza os mesmos números. Grades de seguro
> (1/5/10% do NAV), desconto secundário (10/25% na recompra,
> recuperação de 10% no travamento permanente) são ilustrativas,
> sem fonte no repo; custo de settle de 0,24% do NAV é o ponto
> médio da faixa 0,20–0,28% do WHITEPAPER §11, e se um rebalance
> do owner sem movimento re-liquida o nocional inteiro num adapter
> real é verificação do M4 — as linhas de queima são condicionais
> a isso. Extorsão, posição externa contra o token e recuperação
> jurídica fora do modelo.

## A premissa questionada

O WHITEPAPER §11 lista os poderes do owner de chave única (pause,
taxas, limites, keeper, rebalance, fundo de seguro; caminho
planejado multisig → governança com timelock) e reconhece a
centralização como risco — mas ninguém precificou **quanto** uma
chave comprometida leva. Lendo os contratos, os poderes se dividem
em dois tetos muito diferentes: **extrair** (valor que o atacante
embolsa) é limitado e baixo; **destruir** (perda do holder sem
ganho do atacante) não tem teto prático. A mitigação certa para um
teto não é a mesma para o outro.

Modelo: NAV US$ 90.000, supply 900 DOWN a US$ 100, BTC parado salvo
onde dito.

## Números

| Caso | Extração | Perda do holder | NAV restante |
|---|---:|---:|---:|
| Drena seguro (1% do NAV) | US$ 900 | US$ 900 (buffer) | US$ 90.000 publicado |
| Drena seguro (5%) | US$ 4.500 | US$ 4.500 | US$ 90.000 |
| Drena seguro (10%) | US$ 9.000 | US$ 9.000 | US$ 90.000 |
| `setVault` travado, mint sem lastro | US$ 0 | US$ 0 | US$ 90.000 |
| Taxa a 10 bps, fim de jogo (captura fee alheio) | US$ 81 | US$ 81 | US$ 90.000 |
| Pause + compra 10% a desconto de 10% | US$ 891 | US$ 900 | US$ 81.009 |
| Pause + compra 10% a desconto de 25% | US$ 2.241 | US$ 2.250 | US$ 81.009 |
| Pause + `renounceOwnership` (trava p/ sempre) | US$ 0 | US$ 81.000 | US$ 90.000 travado |
| `emergencyClose`, BTC −50% no período | US$ 0 | US$ 45.000 vs alvo | US$ 90.000 (alvo 135.000) |
| `emergencyClose`, BTC +50% | US$ 0 | −US$ 45.000 (windfall) | US$ 90.000 (alvo 45.000) |
| Rebalance do owner 10/dia × 7d (condicional) | US$ 0 | US$ 13.933,52 | US$ 76.066,48 |
| Rebalance do owner 1/dia × 30d (condicional) | US$ 0 | US$ 6.259,47 | US$ 83.740,53 |
| Timelock de 7d no saque, holder sai antes | US$ 4.500 | US$ 90 (taxa de saída) | US$ 0 (todos saíram) |
| Multisig 2-de-3, uma chave só | US$ 0 | US$ 0 | US$ 90.000 |

## Leitura

1. **Extrair é difícil por desenho — o único saque direto é o
   seguro.** `BTCDown.setVault` trava após o primeiro set
   (`VaultAlreadySet`), então mint sem lastro é US$ 0. Taxas têm
   teto on-chain de 10 bps (`MAX_FEE_BPS`) e a taxa de resgate fica
   para quem permanece, não para o owner: mesmo no fim de jogo
   perfeito (taxa no teto, os outros 90% resgatam, atacante vira o
   último holder e captura o fee via resgate + sweep órfão +
   saque), a captura é US$ 81. O saque direto é
   `withdrawInsurance`, limitado ao saldo do fundo: US$ 900 /
   4.500 / 9.000 nas grades de 1/5/10% do NAV — e o NAV publicado
   nem se move; o que some é o buffer que cobriria o próximo
   shortfall. A extração indireta é o pause como arma de desconto:
   pausar, comprar 10% do supply no secundário a −25%, despausar e
   resgatar rende US$ 2.241 (US$ 891 a −10%) — quem paga é o
   vendedor forçado, não o vault (primo da T40 com o desconto
   fabricado pelo próprio owner).
2. **Destruir não tem teto — e não precisa de ganho.** Pause +
   `renounceOwnership` trava os US$ 90.000 para sempre (resgate
   revertendo, sem ninguém para despausar): na grade de recuperação
   secundária de 10%, a perda é US$ 81.000, 90% do NAV, com
   extração zero. `emergencyCloseAndPause` mata o delta (o gap da
   T57 por decreto): BTC −50% durante o fechamento entrega
   US$ 90.000 contra US$ 135.000 do alvo. E o guard do keeper de
   2026-12-12 não se aplica ao owner: rebalance do owner a qualquer
   hora, se cada chamada re-liquidar o nocional inteiro a 0,24% do
   NAV, queima US$ 13.933,52 em 7 dias a 10/dia (US$ 6.259,47 em
   30 dias a 1/dia) — condicional ao comportamento do adapter real
   (M4); no mock custa zero. `transferOwnership` para o atacante
   ainda tranca o owner legítimo para fora da recuperação.
3. **Cada teto pede uma mitigação diferente.** Contra extração,
   timelock no saque do seguro + resgate aberto protege o holder,
   não o fundo: o atacante ainda leva os US$ 4.500 após o prazo,
   mas quem sai antes perde só a taxa de saída (US$ 90 sobre o NAV
   inteiro) em vez do buffer. Multisig 2-de-3 nos poderes de valor
   zera a extração de uma chave só. Contra destruição, multisig
   sozinho não basta se o pause for de chave única "para
   emergência": o que limita o travamento é pause com **expiração
   automática** (ex.: 3 dias, qualquer um despausa depois; prorrogar
   exige multisig) e/ou resgate que o pause não bloqueia após o
   prazo — desenho novo, não implementado. E o rebalance do owner
   pode herdar o mesmo guard do keeper (só quando
   `rebalanceNeeded()`, salvo multisig) se o M4 confirmar que
   chamada repetida re-liquida de verdade.

## Trade-off e recomendação (sem decidir)

A favor de tratar agora, no papel: o caminho multisig → timelock
já está declarado no WHITEPAPER §11, mas sem dizer **quais**
poderes ficam em qual camada — e os números mostram que a camada
errada deixa o teto de destruição aberto (pause de chave única sem
expiração) enquanto protege o teto que já é baixo (taxas). Contra
desenho novo: pause que expira pode despausar no meio de um
incidente real, resgate imune a pause remove a ferramenta de
emergência contra bug de resgate, e tudo isso é Fase 3
(governança) no roadmap — antes de haver NAV real, o risco é
teórico. Recomendação: declarar no pacote §10 a matriz de poderes
por camada (valor = multisig + timelock; pause = chave única com
expiração automática e prorrogação multisig; rebalance do owner =
mesmo guard do keeper ou justificativa), verificar no M4 se
rebalance repetido re-liquida o nocional, e decidir junto com o
pacote §10, a T35, a T40 e a T57. Nenhuma mudança de contrato nesta
rodada.
