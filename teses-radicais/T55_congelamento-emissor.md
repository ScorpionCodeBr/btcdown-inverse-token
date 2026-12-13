# Tese 55 — Congelamento pelo emissor do colateral: o freeze migra para o lastro

> Tese radical, 2026-12-12. Não é decisão tomada. Números de
> `simulation/sim_t55_congelamento_emissor.py` (stdlib only,
> self-checks passam) e `results_t55_congelamento_emissor.csv`;
> cenário 68 da simulação principal cruza os mesmos números. As
> grades de `φ`/`ρ` são ilustrativas, sem fonte no repo — quais
> ativos de colateral de fato expõem poder de congelamento do
> emissor, e sob qual processo, é verificação do M4, não afirmação
> desta tese sobre nenhum contrato específico.

## A premissa questionada

A tabela comparativa do README diz que ninguém pode congelar o
DOWN ("Nobody, it's an ERC-20"). Isso é verdade do token DOWN em
si — mas o lastro é um ativo emitido (wBTC no desenho atual, USDC
no pacote §10). Se o emissor do colateral puder congelar/listar o
endereço do vault, o token continua transferível e o resgate paga
zero: o congelamento não some, ele **migra do token para o
lastro**. A T42 precificou corrida sob impairment genérico e a
T54 o depeg; nenhuma precificou a imobilização binária do saldo,
que é um impairment de liquidez mesmo quando o valor se recupera
integralmente.

Modelo (BTC parado, saldo na âncora): NAV publicado US$ 90.000,
supply 900 DOWN a US$ 100. `φ` = fração congelada do saldo de
colateral do vault; `ρ` = recuperação eventual da parte congelada
(0 = nunca, 1 = integral, só atraso).

```
líquido     = (1−φ)·NAV_pub
equity_real = (1−φ+ρ·φ)·NAV_pub
```

Congelamento por endereço é tudo-ou-nada por endereço: vault de um
endereço só é `φ = 100%`. `φ = 50/25/10%` significa saldo dividido
em 2/4/10 endereços (ou pernas `α` da T45) com **um** congelado.
Congelamento correlacionado de todos os endereços volta a
`φ = 100%`, qualquer que seja a divisão.

## Números

| Caso | NAV publicado | Líquido | Equity real | Extração da corrida | Preço de quem fica |
|---|---:|---:|---:|---:|---:|
| Sem congelamento | US$ 90.000 | US$ 90.000 | US$ 90.000 | US$ 0 | US$ 100,00 |
| φ=100%, ρ=0 (1 endereço) | US$ 90.000 | US$ 0 | US$ 0 | — (ninguém resgata) | US$ 0,00 |
| φ=100%, ρ=100% (só atraso) | US$ 90.000 | US$ 0 | US$ 90.000 | — | US$ 100,00 |
| φ=50%, ρ=0, corrida máxima | US$ 90.000 | US$ 45.000 | US$ 45.000 | **US$ 22.500** | US$ 0,00 |
| φ=25%, ρ=0, corrida máxima | US$ 90.000 | US$ 67.500 | US$ 67.500 | **US$ 16.875** | US$ 0,00 |
| φ=10%, ρ=0, corrida máxima | US$ 90.000 | US$ 81.000 | US$ 81.000 | **US$ 8.100** | US$ 0,00 |
| φ=50%, ρ=50%, corrida máxima | US$ 90.000 | US$ 45.000 | US$ 67.500 | US$ 11.250 | US$ 50,00 |
| φ=50%, ρ=100%, corrida | US$ 90.000 | US$ 45.000 | US$ 90.000 | US$ 0 (só liquidez) | US$ 100,00 |
| Mint de 10% com φ=50%, ρ=0 | US$ 90.000 | US$ 45.000 | US$ 45.000 | −US$ 4.090,91 (quem entra subsidia) | US$ 54,55 |
| Pro-rata in-kind, φ=50%, ρ=0 | US$ 90.000 | US$ 45.000 | US$ 45.000 | US$ 0 | US$ 50,00 |
| Pausa total, φ=50%, ρ=0 | US$ 90.000 | US$ 45.000 | US$ 45.000 | US$ 0 | US$ 50,00 |
| φ=100%, BTC −50% (pós-settle) | US$ 135.000 | US$ 0 | US$ 0 (ρ=0) | — | US$ 0,00 |
| φ=100%, BTC +50% (pós-settle) | US$ 45.000 | US$ 0 | US$ 0 (ρ=0) | — | US$ 0,00 |

## Leitura

1. **Um endereço, um interruptor.** No desenho de um vault só, o
   congelamento do endereço zera a liquidez inteira sem tocar no
   NAV publicado nem na transferibilidade do DOWN: US$ 90.000
   publicados, US$ 0 resgatáveis. Nem o crash salva — com BTC
   −50% o NAV publicado sobe para US$ 135.000 e o líquido continua
   US$ 0: o ganho fica tão preso quanto o principal. É o único
   estado em que o produto acerta a direção, acerta o número e
   mesmo assim não paga.
2. **Dividir o saldo limita `φ`, mas a corrida zera quem fica em
   qualquer `φ`.** Com resgate aberto ao preço publicado pago do
   líquido, os primeiros `1−φ` do supply resgatam a 100 centavos e
   esgotam o líquido; a extração é `(1−φ)·φ·(1−ρ)·NAV` (US$ 22.500
   a φ=50%, US$ 16.875 a 25%, US$ 8.100 a 10%, ρ=0) e quem fica
   detém só o crédito congelado — preço US$ 0,00 a ρ=0 mesmo com
   φ=10%, onde 90% do supply saiu inteiro. Dividir endereços corta
   a extração, não protege o último holder; e só funciona se o
   congelamento for não-correlacionado (um emissor congelando
   todos os endereços do vault volta a φ=100%).
3. **Recuperação integral não elimina a corrida, só muda a moeda
   dela.** A ρ=100% a extração de valor é zero, mas os primeiros
   levam toda a liquidez e quem fica leva todo o atraso — corrida
   puramente de liquidez, racional para quem precisa sair. A
   ρ=50% (φ=50%) a extração é US$ 11.250 e quem fica termina a
   US$ 50,00, metade do preço publicado. Ou seja: a regra de
   resgate durante o congelamento decide a distribuição mesmo
   quando o desfecho final é benigno.
4. **Mint aberto durante o congelamento é subsídio de entrada.**
   Depositar US$ 9.000 líquidos ao preço publicado com φ=50%,
   ρ=0 compra 90 DOWN que valem US$ 4.909,09 em equity real
   (preço real US$ 54,55): transferência de US$ 4.090,91 para os
   incumbentes — e o dinheiro novo ainda financia a saída de quem
   corre. Pausar só o resgate e não o mint (ou vice-versa) escolhe
   quem paga; as defesas que zeram a extração são pausa total
   (ninguém sai, preço de quem fica US$ 50,00) e resgate pro-rata
   in-kind (cada resgate leva `(1−φ)` líquido + `φ` em crédito
   congelado — exige um IOU do crédito, peça nova de desenho).
5. **O pacote §10 não escapa; troca de emissor.** USDC também é
   ativo emitido: a pergunta "o emissor pode congelar o vault?"
   vale para as duas pernas, e o `α` da T45 vira também teto de
   `φ` por emissor (α=0,5 limita um congelamento a φ=50% se só uma
   perna travar). Fundo de seguro no mesmo endereço/token congela
   junto (mesma lição da T54 para o depeg); seguro em endereço e
   ativo separados só ajuda no caso não-correlacionado. E a linha
   do README precisa da qualificação: ninguém congela o DOWN; o
   emissor do colateral pode imobilizar o lastro — corrigida nesta
   rodada nos dois READMEs.

## Trade-off e recomendação (sem decidir)

A favor de tratar: é o estado que quebra a promessa central
("resgate sempre em BTC") sem nenhum número do desenho se mover, e
a defesa declarativa (regra de resgate sob congelamento) é barata.
Contra desenho novo: `φ`/`ρ` são grades sem fonte, a existência e
o processo do poder de congelamento variam por ativo e não foram
verificados no repo, e dividir saldo em N endereços multiplica
keeper/reconciliação (T27) contra um evento correlacionado que a
divisão não resolve. Recomendação: verificar no M4, por ativo de
colateral candidato (wBTC, tBTC, USDC), se existe poder de
congelamento do emissor e sob qual processo; declarar a regra de
resgate sob congelamento (pausa total vs pro-rata in-kind) junto
da regra de impairment da T42; decidir junto com o pacote §10, a
T27, a T42, a T45 e a T54. Nenhuma mudança de contrato nesta
rodada.
