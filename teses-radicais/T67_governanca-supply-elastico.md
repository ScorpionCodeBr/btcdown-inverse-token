# Tese 67 — Governança com supply elástico: o voto é alugável

**Fonte:** `simulation/sim_t67_governanca_supply_elastico.py` +
`simulation/results_t67_governanca_supply_elastico.csv` (self-checks
passam; cenário 80 da simulação principal cruza os números). **Não é
decisão tomada.** Nada aplicado ao contrato.

## A pergunta

A Fase 3 planeja "governança com timelock" (whitepaper §11; a T58
precificou a chave owner única), mas nenhum documento diz **qual
token vota**. Se for o próprio DOWN, há um problema estrutural que
token de governança comum não tem: o supply é **elástico** e cada
token é **resgatável ao NAV**. Poder de voto não se compra — se
**aluga**: deposita BTC, minta a maioria, vota, resgata, e o custo
líquido é só a taxa de ida e volta. A pergunta: quanto custa
controlar a governança em cada desenho (compra, mint, flash loan,
timelock, lock, poder ponderado por tempo, quorum), e qual desenho
sobrevive ao supply elástico?

## Modelo

NAV0 = US$ 90.000, supply 900 DOWN a US$ 100 (exemplo de
referência), taxa de 10 bps/lado (teto do invariante; 5 bps também
medido). Mintar uma fração `q` do supply **pós-mint** exige
depositar `q/(1−q)` do NAV — maioria (q = 50%) exige depósito
igual ao NAV inteiro, porque o mint dilui o próprio atacante.
Ida e volta com BTC parado devolve `(1−f)²` do depósito: custo
`D·(1−(1−f)²)` ≈ 0,20% de `D` a 10 bps/lado. Flash loan: grade
ilustrativa de 9 bps sobre o emprestado, sem fonte no repo.

## Números medidos

- **Comprar a maioria no secundário, ao NAV:** US$ 45.000 na base
  — mas o custo **cai com o NAV**: US$ 67.500 após um dia de BTC
  −50% (NAV US$ 135 mil), **US$ 22.500 após BTC +50%** (NAV
  US$ 45 mil) e US$ 4.500 após BTC +90% (NAV US$ 9 mil). Controle
  é mais barato exatamente no estado de estresse, quando o vault
  está ferido e a governança mais importa. (Ao NAV, sem o desconto
  da T40 nem impacto de comprar metade do float — na prática o
  secundário pode ser mais barato ou inviável por liquidez, T62.)
- **Mintar a maioria e resgatar:** depósito de US$ 90.000 (1 BTC),
  custo líquido de **US$ 179,91** a 10 bps/lado (US$ 89,98 a
  5 bps) com BTC parado — 0,20% do NAV contra 50% do NAV da
  compra. Frações menores: 10% do supply pós-mint custa depósito
  de US$ 10.000 e US$ 19,99 de taxas; 25% custa US$ 30.000 /
  US$ 59,97. O capital volta; o que se paga é o aluguel.
- **Flash loan:** se o snapshot lê saldo corrente, nem o capital é
  do atacante: empresta 1 BTC, minta, vota, resgata, repaga na
  mesma transação — custo US$ 260,91 na grade de 9 bps. Snapshot
  em bloco anterior à proposta bloqueia o flash para aquela
  proposta, mas não o mint antecipado de quem propõe a própria
  proposta (o snapshot da criação já inclui o mint feito antes).
- **Timelock sozinho não defende:** se o resgate é livre enquanto
  a execução espera, o atacante vota, resgata e some antes da
  execução — custo idêntico de US$ 179,91 com timelock de 7 dias
  ou de 70. O timelock protege contra execução surpresa, não
  contra voto alugado.
- **Lock até a execução defende pelo risco, não pela taxa:** com o
  depósito majoritário travado, o atacante carrega exposição −1x
  de US$ 90.000 — um dia de BTC +10% custa **US$ 9.000** (e um dia
  de −10% **ganha** US$ 9.000: o lock é uma aposta, não um custo
  certo). O arrasto esperado do lateral cobra sempre: 10 dias a
  ±10% (caminho do cenário 3) perdem US$ 7.889,66; 30 dias a ±2%
  (cenário 18) perdem US$ 1.053,03. Hedge externo em BTC neutraliza
  o delta, mas paga funding/spread e exige capital dos dois lados.
- **Poder ponderado por tempo** (`saldo × min(dias,30)/30`, holders
  antigos totalmente "temperados"): mintar a maioria nominal dá
  só **3,23%** do poder no dia 1 e 18,92% no dia 7; superar os
  temperados no dia 7 exige mintar 3.857 DOWN (depósito de
  US$ 385.714, 4,3x o NAV) e no dia 1, 27.000 DOWN (US$ 2,7 mi,
  30x o NAV). É a defesa que escala contra o mint — ao preço de
  holder novo legítimo também votar fraco por 30 dias.
- **Quorum e turnout:** com turnout de 10% do supply e **sem
  quorum**, mintar 91 DOWN (depósito US$ 9.100, custo US$ 18,19)
  vence qualquer votação. Quorum de 20% do supply pós-mint sobe o
  piso para 225 DOWN (depósito US$ 22.500, custo US$ 44,98) —
  ajuda, mas continua sendo aluguel, não compra.

## Leitura

O problema não é a governança; é **qual ativo vota**. DOWN é um
claim resgatável sobre o NAV: seu supply responde a depósito, então
qualquer regra "1 token = 1 voto" com snapshot corrente precifica o
controle em ~0,20% do NAV (taxas), e o preço de compra da maioria
ainda **cai pela metade no dia de BTC +50%**. As defesas que
funcionam cobram tempo ou risco, não taxa: lock até a execução
(expõe o atacante ao −1x), poder ponderado por tempo de posse
(exige depósito múltiplo do NAV para ataque rápido) ou um token de
governança separado, de supply fixo, cujo custo de maioria é o
valor de mercado dele — desacoplado do NAV e não mintável. Cada uma
cobra um preço de desenho: lock afasta holder legítimo de votar,
ponderação atrasa quem entra, token separado cria uma classe com
poder sem exposição ao produto (pode votar taxa para si sem segurar
DOWN). E há o desalinhamento de fundo: quem segura DOWN lucra com
BTC caindo — governança de holders é governança de vendidos, que
vota sobre taxa, seguro e limites com esse viés declarado.

## Trade-offs

- **Token de governança separado (supply fixo):** custo de controle
  vira preço de mercado, sem mint nem flash; contra: poder sem
  exposição, distribuição inicial vira a decisão real, mais um
  ativo para lançar/liquidez.
- **DOWN vota com poder ponderado por tempo + quorum:** mantém um
  token só; ataque rápido exige depósito de múltiplos do NAV;
  contra: complexidade de checkpoint por idade, holder novo vota
  fraco, ataque paciente (30 dias) volta ao custo de US$ 179,91
  mais o arrasto do lock implícito.
- **DOWN vota com lock até a execução:** simples de explicar;
  contra: o lock é aposta simétrica (ganha se BTC cair), hedgeável
  por fora, e afasta participação legítima.
- **Multisig permanente, sem DAO:** a T58 já precificou a chave
  única; multisig com timelock pode ser o ponto final honesto para
  um vault deste tamanho, declarando que "governança" é custódia
  compartilhada, não voto de holder.

## O que decidir

1. Qual ativo vota na Fase 3 — DOWN, token separado de supply fixo,
   ou multisig permanente sem voto de holder?
2. Se DOWN votar: poder ponderado por tempo (cap de quantos dias?)
   e quorum de quanto — aceitando que ataque paciente de 30 dias
   custa ~0,20% do NAV mais arrasto?
3. Lock até a execução é exigido de quem vota, ou o timelock é só
   atraso de execução (declarando que não defende contra aluguel)?
4. O viés de vendido dos holders é declarado no desenho (quem vota
   lucra com BTC caindo), ou a governança fica restrita a
   parâmetros onde esse viés não morde?

Decidir junto com a T58 (chave owner), o pacote §10 e a Fase 3 do
roadmap.

## Ressalvas

BTC parado no ida-e-volta (movimento durante o voto é o caso do
lock, medido à parte); compra de maioria ao NAV sem desconto T40,
impacto ou limite de float (T62); taxa de flash loan é grade
ilustrativa sem fonte; snapshot/checkpoint assumidos nas formas
declaradas (implementações reais variam — medir é desenho da
Fase 3); hedge externo do lock não precificado além da menção;
turnout de 10% é grade; caminhos laterais são os dos cenários 3 e
18, sem série real (M9).
