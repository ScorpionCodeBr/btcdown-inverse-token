# Tese 56 — Direitos acessórios do lastro: fork, airdrop e pontos são de quem?

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t56_direitos_acessorios.py` (stdlib only,
> self-checks passam) e `results_t56_direitos_acessorios.csv`;
> cenário 69 da simulação principal cruza os mesmos números. As
> grades de `W` (1/10/25% do NAV) são ilustrativas, sem fonte no
> repo — se algum colateral/venue candidato repassa direitos de
> fork/airdrop, e sob quais termos, é verificação do M4, não
> afirmação desta tese sobre nenhum contrato ou venue específico.

## A premissa questionada

Todas as teses precificam **perdas** sobre o lastro: depeg (T54),
congelamento pelo emissor (T55), impairment e corrida (T42). A
T22 precificou o rendimento **deliberado** do colateral. Ninguém
precificou o ganho **acidental** grudado no lastro: fork do BTC
subjacente ao wBTC, airdrop ou pontos para o endereço do vault,
distribuição sobre a conta de margem na venue. O desenho não tem
regra para isso: o ganho é dos holders pro-rata no NAV, do fundo
de seguro, de quem minta/resgata em volta do snapshot — ou do
custodiante/venue, que fica com ele em silêncio?

Windfall não contado é um impairment **positivo**: o preço
publicado está errado para o outro lado, e fluxo em volta da
data de contagem transfere o ganho entre coortes — imagem
espelhada da corrida da T42, sem ninguém correr: basta resgatar
cedo demais ou mintar na hora certa.

Modelo (BTC parado, saldo na âncora): NAV publicado US$ 90.000,
supply 900 DOWN a US$ 100. `W` = valor do windfall. Preço justo
se contado pro-rata: `100·(1 + W/NAV)`.

## Números

| Caso | W | Preço publicado | Preço real / de quem fica | Transferência do fluxo |
|---|---:|---:|---:|---:|
| Sem windfall | US$ 0 | US$ 100,00 | US$ 100,00 | US$ 0 |
| W=10% contado pro-rata | US$ 9.000 | US$ 110,00 | US$ 110,00 | US$ 0 |
| W=10% não contado, resgate 10% a 100 | US$ 9.000 | US$ 100,00 | US$ 111,11 | −US$ 900 (quem sai subsidia) |
| W=10% não contado, resgate 50% | US$ 9.000 | US$ 100,00 | US$ 120,00 | −US$ 4.500 |
| W=10% não contado, resgate 90% | US$ 9.000 | US$ 100,00 | US$ 200,00 | −US$ 8.100 |
| Mint 10% antes de W fixo 10% ser contado | US$ 9.000 | US$ 100,00 | US$ 109,09 | +US$ 818,18 (quem entra dilui) |
| Mint 50% antes de W fixo 10% | US$ 9.000 | US$ 100,00 | US$ 106,67 | +US$ 3.000 |
| Mint 10% antes do snapshot, W proporcional ao saldo | US$ 9.900 | US$ 100,00 | US$ 110,00 | US$ 0 (sem diluição) |
| W=10% a valor de face, haircut 50%, resgate 10% a 110 | US$ 9.000 | US$ 110,00 | US$ 104,44 | +US$ 450 (extração) |
| Venue/custodiante fica com W=10% | US$ 9.000 | US$ 100,00 | US$ 100,00 | −US$ 9.000 (holders) |
| W=10% para o seguro | US$ 9.000 | US$ 100,00 | US$ 100,00 | US$ 0; fronteira +110% |
| Claim in-kind pro-rata, W=10% | US$ 9.000 | US$ 100,00 | US$ 110,00 (100 + claim 10) | US$ 0 |
| W=25% não contado, resgate 50% | US$ 22.500 | US$ 100,00 | US$ 150,00 | −US$ 11.250 |
| Mint 10% antes de W fixo 1% | US$ 900 | US$ 100,00 | US$ 100,91 | +US$ 81,82 |
| W=10% após NAV zero, se dos holders | US$ 9.000 | US$ 0,00 | US$ 10,00 | US$ 0 |

## Leitura

1. **Não contar pune quem sai e premia quem fica — sem corrida.**
   Com W=10% fora do NAV, resgatar a US$ 100 quando o justo é
   US$ 110 deixa o windfall para trás: resgate de 10% do supply
   transfere US$ 900 e quem fica sobe a US$ 111,11; resgate de
   50% transfere US$ 4.500 (quem fica a US$ 120,00); resgate de
   90% deixa os últimos 10% a US$ 200,00. É a T42 com sinal
   trocado: lá quem corre extrai, aqui quem sai cedo doa — e o
   incentivo vira **não** resgatar e comprar DOWN barato de quem
   precisa sair (prêmio secundário, primo da T40).
2. **Mintar antes da contagem dilui — se o W for fixo.** Fork já
   ocorrido é quantidade fixa: mint de 10% a US$ 100 antes de o
   W=10% entrar no NAV compra 90 DOWN que valem US$ 109,09 —
   ganho de US$ 818,18 tirado dos incumbentes; mint de 50%
   extrai US$ 3.000 e derruba o preço justo a US$ 106,67. Mas se
   o snapshot ainda não aconteceu e o W é proporcional ao saldo,
   o mint aumenta o próprio W (US$ 9.900) e ninguém é diluído:
   preço US$ 110,00, transferência zero. **Fixo vs proporcional
   decide se existe jogo de timing** — e a data do snapshot vs
   data da contagem é onde o jogo mora.
3. **Contar a valor de face recria a corrida da T42.** Windfall
   ilíquido (fork sem mercado, pontos sem preço) contado a face
   publica US$ 110 sobre equity realizável de US$ 105 (haircut
   50%): resgate de 10% a 110, pago do líquido, extrai US$ 450
   e deixa quem fica a US$ 104,44. Contar cedo demais e contar
   tarde demais erram em direções opostas; a saída que zera os
   dois é claim in-kind pro-rata (100 ex-windfall + claim de 10,
   sem corrida) — que exige a mesma peça nova da T55: um IOU
   destacável do crédito.
4. **Quem fica com o W em silêncio é o maior número da tabela.**
   Se custodiante/venue retém a distribuição, os holders perdem
   os US$ 9.000 inteiros contra o contado — mais que qualquer
   transferência entre coortes acima. E alocar ao seguro não é
   neutro: preço fica US$ 100,00, mas o buffer de 10% do NAV
   cobre o shortfall além da fronteira de +100% até +110% —
   windfall virando fronteira, primo da T25/T46, ao custo de o
   holder nunca ver o ganho. Até o vault terminal entra: W
   chegando após NAV zero revive o DOWN a US$ 10,00 se for dos
   holders — ou some se a regra for "terminal é terminal".

## Trade-off e recomendação (sem decidir)

A favor de tratar: a regra declarativa ("direitos acessórios são
dos holders, contados quando realizáveis, claim in-kind até lá"
ou "são do seguro") é barata e fecha jogo de timing e retenção
silenciosa de uma vez. Contra desenho novo: `W` é grade sem
fonte, a existência e os termos de repasse variam por
colateral/venue e não foram verificados, claim in-kind é peça
nova (IOU) para evento talvez raro, e contar windfall no NAV
mistura ativo ilíquido no preço de mint/resgate (a corrida do
item 3). Recomendação: verificar no M4, por colateral e venue
candidatos, se fork/airdrop/pontos são repassados e sob quais
termos; declarar a regra de propriedade e de contagem junto das
regras de impairment (T42) e congelamento (T55); decidir junto
com o pacote §10, a T22, a T40, a T42 e a T55. Nenhuma mudança
de contrato nesta rodada.
