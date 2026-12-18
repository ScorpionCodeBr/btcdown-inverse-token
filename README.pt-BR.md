# BTCDOWN Inverse (DOWN)

**O short de bitcoin que cabe na sua carteira.**

Apostar na alta do bitcoin é fácil: você compra e guarda. Apostar na queda
não é: precisa de conta em corretora, margem, funding e medo de liquidação
no meio da noite. Quase ninguém sabe shortear bitcoin — e não deveria
precisar saber.

O DOWN resolve isso transformando o short num token. Você compra DOWN,
guarda na sua própria carteira como qualquer cripto, em autocustódia, e
o vault faz o short por você. Sobe quando o BTC cai, cai quando o BTC
sobe, com alvo de -1x o retorno semanal do BTC. No desenho adotado
(abaixo), é lastreado em USDC num vault com short perpétuo de 1x,
rebalanceado em lote semanal; o resgate paga a stablecoin por padrão,
com swap de saída opt-in para BTC.

**Status: MVP educacional, não auditado. Não faça deploy em mainnet e não
use dinheiro real.**

**Medido em histórico real (2020–2026, funding liquidado, todos os custos que escalam com o NAV — [docs/REAL_HISTORY.md](docs/REAL_HISTORY.md)):** em todas as janelas de 26 semanas em que o BTC caiu pelo menos 20%, o desenho puro terminou positivo líquido (mediana +44,7%, pior +2,6%; 2022: +100,7% com BTC −64,7%). Lateralizado, ele sangra (mediana −11,5% por 26 semanas); na alta perde forte (mediana −41,5%); comprar e segurar pelo histórico inteiro é −97,7%. É instrumento tático de queda, nunca poupança. A inteligência stop-only opcional salva na alta, mas pode perder a queda — desligada por padrão, de propósito.

## Direção aprovada (2026-12-15) — leia isto primeiro

O responsável pelo projeto aprovou o pacote crível em 2026-12-15. É esta a
direção implementada no vault V2 (lote semanal e runbook abaixo).
Seções rotuladas "legado" descrevem o MVP antigo (colateral wBTC,
short 2x, liquidação diária), mantido como esqueleto educacional
testado e **substituído** como desenho de produto:

- **Colateral em USDC** (stablecoin em dólar), não em BTC. O risco novo está
  declarado: um despeg atinge o próprio colateral (cenário 25 da simulação:
  USDC a US$ 0,87 corta 13% do NAV com o BTC parado) e o resgate precisa de
  um swap de saída de volta para BTC (cenário 26).
- **Alvo de short de 1x** — exposição de -1x sem alavancagem: com colateral
  em dólar não há perna comprada para cancelar, então o short é 1x o NAV,
  não 2x. O zero do NAV no modelo sai de ~+50% por período (legado 2x)
  para +100%; um perp real liquida antes — cerca de +81% emulado com o
  buffer de caixa de 10% e sem top-up (docs/CALIBRATION.md).
- **Batching semanal** de fluxos e liquidação, em vez de liquidar a cada
  operação.
- **Liquidação preguiçosa (lazy settlement)**: depósitos, resgates e
  rebalanços não fecham e reabrem a posição inteira; o NAV carrega o PnL não
  realizado e o funding acumulado, e só o delta é negociado.
- **Execução maker por desvio** (ordens limite quando o preço sai da banda),
  não ordens a mercado por calendário.
- **Reconciliação de notional**: a contabilidade lê o notional que a venue
  realmente detém e sinaliza o desvio contra o alvo — ordem pendente ou
  falha nunca é precificada como se tivesse executado. O vault legado já
  expõe essa checagem (`targetShortNotionalUsd()` / `notionalDriftBps()`);
  o redesenho a mantém contra o alvo de 1x.

Substituídos onde conflitarem com o acima: colateral em BTC (wBTC/tBTC) com
short de 2x, liquidação cheia diária a cada operação, rebalanço por
calendário/taker e toda tese ou recomendação que assuma isso (os cenários
ficam como evidência medida, não como plano). A venue continua sendo
escolhida por qualidade de execução — taxas maker, funding, comportamento
da execução assíncrona e o caminho de custódia/ponte da margem — sem nome
fechado aqui. Sem mainnet, sem dinheiro real: o redesenho roda só
localmente, contra venue emulada (o `DeployV2` recusa chains não
locais), até existirem adapter real, auditoria e governança com
timelock; testnet pública é limite pós-v1.0, não passo de agora.

**Disclaimer: acreditamos no poder do bitcoin. A ideia do BTCDOWN não é
torcer pela queda do bitcoin — é aproveitar a janela de queda para formar
caixa e comprar bitcoin na baixa, assim que a ascensão for percebida. Ou
seja: usamos as quedas para aumentar o estoque de bitcoin.**

## Início rápido — cerca de 5 minutos (mais a instalação do Foundry, se precisar)

```bash
git clone https://github.com/ScorpionCodeBr/btcdown-inverse-token.git
cd btcdown-inverse-token

# 1. Veja a matemática em uma tela, sem instalar nada (evidência completa
#    com 169 cenários: rode sem --summary; --help lista as opções)
python3 simulation/simulate.py --summary

# 2. Rode a suíte de testes (precisa do Foundry: curl -L https://foundry.paradigm.xyz | bash && foundryup;
#    se `forge` não for encontrado depois: export PATH="$HOME/.foundry/bin:$PATH")
forge install --no-git --shallow OpenZeppelin/openzeppelin-contracts@v5.0.2 foundry-rs/forge-std@v1.9.4
forge test

# 3. Use localmente de ponta a ponta (anvil novo, venue emulada): depósito,
#    BTC -50%, resgate total — ver docs/RUNBOOK_V2.md (em inglês)
bash script/runbook_e2e.sh
```

Saída esperada: o resumo da simulação imprime os cinco resultados centrais em cerca de 20 linhas; sem `--summary`, imprime os 169 cenários e salva `simulation/results.csv`; os testes reportam **276 passando, 0 falhas, 1 pulado** (o pulado é o contrato de fork na Arbitrum — 2 testes — que precisa de `ARBITRUM_RPC_URL`; com ele, 278 passam). Aceitação de ponta a ponta em [`docs/ACCEPTANCE.md`](docs/ACCEPTANCE.md); operação local do desenho adotado em [`docs/RUNBOOK_V2.md`](docs/RUNBOOK_V2.md).

## Por que isso importa

| | Short na corretora | DOWN |
|---|---|---|
| Onde fica a posição | Conta na corretora | Sua carteira |
| Quem pode congelar | A corretora | Ninguém congela o DOWN em si — mas o emissor do colateral pode imobilizar o lastro (T55) |
| Margem e liquidação | Você gerencia | O vault gerencia |
| Precisa de conta | Sim | Não, só uma carteira |
| Transferível | Não | Sim, como qualquer token |

Você não precisa saber operar perpétuo para carregar uma tese de queda.
E pode carregar essa tese por semanas ou meses sem operar todo dia:
numa queda constante o token compõe a favor — BTC -10% ao dia por 10 dias
leva o NAV a +159,37% na simulação. Mas seja honesto com você mesmo:
em mercado lateral e volátil ele tem decay (-8,77% em 10 dias no cenário
simulado, mesmo com o BTC terminando no mesmo preço), e se o BTC subir
muito o DOWN pode ir a zero. É aposta, não poupança — e os números ruins
estão neste repo junto com os bons.

## Quer ajudar a construir? Este projeto precisa de você

Este é um MVP aberto, no começo — e é justamente por isso que ajudar
agora faz diferença. Quem contribuir agora não está só corrigindo um
detalhe: está decidindo como o primeiro token inverso de bitcoin com
autocustódia vai funcionar.

O que mais falta, e onde sua ajuda muda o jogo:

- **O adapter real (o maior gap):** hoje a GMX é só um stub. Implementar
  o adapter GMX v2 ou Hyperliquid é o passo que tira o projeto do papel.
- **Rodar e endurecer os testes:** os testes Foundry foram executados
  pela primeira vez em 2026-12-07 (Foundry 1.10.1), com 28 testes e 0 falhas;
  hoje são 276 testes passando offline, 0 falhas, 1 pulado (o contrato de
  fork na Arbitrum — 2 testes com wBTC real + preço real do Chainlink;
  o segundo cobre o resgate após queda de 50% com wBTC real; pulados sem
  `ARBITRUM_RPC_URL`, passam com ele — com ele, 278 passam).
- **Keeper de rebalanceamento:** feito em 2026-12-08 — keeper descentralizado
  (Chainlink Automation ou Gelato) via `setKeeper`, com gatilho de 1 dia ou
  desvio de preço acima de 5%. A segunda fonte
  de preço (Pyth) já existe: o vault reverte se as fontes divergirem
  mais de 1%.
- **Revisão de segurança:** ler o vault com olhar crítico, achar falha,
  propor correção. Auditoria externa ainda não existe — sua revisão conta.

Você não precisa ser especialista em tudo. Sabe Solidity, DeFi, oráculos,
testes ou simulação? Tem uma tarefa para você. Comece por aqui: rode
`python3 simulation/simulate.py`, depois `forge test`, abra uma issue
com o que achou ou mande um PR. Discussão técnica é bem-vinda, e
crítica ao modelo também — se a matemática estiver errada, é melhor
descobrir agora, em público, do que depois.

O projeto é aberto, sem dono escondido e sem promessa de retorno.
Quem ajuda constrói reputação num problema real e difícil: como fazer
um inverso de bitcoin que qualquer pessoa consiga guardar na carteira.

## Como funciona em 1 parágrafo

Você enfileira um depósito em USDC (ou um resgate de DOWN) e ele liquida
no lote semanal, ao preço da época; entre lotes, o NAV carrega o PnL não
realizado do short de 1x e o funding acumulado (liquidação preguiçosa), e
só o delta é negociado, maker primeiro quando o preço sai da banda de
desvio. O preço do DOWN é o NAV do vault dividido pelo supply. Uma camada
de inteligência com limiares stop-only adotados por conselho
(`adoptedIntelligenceParams()`; entregue desativada e desligada por padrão depois da evidência de histórico real acima — ativá-la é ato expresso do dono, nunca passo rotineiro de deploy) manteria 1x
cheio na queda e estopa na reversão de subida entre lotes — medida em
`docs/INTELLIGENCE.md`. O vault legado (colateral BTC, 2x, diário) segue
como esqueleto educacional testado.

## Exemplo numérico (aritmética do modelo legado)

A tabela é a aritmética do modelo legado, mantida porque a checagem de referência da simulação a usa; o desenho adotado de 1x tem o mesmo caminho de NAV por época (NAV0 × (2 − P/P0)), com colateral em USDC e épocas semanais. Depósito de 1 BTC a US$ 90.000 cunha 900 DOWN a US$ 100 (NAV de US$ 90.000).

| BTC | NAV | DOWN | Resgate |
|---|---|---|---|
| US$ 90.000 | US$ 90.000 | US$ 100 | 1 BTC |
| US$ 45.000 (-50%) | US$ 135.000 | US$ 150 | 3 BTC |
| US$ 135.000 (+50%) | US$ 45.000 | US$ 50 | 0,33 BTC |

Se o BTC dobrasse num só período sem rebalanceamento, o NAV zeraria no modelo bruto. O lote semanal só reinicia essa janela a cada semana: uma alta espalhada por várias semanas é sobrevivível, mas uma alta de ~100% numa só época zera o NAV (no desenho adotado de 1x, esse é também o limite de liquidação; o limite de +50% era do legado 2x — cenário 20 da simulação, histórico). O token também tem decay
de volatilidade: com o BTC lateral e oscilando 10% por 10 dias, o NAV cai
8,77% mesmo com o BTC terminando no mesmo preço. Detalhes e fórmulas em
`WHITEPAPER.md` e `docs/ECONOMICS.md`.

## Estrutura do repo

```
README.md                  este arquivo
WHITEPAPER.md              whitepaper completo
docs/                      19 documentos (em inglês): ARCHITECTURE, ECONOMICS,
                           RISKS, ROADMAP, REAL_HISTORY, REDESIGN_USDC_1X,
                           WEEKLY_BATCH, LAZY_SETTLEMENT, MAKER_EXECUTION,
                           RECONCILIATION_GATE, CALIBRATION, INTELLIGENCE,
                           ACCEPTANCE, RUNBOOK_V2, OWNER_DECISIONS, V1_CHECKLIST,
                           CRANK_INCENTIVES, GAS_AND_LIMITS, PERFORMANCE
contracts/
  BTCDown.sol              ERC-20 DOWN (mint/burn só pelo vault)
  BTCDownVaultV2.sol       desenho adotado: colateral USDC, short 1x, lote semanal
  libraries/               subsistemas V2 (contabilidade, gate, inteligência,
                           cranks, liquidação, fluxos)
  BTCDownVault.sol         vault legado (wBTC, 2x, diário) — substituído
  ChainlinkOracle.sol      adaptador IOracle sobre um feed Chainlink (+ sequenciador L2)
  interfaces/              IOracle, IPerpAdapter, ILazyPerpAdapter
  adapters/
    MockLazyPerpAdapter.sol venue emulada do V2 (só testes/local)
    MockPerpAdapter.sol    perp simulada do vault legado
    GMXAdapter.sol         STUB — todas as funções revertem (TODO)
  mocks/                   MockOracle, MockWBTC, MockUSDC (só testes)
test/                      26 suítes Foundry, 276 testes passam offline
                           (fork pulado sem ARBITRUM_RPC_URL; com ele, 278)
script/
  DeployV2.s.sol           deploy do desenho adotado (só chains locais)
  runbook_e2e.sh           RUNBOOK_V2 de ponta a ponta em anvil novo
  Deploy.s.sol             deploy legado (testnet/local)
simulation/
  simulate.py              cenários sintéticos do NAV -1x (só stdlib)
  real_history.py          histórico real 2020-2026 (docs/REAL_HISTORY.md)
  forward_measurement.py   registro forward, leituras pré-fixadas
  README.md                como rodar
  results.csv              saída da simulação (gerado)
foundry.toml  .gitignore  LICENSE (MIT)
```

## Como rodar a simulação

```bash
python3 simulation/simulate.py
```

Imprime 169 cenários: os 26 cenários centrais (queda de 50%, alta de 50%, lateral volátil, queda
prolongada, alta prolongada, alta de 100% em um dia — NAV zero, lateral volátil com funding de −10 bps/dia, lateral volátil LÍQUIDA da liquidação diária total a taxas taker da Hyperliquid, queda prolongada LÍQUIDA da mesma liquidação, lateral volátil LÍQUIDA da liquidação semanal a taxas maker da Hyperliquid, lateral volátil LÍQUIDA da liquidação diária às mesmas taxas maker, lateral volátil com funding de +3 bps/dia — baseline da Hyperliquid, o short recebe — lateral volátil com o mesmo funding LÍQUIDA da liquidação semanal às mesmas taxas maker, lateral volátil com o mesmo funding e a mesma liquidação semanal mais uma taxa de performance de 20% sobre o funding recebido, lateral volátil com o mesmo funding e a mesma liquidação semanal mais uma taxa anual de 1% sobre o NAV, queda de 50% com o short de apenas 0,8x — empréstimo spot com LTV de 80%, Tese 6 — e lateral volátil com o mesmo short de 0,8x, lateral de volatilidade realista por 30 dias (±2% ao dia) e o mesmo caminho LÍQUIDO da pilha completa de custos da liquidação diária (taker + borrow + impacto), o dia de alta de 50% com o short liquidado no limite de liquidação de +50% (NAV LIQ 0, cenário 20), o mesmo caminho de alta de 60% ao dia com o short liquidado no dia 1 (NAV LIQ 0, cenário 21) e o dia de alta de 45% logo abaixo do limite (NAV bruto e LIQ 49.500, cenário 22), o caminho lateral de volatilidade intermediária por 30 dias (±5% ao dia, cenário 23) e o mesmo caminho LÍQUIDO da pilha completa de custos da liquidação diária (cenário 24), o estresse de despeg do USDC (cenário 25: BTC parado, USDC a US$ 0,87 nos dias 2–8 — NAV PEG 78.300, DOWN 87, resgate 0,87 BTC — e de volta a US$ 1,00, NAV de volta a 90.000) e o estresse do swap de resgate (cenário 26: o caminho do cenário 4 com um swap de saída de 100 bps — resgate SWAP 7,3644 BTC em vez de 7,4388, haircut de 0,0744 BTC), mais 143 cenários de teses cruzados (27–169, T15–T156, documentados em `simulation/README.md`) e salva `simulation/results.csv`. O script
verifica no fim se os cenários 1 e 2 batem com o exemplo de referência, se o cenário 6 zera o NAV, se o cenário 7 termina abaixo do cenário 3 com os números esperados, se os cenários 12–13 terminam acima do cenário 3 com os números esperados, se os cenários 14–15 terminam abaixo do cenário 13 e acima do cenário 10 com os números e as reservas esperados, se os cenários 16–17 mostram o hedge via empréstimo spot se movendo junto com o BTC em vez de contra ele (cenário 16: NAV 81.000 no dia de −50%; cenário 17: NAV 90.656,45 no caminho lateral), se os cenários 18–19 medem o decaimento com volatilidade realista (−1,17% em 30 dias a ±2% ao dia, contra −24,1% ao mês extrapolado dos ±10% do cenário 3) e a pilha completa de custos (0,30% do NAV por dia, −66,6% ao ano) com os números esperados, e se os cenários 20–22 medem o limite de liquidação (cenário 20: NAV bruto 45.000 com NAV LIQ 0; cenário 21: NAV bruto 36.000 e depois 14.400 com NAV LIQ 0 desde o dia 1; cenário 22: NAV bruto e LIQ 49.500, DOWN 55, resgate 0,3793 BTC), e se os cenários 23–24 completam a escada de volatilidade (cenário 23: NAV 83.781,36, −6,91% em 30 dias a ±5% ao dia, entre os −24,06% ao mês do cenário 3 a ±10% e os −1,17% do cenário 18 a ±2%; cenário 24: NAV líquido 76.535,21, −14,96%, abaixo do NAV líquido 81.276,09 do cenário 19 e do NAV líquido 80.624,06 do cenário 8), e se os cenários 25–26 quantificam o resto do M6 (cenário 25: NAV PEG 78.300 durante o despeg e 90.000 com o repeg; cenário 26: resgate SWAP 7,3644 BTC, haircut de 0,0744 BTC, 2,48x o haircut do resgate do cenário 1 aos mesmos 100 bps).

Resultado verificado: queda de 50% => NAV US$ 135.000, DOWN US$ 150,
resgate 3 BTC; alta de 50% => NAV US$ 45.000, DOWN US$ 50, resgate
0,33 BTC; lateral volátil por 10 dias => NAV -8,77%; alta de 100% em um dia
=> NAV US$ 0, DOWN US$ 0, resgate 0 BTC (vault terminal); lateral volátil com funding de -10 bps/dia
=> NAV -10,60%, DOWN US$ 89,40, resgate 0,8940 BTC; lateral volátil com funding de +3 bps/dia (baseline da Hyperliquid) => NAV -8,21%, DOWN US$ 91,79, resgate 0,9179 BTC; mesmo funding LÍQUIDO da liquidação semanal a taxas maker => NAV -8,27%, DOWN US$ 91,73, resgate 0,9173 BTC; mesmo funding e mesma liquidação semanal mais uma taxa de performance de 20% sobre o funding recebido => NAV -8,38%, DOWN US$ 91,62, resgate 0,9162 BTC, reserva US$ 99,13 (cerca de 1,9x o custo da liquidação semanal); o mesmo com uma taxa anual de 1% sobre o NAV no lugar => NAV -8,30%, DOWN US$ 91,70, resgate 0,9170 BTC, reserva US$ 22,64 (cerca de 44% do custo da liquidação semanal); queda de 50% com o short de apenas 0,8x — o maior short que um empréstimo spot financia com LTV de 80% (Tese 6) — => NAV -10,00%, DOWN US$ 90, resgate 1,8 BTC: o token perde na queda, não inverte; lateral volátil com o mesmo short de 0,8x => NAV +0,73%, DOWN US$ 100,73, resgate 1,0073 BTC — ele se comporta como um long de +0,2x, não como o DOWN; lateral de volatilidade realista por 30 dias (±2% ao dia) ⇒ NAV −1,17%, DOWN US$ 98,83, resgate 0,9883 BTC — contra −24,1% ao mês a ±10% ao dia; mesmo caminho LÍQUIDO da pilha completa de custos da liquidação diária (taker 0,045%/lado + borrow 2 bps/dia + impacto 2 bps) ⇒ NAV líquido −9,69%, DOWN líquido US$ 90,31, resgate líquido 0,9031 BTC (0,30% do NAV por dia, −66,6% ao ano); o dia de alta de 50% liquida o short numa perp real (NAV bruto US$ 45.000, NAV LIQ US$ 0 — cenário 20), o caminho de alta de 60% ao dia liquida no dia 1 (NAV LIQ 0 — cenário 21) e o dia de alta de 45% sobrevive logo abaixo do limite (NAV US$ 49.500, DOWN US$ 55, resgate 0,3793 BTC — cenário 22); lateral de volatilidade intermediária por 30 dias (±5% ao dia) ⇒ NAV −6,91%, DOWN US$ 93,09, resgate 0,9309 BTC — entre −24,06% ao mês a ±10% e −1,17% a ±2% (cenário 23); mesmo caminho LÍQUIDO da pilha completa de custos da liquidação diária ⇒ NAV líquido −14,96%, DOWN líquido US$ 85,04, resgate líquido 0,8504 BTC — abaixo do NAV líquido 81.276,09 do cenário 19 (cenário 24); estresse de despeg do USDC com BTC parado ⇒ NAV PEG US$ 78.300, DOWN US$ 87, resgate 0,87 BTC durante o despeg e de volta a US$ 90.000 com o repeg (cenário 25); estresse do swap de resgate no caminho do cenário 4 ⇒ resgate SWAP 7,3644 BTC em vez de 7,4388, haircut de 0,0744 BTC (US$ 2.334,37) — 2,48x o do cenário 1 (cenário 26).

> **Nota (2026-12-10, M2 da revisão adversarial — baseline de funding é de 2025):** o funding de "+3 bps/dia (baseline da Hyperliquid)" dos cenários 12–15 é o baseline de **2025** (+21,9%/ano do NAV), não a taxa corrente — a taxa de 2026 até o fim de novembro é cerca de metade (5,6%/ano sobre o nocional, ≈ +11,2%/ano do NAV, ~+0,03%/dia). Os números dos cenários acima não mudam: são uma sensibilidade ao baseline de 2025, declarada como tal em `simulation/README.md`. Mas a conclusão que segue deles **não** é corrente: à taxa de 2026, a reserva do cenário 14 seria de ~US$ 50, cerca de **1,0x** o custo da liquidação semanal (US$ 51,29) — não 1,9x — então a taxa de performance de 20% sozinha **não** pagaria a liquidação semanal. A conclusão da taxa anual de 1% não muda (ela não depende do funding), e a recomendação da Tese 1 também não muda. Re-derivação completa em `RELATORIO_VIABILIDADE.md` (Teses 5 e 9) e `DECISOES_TESES_1_4_7.md`.

## Como rodar os testes (Foundry)

```bash
forge install --no-git --shallow OpenZeppelin/openzeppelin-contracts@v5.0.2 foundry-rs/forge-std@v1.9.4
forge test
```

Os testes cobrem mint (1 BTC => 900 DOWN), resgate após queda de 50%
(3 BTC) e após alta de 50% (0,33 BTC), NAV após -50% e +50%,
rebalanceamento, pausa e taxa de 0,10% (taxa acima de 10 bps reverte `FeeTooHigh`, 10 bps exatos são aceitos e 0 é permitido — o piso de 0,05% é política, não é imposto em código), além de liquidação de PnL e
funding em wBTC (inclusive funding liquidado em todo deposit e redeem),
as visões de entrada e PnL não realizado do adapter (`entryPrice()` é o
último preço liquidado e `unrealizedPnlUsd()` o PnL linear do short desde
a entrada — zero sem short, +US$ 90.000 a US$ 45 mil e −US$ 90.000 a US$
135 mil num short de US$ 180.000, zero de novo após o rebalanceamento
reancorar a entrada), NAV após fechamento de emergência, resgate total e funding órfão (incluindo funding órfão a pagar acima do fundo de seguro, que zera o fundo em vez de negativá-lo — e abaixo do fundo, que o drena parcialmente), e a
segunda fonte de preço (divergência acima de 1% reverte nos dois sentidos — secundária acima ou abaixo da primária — 1% exato é
aceito, fonte secundária obsoleta reverte, timestamp no futuro é tratado
como obsoleto, preço zero de qualquer fonte reverte com `ZeroPrice`), as guardas do próprio oráculo (um feed com decimais diferentes de 8 reverte `WrongDecimals` no construtor, `decimals()` retorna 8 — igual ao do feed — e uma resposta zero ou negativa reverte `InvalidAnswer` em vez de ser convertida para um uint256 enorme, e uma rodada incompleta — `answeredInRound < roundId` — reverte `IncompleteRound`, com `isFresh` falso para ela e para uma resposta inválida, inclusive no feed de uptime do sequenciador L2 — um "up" não computado na rodada mais recente pode esconder uma mudança de status pendente) e o `isFresh` do oráculo mock (fresco dentro da idade máxima, exatamente no limite de 1 hora, obsoleto depois dele — o caso do timestamp no futuro está coberto no adapter real em `ChainlinkOracle.t.sol`) e reconciliação do fundo de seguro quando o NAV zera, o resgate queimando DOWN direto do saldo de quem resgata (sem transferência nem allowance de DOWN para o vault), os limites de exposição (um depósito único acima de `maxDepositUsd` reverte `DepositTooLarge`, um depósito que levaria o NAV acima de `navCapUsd` reverte `NavCapExceeded`, os limites exatos são aceitos e baixar os tetos nunca bloqueia um resgate) e o keeper (só o owner ou o keeper definido com `setKeeper` pode rebalancear, `rebalanceNeeded()` é verdadeiro após 1 dia ou com desvio de preço acima de 5% — 5% exatos não bastam — `checkUpkeep` nunca reverte com preço obsoleto e lê "não precisa" com um mesmo após o gatilho de 1 dia (a Automação nunca chama um `performUpkeep` que reverteria `StalePrice`), um depósito reseta o timer de 1 dia, e `rebalanceNeeded()` é falso com o vault pausado (então a Automação não chama `performUpkeep`)), o circuit-breaker (um depósito reverte `CircuitBreakerTripped` enquanto o preço se moveu mais de 15% do preço do último rebalanceamento — 15% exatos não disparam — resgates nunca são bloqueados por ele, e só um rebalanceamento limpa o gatilho, então um resgate de poeira não desbloqueia depósitos; com o short fechado após um fechamento de emergência, um preço acima de 2x o preço do fechamento aciona o breaker — US$ 110k, +22% da âncora de US$ 90k — não `NavZero`, porque o vault não é terminal nesse caso), o fechamento de emergência funcionando com o vault já pausado antes (pausar, depois fechar — o fechamento não pode reverter `EnforcedPause` e deixar o short aberto), e um resgate que pagaria zero wBTC reverte `InsufficientOutput` em vez de queimar DOWN por nada (inclusive o resgate de DOWN sem valor após o NAV zerar, não só o pó de arredondamento de 1 wei), e um depósito de 1 satoshi que cunharia 0 DOWN reverte `InsufficientOutput` também (só com o preço do BTC em pó — DOWN a ~US$ 200 após uma queda de ~100% — quando o depósito vale menos que 1 wei de DOWN), e funding devido acima do NAV zera o NAV em vez de negativá-lo, tornando o vault terminal (um depósito posterior reverte `NavZero` com o preço zero do DOWN), e as guardas de valor zero (`deposit(0)`, `redeem(0)` e `depositInsurance(0)` revertem `ZeroAmount`), e as guardas de endereço zero (os construtores do vault e do oráculo revertem `ZeroAddress` com endereço zero, o construtor do vault reverte `ZeroPrice` com preço de referência inicial zero — um preço zero dividiria todo cálculo de NAV por zero — e o construtor do vault reverte `WrongDecimals` com um token de colateral ou qualquer oráculo com decimais diferentes de 8 — um token de 18 decimais como o tBTC, e um oráculo de 6 decimais, ambos revertem, então um vault nunca é implantado precificando errado por ordens de magnitude — e sacar mais do que o fundo de seguro tem reverte `InsufficientInsuranceBalance`, e sacar o fundo de seguro para o endereço zero reverte `ZeroAddress` (a única transferência do vault para um endereço informado por quem chama — a checagem não depende do comportamento de endereço zero do próprio token de colateral)), e o controle de acesso do token (mint/burn só pelo vault revertem `OnlyVault`, `setVault` só pelo owner e revertendo `ZeroAddress` com endereço zero, e travado após o primeiro set — um segundo set reverte `VaultAlreadySet`), e as guardas do adapter mock (o construtor reverte `ZeroAddress` com endereço zero, as escritas revertem `OnlyVault` para quem não seja o vault, e uma perda do short maior que o saldo do vault é limitada ao saldo — a 3x o preço de referência a perda de US$ 360.000 vale 1,333... BTC contra 1 BTC de saldo, então o rebalance drena o vault e zera o NAV em vez de reverter), e o comportamento fail-closed do stub GMXAdapter (o construtor reverte `ZeroAddress` com endereço zero e as 8 funções revertem `NotImplemented`, então um vault ligado ao stub por engano falha ruidosamente em vez de se comportar mal em silêncio), e o script de deploy (a previsão do endereço do vault — a partir de `tx.origin`, a conta que de fato transmite os deploys, não `msg.sender` — o deploy padrão, o deploy com keeper/limites e o deploy com adapter externo, com um primeiro depósito pelo vault implantado: 1 BTC cunha 899,1 DOWN após a taxa padrão de 0,10%, e o preço do DOWN é US$ 100,1001... porque a taxa fica no vault).
Executados pela primeira vez em 2026-12-07 com Foundry 1.10.1,
OpenZeppelin 5.0.2 e forge-std 1.9.4: 28 testes, 0 falhas. Suíte atual
(última verificação em 2026-12-18): **276 testes passando offline, 0 falhas,
1 pulado** (o pulado é o contrato de fork na Arbitrum — 2 testes com wBTC
real + preço real do Chainlink; o segundo cobre o resgate após queda de 50%
com wBTC real — deposita 1 wBTC, o preço cai pela metade, resgata 3 BTC;
pulados sem `ARBITRUM_RPC_URL` — com ele, 278 passam).
Dependências em `lib/` (via `forge install`, ignoradas pelo git).

## Deploy (testnet/local, nunca mainnet)

```bash
export WBTC=<endereco> ORACLE=<endereco> ORACLE_SECONDARY=<endereco>
# Opcional: KEEPER=<endereco> MAX_DEPOSIT_USD=<US$ inteiros> NAV_CAP_USD=<US$ inteiros>
forge script script/Deploy.s.sol --rpc-url <url> --broadcast
```

O vault do desenho adotado (`BTCDownVaultV2`, script `script/DeployV2.s.sol`, ver `docs/RUNBOOK_V2.md`) tem bytecode de runtime de 10.176 bytes — abaixo do limite EIP-170 de 24.576 após a divisão em bibliotecas externas em `contracts/libraries/` (a maior tem 16.763 bytes) — então o deploy local em anvil não precisa de nenhuma flag de limite de tamanho. Isso é só tamanho: continua sem mainnet, sem dinheiro real e sem auditoria.

Sem `PERP_ADAPTER`, o deploy usa o MockPerpAdapter. Sem `KEEPER` / os limites, o deploy deixa o keeper sem definir (só o owner rebalanceia) e o vault sem teto — os valores de lançamento são decisão de governança, não default do script.

## Avisos de risco

- O DOWN pode ir a zero se o BTC subir muito: no desenho adotado de 1x, o zero do NAV no modelo é uma alta de +100% numa época semanal, e um perp real liquidaria antes (cerca de +81% emulado com o buffer de 10% e sem top-up, docs/CALIBRATION.md); o lote semanal e o crank de desvio de 10% não pago — se alguém crankar — só reiniciam essa janela, não a eliminam. (O limite de ~50% era do desenho legado 2x.)
- Decay de volatilidade em mercado lateral: -8,77% em 10 dias no cenário
  simulado.
- Funding negativo do perp corrói o NAV.
- Contratos não auditados, owner centralizado no MVP, adapter real (GMX /
  Hyperliquid) ainda é stub.
- Leia `docs/RISKS.md` antes de qualquer uso.
- Incentivos aos cranks: [`docs/CRANK_INCENTIVES.md`](docs/CRANK_INCENTIVES.md)
  (em inglês) — opções medidas para pagar os cranks permissionless, nenhuma
  adotada; decisão do autor.
- Rapidez e gás medidos: [`docs/PERFORMANCE.md`](docs/PERFORMANCE.md) e
  [`docs/GAS_AND_LIMITS.md`](docs/GAS_AND_LIMITS.md) (em inglês) — tempos dos
  caminhos principais, custos patológicos achados e corrigidos, limites honestos.
