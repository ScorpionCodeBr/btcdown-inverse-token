# Tese 59 — DOWN perdido (supply fantasma): o NAV preso que não beneficia ninguém

> Tese radical, 2026-12-13. Não é decisão tomada. Números de
> `simulation/sim_t59_down_perdido.py` (stdlib only, self-checks
> passam) e `results_t59_down_perdido.csv`; cenário 72 da
> simulação principal cruza os mesmos números. Grades de fração
> perdida (1/5/10/25% do supply), taxa de perda anual
> (0,1/0,5/1,0% do supply ativo), custo fixo do keeper
> (F = US$ 5/50 por lote semanal, grades da T53) e gás da prova
> de vida (F = US$ 5) são ilustrativas, sem fonte no repo — a
> fração realmente perdida é inobservável por construção (perdido
> e dormente são idênticos on-chain). Herança, recuperação social
> e escheat jurídico fora do modelo.

## A premissa questionada

Todas as teses até aqui precificam perda no lastro, no hedge ou
na governança. Nenhuma precifica o holder perder o próprio DOWN
(chave perdida, holder morto, carteira esquecida). A intuição do
BTC — moeda perdida beneficia quem fica, por escassez — **não**
vale aqui, por dois motivos: o preço publicado é
`NAV / totalSupply` e o fantasma continua no `totalSupply`, logo
o preço não se move; e o mint ao NAV limita qualquer prêmio de
escassez no secundário ao preço de mint mais a taxa. A fração
fantasma do NAV fica simplesmente presa, acompanha o NAV quando
o BTC anda, e bloqueia para sempre o sweep de resgate total
(que só dispara com `totalSupply == 0`): um vault cujos holders
ativos todos saíram mantém um short 2x sobre NAV preso e segue
pagando custo fixo de keeper.

Modelo: NAV US$ 90.000, supply 900 DOWN a US$ 100, BTC parado
salvo onde dito, bruto de taxas de mint/resgate salvo onde dito.
`λ` = fração perdida do supply.

## Números

| Caso | NAV preso | Float ativo | Preço DOWN |
|---|---:|---:|---:|
| Perdido λ=1% | US$ 900 | US$ 89.100 | US$ 100,00 |
| Perdido λ=5% | US$ 4.500 | US$ 85.500 | US$ 100,00 |
| Perdido λ=10% | US$ 9.000 | US$ 81.000 | US$ 100,00 |
| Perdido λ=25% | US$ 22.500 | US$ 67.500 | US$ 100,00 |
| λ=10%, BTC −50% (NAV 135 mil) | US$ 13.500 | US$ 121.500 | US$ 150,00 |
| λ=10%, BTC +50% (NAV 45 mil) | US$ 4.500 | US$ 40.500 | US$ 50,00 |
| Teto do prêmio de escassez (mint + 10 bps) | — | — | US$ 100,10 |
| Ativos resgatam todos (bruto), λ=10% | US$ 9.000 | US$ 0 | US$ 100,00 |
| Vault fantasma, keeper F=5/semana | US$ 9.000 | US$ 0 | custo US$ 260/ano |
| Vault fantasma, keeper F=50/semana | US$ 9.000 | US$ 0 | custo US$ 2.600/ano |
| Perda 0,1%/ano × 10 anos | US$ 895,96 | US$ 89.104,04 | US$ 100,00 |
| Perda 0,5%/ano × 10 anos | US$ 4.400,09 | US$ 85.599,91 | US$ 100,00 |
| Perda 1,0%/ano × 10 anos | US$ 8.605,61 | US$ 81.394,39 | US$ 100,00 |
| Sweep de inatividade p/ restantes, λ=10% | US$ 0 | US$ 90.000 | US$ 111,11 |
| Sweep de inatividade p/ seguro, λ=10% | US$ 0 | US$ 81.000 | US$ 100,00 |
| Dormente vivo varrido (falso positivo) | perde US$ 9.000 | — | US$ 111,11 |
| Prova de vida F=5, saldo US$ 100 | — | — | custo 5,00% do saldo |
| Prova de vida F=5, saldo US$ 10.000 | — | — | custo 0,05% do saldo |

## Leitura

1. **Perder DOWN não enriquece ninguém — só prende.** Com
   λ=10%, US$ 9.000 do NAV ficam presos e o preço continua
   US$ 100,00: quem fica não ganha nada, e o secundário não
   pode precificar escassez acima de US$ 100,10 (mint ao NAV +
   taxa máxima de 10 bps arbitra o prêmio). O NAV publicado
   superestima o float negociável por `1/(1−λ)` — 1,11x a
   λ=10%, 1,33x a λ=25% (float de US$ 67.500 sob NAV de
   US$ 90.000) — o que contamina leitura de capacidade (T43) e
   de liquidez secundária (T40). E o preso é uma posição
   fantasma no próprio produto: BTC −50% eleva o preso para
   US$ 13.500, BTC +50% derruba para US$ 4.500. Acumulando:
   perda de 1,0%/ano do supply ativo vira 9,56% de fantasma em
   10 anos (US$ 8.605,61 a NAV parado); 0,5%/ano vira
   US$ 4.400,09. Nenhuma dessas grades tem fonte — e não pode
   ter medição direta, porque perdido e dormente são o mesmo
   estado on-chain.
2. **O fantasma impede o vault de morrer.** Se todos os ativos
   resgatam, restam US$ 9.000 de NAV, 90 DOWN fantasma, preço
   US$ 100,00 — e o sweep órfão do contrato nunca dispara,
   porque ele exige `totalSupply == 0`. O short continua 2x o
   NAV preso (US$ 18.000 de nocional) e o keeper continua
   rebalanceando um vault sem ninguém: a F=5/semana são
   US$ 260/ano (2,89%/ano do preso); a F=50/semana, US$ 2.600/ano
   (28,89%/ano), zerando o preso em ~3,46 anos a BTC parado
   (custos proporcionais fora). Quem paga esse custo é o preso
   em si — ou, se o keeper for recompensado por lote (T35/T53),
   ninguém tem incentivo a manter o vault fantasma vivo, e ele
   morre por abandono com o short aberto (primo da T35, sem
   holder para reclamar).
3. **Sweep de inatividade libera o preso ao preço de confiscar
   o dormente.** Varrer saldos dormentes há X anos para os
   restantes, a λ=10%, salta o preço para US$ 111,11 e entrega
   os US$ 9.000 a quem fica; varrer para o seguro mantém
   US$ 100,00 e engorda o buffer em US$ 9.000. Mas o falso
   positivo é total: o cold wallet dormente de propósito perde
   os US$ 9.000 inteiros — e cold storage dormente é exatamente
   o comportamento que um token de lastro em BTC deveria
   premiar, não punir. O desenho ainda cobra prova de vida
   periódica de todo holder, regressiva: gás de US$ 5 é 5,00%
   de um saldo de US$ 100 e 0,05% de US$ 10.000. E a regra do
   relógio importa: se receber DOWN reseta o prazo, um dust de
   ~zero de qualquer terceiro mantém o fantasma vivo para
   sempre (griefing) ou protege o dormente — conforme o ponto
   de vista; se só saída reseta, contratos que seguram DOWN sem
   mover (pool de liquidez, colateral na T38) precisam de
   exceção explícita ou são varridos com o dinheiro dos outros.

## Trade-off e recomendação (sem decidir)

A favor de tratar agora, no papel: o destino do DOWN perdido é
uma propriedade do token que o whitepaper deveria declarar —
hoje o silêncio equivale a "preso para sempre, vault fantasma
incluso", e declarar isso é grátis. Contra o sweep: ele quebra
a propriedade ao portador que o resto do desenho vende (ninguém
congela, ninguém confisca — T55/T58), pune cold storage, cobra
prova de vida regressiva e cria um poder novo de queima de
saldo alheio, que é exatamente a superfície que a T58 mostrou
ser perigosa. Meio-termo desenhável: sem sweep de saldo, mas
com regra de encerramento do vault fantasma (se o float ativo
observável cair abaixo de um piso por Y anos, fechar o short e
mover o preso para o seguro — o dormente que voltar resgata do
seguro, sem preço de mercado no caminho) e métrica pública de
float estimado com a ressalva de inobservabilidade.
Recomendação: declarar no pacote §10 o destino do DOWN perdido
(preso para sempre vs sweep vs encerramento com resgate do
seguro), o prazo se houver sweep, a regra do relógio (dust
reseta?) e a exceção para contratos detentores; decidir junto
com o pacote §10, a T38, a T40, a T43 e a T53. Nenhuma mudança
de contrato nesta rodada.
