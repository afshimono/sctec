# Machine Learning e Visão Computacional [T4] — Projeto Avaliativo

## Situação de Aprendizagem — Módulo 1 — Semana 14: Produção e Performance de uma Usina Solar Fotovoltaica

*26 de nov. de 2026 · @André Dienes Friedrich*

---

## Sumário

1. [Contextualização](#1-contextualização)
2. [Desafio](#2-desafio)
3. [Bases de Dados](#3-bases-de-dados)
4. [Dicionário de Dados](#4-dicionário-de-dados)
5. [Resultados Esperados (Entrega)](#5-resultados-esperados-entrega)
6. [Requisitos da Aplicação](#6-requisitos-da-aplicação)
7. [Roteiro da Aplicação](#7-roteiro-da-aplicação)
8. [Critérios de Avaliação](#8-critérios-de-avaliação)
9. [Plano de Projeto](#9-plano-de-projeto)

---

## 1 Contextualização

Uma usina solar perde dinheiro em silêncio. Um fusível queimado, uma camada de poeira ou um inversor que desarma no calor raramente disparam alarme. Os módulos continuam gerando, só que menos, e a perda se acumula todos os dias até alguém olhar os dados com atenção.

O SCADA de uma usina grava milhares de leituras por dia: potência, tensões, correntes, temperaturas e irradiância, a cada 5 minutos. Esses dados chegam crus, com códigos de erro, sensores travados, lacunas de comunicação e unidades misturadas (W, Wh, Wh/m²). Se forem usados sem tratamento, valem o clássico *Garbage In, Garbage Out*: o modelo aprende o defeito do sensor em vez do defeito da usina.

O indicador central do setor é o **Performance Ratio (PR)**: a razão entre a energia gerada e a energia que a usina geraria se convertesse toda a irradiância recebida sem perdas. Ele permite comparar inversores de tamanhos diferentes, em dias de sol e de chuva, na mesma régua.

Neste projeto você vai aplicar o rigor de um Cientista de Dados a dados de operação no mesmo formato exportado pelo SCADA de uma usina real. O caminho passa por limpeza, integração de três tabelas, criação de indicadores (*Feature Engineering*), análise de correlação entre clima e produção, dois modelos de Machine Learning (regressão e classificação com KNN e Árvore de Decisão), controle de overfitting e um veredito de negócio em reais.

## 2 Desafio

Você é o Cientista de Dados do centro de monitoramento de uma empresa que opera usinas solares. A diretoria quer saber quanto a usina perdeu em outubro, por quê, e se dá para detectar esses problemas automaticamente. Você recebeu um mês de dados de uma usina de 20 inversores e deve entregar um pipeline completo com três produtos:

1. **Diagnóstico de performance:** correlação entre clima e produção, PR por inversor e por dia, e identificação dos inversores com problema (e de que tipo de problema se trata).
2. **Modelo de geração esperada (Regressão):** dado o clima, quanto um inversor saudável deveria gerar? A diferença entre o esperado e o real é a energia perdida, que vira R$.
3. **Detector de baixa performance (Classificação):** um modelo que indica se um intervalo de 5 minutos de um inversor está com baixa performance (alvo: `baixa_performance = 1`).

> **Desafio de negócio:** o que custa mais caro para a empresa? Um **Falso Positivo** (o detector alerta, o analista verifica e não havia nada) ou um **Falso Negativo** (o inversor está perdendo energia e ninguém fica sabendo)?

Use estas premissas nas contas:

| Premissa | Valor |
|---|---|
| Valor da energia (crédito de energia) | R$ 0,50 por kWh |
| Custo de um Falso Positivo (triagem do alerta pelo analista) | R$ 0,60 por intervalo alertado à toa |
| Custo de um Falso Negativo | energia perdida média de um intervalo de baixa performance (estimada pelo seu modelo de regressão) × R$ 0,50 |

## 3 Bases de Dados

São três arquivos exportados do banco do SCADA da usina (PSID 2093517), cobrindo **01 a 31 de outubro de 2026**. A usina tem 20 inversores string de 125 kW (1500 V, 1 MPPT cada) e cerca de 3 MWp de módulos. A quantidade de módulos ligada a cada inversor não é igual e não está informada diretamente: descobri-la faz parte do trabalho (veja a Fase 3).

| Arquivo | Conteúdo | Frequência | Tamanho aproximado |
|---|---|---|---|
| `inversores_5min_out2026.csv` | Telemetria dos 20 inversores: potências, tensões, correntes, temperatura interna, contadores de energia | 5 min (só enquanto há sol; à noite o inversor dorme e não envia leitura) | ~92 mil linhas × 31 colunas |
| `estacao_meteorologica_5min_out2026.csv` | Estação meteorológica da usina: irradiância horizontal e no plano dos módulos, temperaturas, vento | 5 min (24 h) | ~9 mil linhas × 17 colunas |
| `usina_diario_out2026.csv` | Resumo diário calculado pelo próprio SCADA: energia, irradiação, PR da usina | 1 linha por dia | 31 linhas × 25 colunas |

**Download:** pasta do projeto no Google Drive (link a ser publicado pelo professor)

Antes de carregar, saiba que:

- Os arquivos são CSV separados por vírgula, com ponto como separador decimal. Campos sem valor foram gravados como um espaço em branco.
- As linhas saem do banco em ordem decrescente de data.
- As unidades são as do SCADA: potência em W, energia em Wh, irradiância instantânea em W/m² e irradiação acumulada em Wh/m².
- Confira o início e o final de cada arquivo antes de confiar no `read_csv`.
- Os dados têm os defeitos típicos de um SCADA real. Encontrá-los e tratá-los com justificativa é parte da nota.

## 4 Dicionário de Dados

Os nomes das colunas são os do SCADA, em inglês e com as grafias originais (inclusive `VIELD` e `REACTVE`). Não renomeie antes de entender cada uma.

### 4.1 `inversores_5min_out2026.csv`

| Coluna | Descrição | Unidade |
|---|---|---|
| `PSKEY` | Identificador do inversor (`PSID_tipo_caixa_endereço`, ex.: `2093517_1_4_2`) | — |
| `PSID` | Identificador da usina | — |
| `TODAYYIELD` | Energia gerada no dia até o instante (contador acumulado, zera à meia-noite) | Wh |
| `TOTALYIELD` | Energia gerada desde a instalação do inversor | Wh |
| `TOTALONGRIDRUNNINGTIME` | Horas conectado à rede desde a instalação | h |
| `INTERNALAIRTEMPERATURE` | Temperatura do ar dentro do inversor | °C |
| `MPPT1VOLTAGE` | Tensão DC do arranjo de módulos na entrada do MPPT | V |
| `MPPT1CURRENT` | Corrente DC na entrada do MPPT | A |
| `TOTALDCPOWER` | Potência DC recebida dos módulos | W |
| `ABLINEVOLTAGE`, `BCLINEVOLTAGE`, `CALINEVOLTAGE` | Tensões de linha da saída AC | V |
| `PHASEACURRENT`, `PHASEBCURRENT`, `PHASECCURRENT` | Correntes de fase da saída AC | A |
| `TOTALACTIVEPOWER` | Potência ativa entregue à rede (a "geração") | W |
| `TOTALREACTVEPOWER` | Potência reativa | var |
| `TOTALPOWERFACTOR` | Fator de potência | — |
| `GRIDFREQUENCY` | Frequência da rede | Hz |
| `TOTALAPPARENTPOWER` | Potência aparente | VA |
| `DAILYYIELDTHEORETICAL` | Energia teórica do dia até o instante = potência instalada do inversor (kWp) × irradiação acumulada no plano dos módulos (Wh/m²) | Wh |
| `CURRENTMONTHSYIELD` | Energia gerada no mês até o instante | Wh |
| `NEGATIVEVOLTAGETOGROUND` | Tensão do polo negativo em relação à terra | V |
| `ARRAYINSULATIONRESISTANCE` | Resistência de isolamento do arranjo (abaixo de ~20 o inversor não conecta, por segurança) | kΩ |
| `BUSVOLTAGE` | Tensão do barramento DC interno | V |
| `UUID`, `DEVICENAME`, `DEVFAULTSTATUS`, `DEVSTATUS`, `COMMUNICATIONDEVSN` | Campos de cadastro e status, não preenchidos nesta exportação | — |
| `DEVICETIME` | Data e hora da leitura (horário local, `AAAA-MM-DD HH:MM:SS`) | — |

### 4.2 `estacao_meteorologica_5min_out2026.csv`

| Coluna | Descrição | Unidade |
|---|---|---|
| `PSKEY`, `PSID` | Identificadores da estação e da usina | — |
| `TRANSIENTHORIZONTALIRRADIATION` | Irradiância instantânea no plano horizontal (GHI) | W/m² |
| `DAILYHORIZONTALIRRADIATION` | Irradiação horizontal acumulada no dia | Wh/m² |
| `SLOPETRANSIENTIRRADIATION` | Irradiância instantânea no plano inclinado dos módulos (POA). É a que entra no PR | W/m² |
| `SLOPEDAILYIRRADIATION` | Irradiação acumulada no dia no plano dos módulos | Wh/m² |
| `TOTALHORIZONTALIRRADIATION`, `TOTALSLOPEIRRADIATION` | Acumulados desde a instalação, não preenchidos | — |
| `AMBIENTTEMPERATURE` | Temperatura do ar | °C |
| `TEMPPVMODULE` | Temperatura na traseira de um módulo de referência | °C |
| `WINDSPEED` | Velocidade do vento | m/s |
| `WINDSPEEDSCALE` | Velocidade do vento na escala Beaufort | 0 a 12 |
| `UUID`, `DEVICENAME`, `DEVFAULTSTATUS`, `COMMUNICATIONDEVSN` | Não preenchidos nesta exportação | — |
| `DEVICETIME` | Data e hora da leitura | — |

### 4.3 `usina_diario_out2026.csv`

| Coluna(s) | Descrição | Unidade |
|---|---|---|
| `DAILYYIELDOFPLANT`, `DAILYVIELDBYINVERTER`, `DAILYLOADCONSUMPTION` | Energia gerada pela usina no dia (o SCADA repete o mesmo valor em três campos) | Wh |
| `PLANTTOTALVIELD`, `INVERTERTOTALVIELD`, `TOTALLOADCONSUMPTION` | Energia acumulada desde a instalação, no fim do dia | Wh |
| `DAILYIRRADIATION` | Irradiação do dia no plano dos módulos | Wh/m² |
| `DAILYVIELDTH` | Energia teórica do dia (potência instalada × irradiação) | Wh |
| `PLANTPR`, `INVERTERPR` | Performance Ratio do dia calculado pelo SCADA | 0 a 1 |
| `PLANTEQUIVALENTHOURS`, `DAILYEQUIVALENTHOURSOFINVERTER` | Horas equivalentes (energia ÷ potência instalada) | kWh/kWp |
| `PLANTAMBIENTTEMPERATURE` | Temperatura ambiente média no período diurno | °C |
| `PRADIATIONH` | Campo sem descrição na documentação do fabricante | ? |
| `INVERTERACPOWER`, `INVERTERACPOWERNORMALIZATION`, `PLANTPOWER`, `LOADPOWER`, `INSTALLEDPOWEROFPLANT` | Valores instantâneos e de cadastro, zerados no resumo diário | — |
| `DAILYFEEDINENERGY`, `DAILYFEEDINENERGYPV`, `DAILYLOADENERGYCONSUMPPV`, `DAILYPURCHASEDENERGY` | Campos do medidor de fronteira, não instalado nesta usina | — |
| `PSKEY` | Identificador do registro da usina | — |
| `DATA` | Dia (`DD/MM/AAAA`) | — |

### 4.4 Colunas calculadas obrigatórias (criadas por você na Fase 3)

| Coluna nova | Como calcular | Unidade |
|---|---|---|
| `potencia_instalada_kwp` | `DAILYYIELDTHEORETICAL` ÷ `SLOPEDAILYIRRADIATION`, por inversor (use a mediana das leituras com `SLOPEDAILYIRRADIATION` > 500) | kWp |
| `potencia_ativa_kw` | `TOTALACTIVEPOWER` ÷ 1000 | kW |
| `pr_intervalo` | `potencia_ativa_kw` ÷ (`potencia_instalada_kwp` × `SLOPETRANSIENTIRRADIATION` ÷ 1000), somente quando `SLOPETRANSIENTIRRADIATION` ≥ 200 W/m² | 0 a 1 |
| `baixa_performance` | 1 se `pr_intervalo` < 0,70; 0 caso contrário (alvo do classificador) | 0 ou 1 |
| `hora_decimal` | hora + minuto ÷ 60, a partir de `DEVICETIME` | h |

Com 20 inversores de tamanhos diferentes, comparar energia absoluta engana. O PR normaliza pela potência instalada e pela irradiância e coloca todos na mesma régua.

## 5 Resultados Esperados (Entrega)

A entrega são dois links postados na tarefa **Módulo 1 — Projeto Avaliativo** do AVA até **25/01/2027, segunda, até às 22h**:

| Plataforma | O que deve conter |
|---|---|
| **GitHub** | Repositório público com o código-fonte (notebook `.ipynb` ou arquivo `.py`) e o `README.md`. Não suba os arquivos de dados para o repositório (eles ultrapassam 18 MB): coloque no README o link de onde baixá-los e use um `.gitignore`. |
| **Vídeo** (Google Drive ou YouTube) | Apresentação de até 7 minutos, configurada como pública (modo leitor). |

> **Atenção:** não serão aceitos projetos enviados após a data limite ou alterados depois da entrega. A data de entrega considerada é o timestamp do último commit no repositório. Links não enviados no AVA recebem nota zero.

## 6 Requisitos da Aplicação

O código deve ser dividido explicitamente nas **7 fases** abaixo, cada uma com um título em Markdown. Decisões tomadas no código sem justificativa textual (em células Markdown ou comentários) sofrerão severa penalização na nota. Use `random_state=42` em toda operação aleatória (split, SMOTE, árvore), para que os resultados possam ser reproduzidos.

### Fase 1: Carga e Análise Exploratória (EDA)

- **Carga correta:** leia os três arquivos tratando o separador, os campos vazios e o que houver no fim dos arquivos. Explique o que precisou ajustar.
- **Descritiva:** para cada tabela, exiba o tamanho (linhas e colunas), os tipos de dados, a quantidade e o percentual de nulos por coluna e o sumário estatístico (`.describe()`).
- **Visual:** no mínimo 4 gráficos explicativos. Exemplos: histograma da irradiância no plano, curva de irradiância e potência ao longo de um dia de sol e de um dia de chuva, boxplot da potência por inversor, série de energia diária da usina.
- **Tomada de decisão:** um parágrafo analítico sobre o que a estatística e os gráficos revelaram (valores impossíveis, colunas vazias, unidades, assimetrias) e como isso guiará a preparação.

### Fase 2: Tratamento e Limpeza (Data Prep)

- **Colunas sem informação:** identifique e remova colunas vazias ou constantes. Decida, com justificativa, o que fazer com `PRADIATIONH`.
- **Datas e ordenação:** converta `DEVICETIME` e `DATA` para data/hora e ordene as tabelas cronologicamente.
- **Duplicadas:** identifique e remova linhas duplicadas. Confirme que não sobrou mais de uma leitura por inversor e horário.
- **Leituras inválidas:** procure códigos de erro de comunicação, valores fisicamente impossíveis, o comportamento do piranômetro à noite e sensores que "travam" repetindo o mesmo valor. Explique por que cada caso é erro de leitura, e não um evento real, e como o tratou.
- **Valores nulos:** justifique a técnica de imputação de cada coluna. Média (distribuições simétricas)? Mediana (assimetria e outliers)? Interpolação temporal (grandezas que variam suavemente)? Reconstrução a partir de outra coluna (por exemplo, a potência a partir da variação do contador `TODAYYIELD`)? Ou remoção? **Atenção:** nem toda coluna pode receber mediana, e a irradiância é o exemplo mais perigoso. Explique o porquê.
- **Outliers:** identifique com boxplots e decida (remoção, clipping ou manutenção). Diferencie erro de sensor de evento físico real (pico de irradiância por borda de nuvem, potência travada no limite do inversor, inversor parado em pleno sol). Lembre que o KNN é sensível a outliers (eles alteram as distâncias euclidianas) e a Árvore de Decisão é robusta a eles.

### Fase 3: Integração e Feature Engineering

- **Junção:** combine inversores e estação pelo horário da leitura. Justifique o tipo de join e informe quantas leituras ficaram sem correspondência e por quê.
- **Colunas calculadas:** crie obrigatoriamente as colunas da [seção 4.4](#44-colunas-calculadas-obrigatórias-criadas-por-você-na-fase-3). Trate nulos e divisões por zero antes do cálculo do PR, para evitar `NaN` e valores infinitos.
- **Alvo:** plote um gráfico de barras com a distribuição de `baixa_performance`, mostrando o desbalanceamento.
- **Validação contra o SCADA:** calcule a energia diária da usina de duas formas, (a) pelo contador `TODAYYIELD` e (b) somando a potência × 5 minutos, e compare com `DAILYYIELDOFPLANT`. Compare também o seu PR diário com o `PLANTPR`. Explique as diferenças que aparecerem.

### Fase 4: Correlação Clima × Geração e Análise de Performance

- **Mapa de calor de correlação de Pearson** com pelo menos 10 variáveis da tabela integrada. Interprete as correlações principais e aponte pelo menos um caso em que correlação não é causalidade.
- **Dispersão irradiância no plano × potência ativa:** identifique e explique os diferentes "regimes" que aparecem no gráfico.
- **Energia diária × irradiação diária**, a partir do resumo diário: calcule a correlação e comente os dias que fogem do padrão.
- **PR diário por inversor:** um mapa de calor (inversores × dias). **Este é o gráfico mais importante do projeto.**
- **Ranking dos inversores:** uma tabela com energia do mês, potência instalada, produtividade (kWh/kWp), PR mensal e disponibilidade (% dos intervalos com sol em que o inversor gerou).
- **Diagnóstico:** aponte pelo menos 3 inversores com problema, quando cada problema começou e qual a causa provável, com evidência de outras colunas (temperatura interna, tensão DC, corrente DC, resistência de isolamento). Aponte também pelo menos um evento que afetou a usina inteira.

### Fase 5: Regressão — Modelo de Geração Esperada

- **Objetivo:** prever `potencia_ativa_kw` de um inversor saudável. Treine somente com os intervalos da janela diurna (irradiância ≥ 200 W/m²) em que `baixa_performance == 0`, e explique por que esse filtro é necessário.
- **Preditoras:** variáveis meteorológicas, `hora_decimal` e `potencia_instalada_kwp`. Justifique por que as saídas elétricas do inversor (correntes, potência DC, contadores) não podem ser preditoras.
- **Split e escalonamento:** treino e teste com `test_size=0.20`. `StandardScaler` apenas para o KNN (`fit_transform` no treino, `transform` no teste).
- **Otimização:** varie `n_neighbors` do `KNeighborsRegressor` (mínimo 4 valores, ex.: 1, 3, 9, 15) e `max_depth` do `DecisionTreeRegressor` (mínimo 4 cenários, incluindo `None`). Mostre MAE, RMSE e R² em treino e em teste para cada configuração.
- **Energia perdida:** com o melhor modelo, estime a potência esperada nos intervalos com `baixa_performance == 1`. Calcule a energia perdida (cada intervalo dura 5 min = 1/12 h) por inversor e o total do mês em kWh e em R$.

### Fase 6: Classificação — Detector de Baixa Performance

- **Vazamento de dados:** o alvo é calculado a partir da potência ativa. Liste as colunas que não podem entrar como preditoras por carregarem a própria geração e explique o porquê. Use clima, hora e a telemetria do inversor que não é geração (por exemplo, tensão DC, temperatura interna, isolamento, frequência da rede).
- **Encoding:** converta o identificador do inversor em formato numérico (One-Hot Encoding) e justifique a escolha.
- **Split de dados:** separe as preditoras do alvo e divida em treino e teste com `test_size=0.20` e `stratify` no alvo.
- **Balanceamento:** aplique SMOTE ou Random Under Sampling estritamente no treino. O teste continua com a proporção real.
- **Escalonamento seguro:** `StandardScaler` apenas nas variáveis contínuas do KNN (`fit` no treino balanceado, `transform` no teste). Demonstre que a Árvore foi treinada sem escalonamento e explique por que ela dispensa essa etapa (cortes por limiar, independentes de escala).
- **Otimização:** varie `n_neighbors` (mínimo 4 valores) e `max_depth` (mínimo 4 cenários, incluindo `None`). Monitore F1, recall e precisão da classe 1 em treino e teste. *Recomendação:* meça as métricas de treino nos dados de treino originais (antes do balanceamento), porque as linhas sintéticas inflam o resultado.
- **Diagnóstico de overfitting (regressão e classificação):** em tabelas ou gráficos, mostre onde cada modelo começa a "decorar" o treino. Escolha a configuração de melhor equilíbrio entre desempenho no teste e diferença entre treino e teste.

### Fase 7: Avaliação e Veredito de Negócio

Para as duas melhores configurações do classificador (o melhor KNN e a melhor Árvore):

- Imprima o **Classification Report** completo e plote as **Matrizes de Confusão**.
- **Custo dos erros:** usando as premissas da [seção 2](#2-desafio) e a energia perdida estimada na Fase 5, calcule em R$ o custo dos Falsos Positivos, dos Falsos Negativos e o custo total de cada modelo.
- **Veredito:** explique qual erro tem o pior impacto financeiro e operacional para a usina e qual modelo você colocaria em produção. Considere também o que o seu custo por intervalo não captura (uma falha silenciosa não detectada se repete todos os dias) e cite pelo menos uma limitação do detector.

## 7 Roteiro da Aplicação

### 7.1 Documentação no README.md

O repositório deve ter um `README.md` bem estruturado com:

- Descrição do problema de negócio e da usina.
- Link para download dos dados e instruções para executar o notebook.
- Dicionário de dados das colunas usadas, atualizado com as colunas calculadas da seção 4.4.
- Resumo executivo para a diretoria: principais achados da EDA, inversores com problema e causa provável, energia e receita perdidas no mês e o veredito do modelo para produção.

### 7.2 Uso do GitHub

- O desenvolvimento não deve acontecer em um único commit. Crie ramificações (branches) para as etapas, por exemplo `fase/eda`, `fase/data-prep`, `fase/integracao`, `fase/performance` e `fase/modelagem`, e integre na `main` por merge. Não trabalhe direto na `main`.
- Use Commits Semânticos, por exemplo:
  - `feat: calcula pr por intervalo`
  - `fix: remove codigo de erro 2147483647 da potencia`
  - `docs: adiciona resumo executivo`

### 7.3 Gravação de Vídeo

Grave uma apresentação técnica de até 7 minutos, compartilhando a tela do código, respondendo objetivamente:

1. Qual é o objetivo de negócio do projeto e como as três tabelas se relacionam?
2. Quais achados da EDA e da análise de correlação mudaram sua visão sobre a usina? Mostre o mapa de PR diário por inversor.
3. Como você tratou leituras inválidas, nulos e outliers, considerando os impactos no KNN e na Árvore?
4. Como você identificou e evitou o overfitting ao variar K e `max_depth`, na regressão e na classificação?
5. Quanto a usina perdeu em outubro e, olhando a Matriz de Confusão, qual modelo você recomenda à diretoria e por quê?

## 8 Critérios de Avaliação

O projeto vale de 0 a 10 e tem peso de 60% na avaliação do módulo. Cada um dos 10 critérios vale 0 (não realizado), 0,5 (realizado parcialmente) ou 1,0 (realizado totalmente).

> Projetos com plágio de soluções da internet ou de colegas recebem nota zero. Você pode usar outras soluções como referência, mas não copiá-las.

### Apresentação do Projeto

| Nº | Critério de Avaliação | 0 | 1,00 |
|---|---|---|---|
| 1 | **Gravação de vídeo** | Não foi realizada a gravação do vídeo. | Gravou o vídeo e abordou todos os tópicos listados no item 4.5. |

### Uso do GitHub e Readme.md

| Nº | Critério de Avaliação | 0 | 0,25 | 1,00 |
|---|---|---|---|---|
| 2 | **Versionamento com branches e commits** | O repositório do projeto não apresenta branches e commits. | O repositório do projeto apresenta parte das branches e commits distintos e nomeadas padronizadamente para cada funcionalidade desenvolvida. | O repositório do projeto apresenta branches e commits distintos e nomeadas padronizadamente para cada funcionalidade desenvolvida. |
| 3 | **Organização dos arquivos no repositório** | O repositório do projeto não apresenta os arquivos (.sql, .ts e README.md) estruturados conforme as instruções. | O repositório do projeto apresenta parte dos arquivos (.sql, .ts e README.md) estruturados conforme as instruções. | O repositório do projeto apresenta os arquivos (.sql, .csv, .ts e README.md) estruturados conforme as instruções. |

### Desenvolvimento da Aplicação

| Nº | Critério de Avaliação | 0 | 0,50 | 0,75 |
|---|---|---|---|---|
| 4 | **EDA e Tratamento de Dados** | Não carrega corretamente os três arquivos de origem ou omite o tratamento de nulos, duplicidades e leituras inválidas. | Carrega os três arquivos e executa parte da limpeza, porém não apresenta justificativas técnicas para o tratamento de nulos/leituras inválidas ou não fundamenta a decisão sobre outliers. | Executa a leitura íntegra dos três arquivos e a análise exploratória (descritiva e visual), tratando colunas vazias, duplicidades, leituras inválidas, valores nulos e outliers mediante regras técnicas explicitamente justificadas no código. |
| 5 | **Integração e Feature Engineering** | Não realiza a junção das tabelas, gera colunas calculadas com erros lógicos (NaN ou valores infinitos) ou deixa de validar os resultados. | Realiza a junção e cria as colunas calculadas sem erros de execução, porém não justifica o tipo de join adotado ou omite a validação cruzada com o resumo diário do SCADA. | Integra as tabelas por meio de join tecnicamente justificado, implementa as colunas calculadas sem inconsistências e valida os valores de energia e Performance Ratio (PR) contra o resumo diário do SCADA. |
| 6 | **Correlação e Performance da Usina** | Não constrói o mapa de PR diário nem o ranking de inversores, ou aponta problemas sem evidências extraídas dos dados. | Interpreta a correlação clima × geração e constrói as visualizações, mas diagnostica menos de 3 inversores com problema ou não identifica/evidencia o evento global da usina. | Analisa a correlação entre variáveis climáticas e geração, constrói o mapa de PR diário e o ranking de inversores, diagnosticando com evidências quantitativas e visuais no mínimo 3 inversores anômalos e 1 evento sistêmico da usina. |
| 7 | **Regressão e Energia Perdida** | Não treina os modelos de regressão, avalia menos de 4 hiperparâmetros ou não calcula as perdas energéticas e financeiras. | Avalia os hiperparâmetros solicitados em treino e teste, mas omite alguma métrica (MAE, RMSE ou R²) ou apresenta falha no cálculo de perda em kWh e R$ por inversor. | Treina e avalia modelos de regressão testando ao menos 4 valores de K e 4 de max_depth, comparando MAE, RMSE e R² em treino e teste, e quantificar a energia perdida em kWh e o impacto financeiro em R$ por inversor. |
| 8 | **Classificação sem Vazamento** | Mantém colunas que vazam a variável-alvo ou aplica balanceamento e escalonamento antes da divisão entre treino e teste. | Remove colunas com vazamento, mas aplica balanceamento no conjunto de teste, aplica escalonamento na árvore de decisão ou avalia menos de 4 valores de K e max_depth. | Constrói pipeline de classificação isento de data leakage, removendo justificadamente variáveis que vazam o alvo, aplicando encoding, split estratificado, balanceamento exclusivo no treino, escalonamento restrito ao KNN e avaliação de ao menos 4 valores de K e 4 de max_depth. |
| 9 | **Combate ao Overfitting** | Não compara o desempenho entre treino e teste ou escolhe hiperparâmetros arbitrariamente sem análise de generalização. | Identifica o comportamento de overfitting em apenas um dos problemas (regressão ou classificação) ou aponta o parâmetro escolhido sem demonstrar o ponto de degradação no teste. | Diagnostica analiticamente o limiar de overfitting nos problemas de regressão e classificação, comparando curvas/métricas de treino e teste para selecionar e justificar os hiperparâmetros de melhor equilíbrio viés-variância. |
| 10 | **Análise de Erros e Veredito de Negócios** | Não gera matrizes de confusão e relatórios de classificação ou não calcula o custo financeiro dos erros de predição. | Gera os relatórios e matrizes de confusão, mas calcula incorretamente o custo em R$ de Falsos Positivos/Negativos ou apresenta justificativa genérica para o modelo final. | Gera relatórios de classificação e matrizes de confusão, calcula o impacto financeiro em R$ dos Falsos Positivos e Falsos Negativos e fundamenta a escolha do modelo para produção com base no menor custo operacional. |

## 9 Plano de Projeto

Ao construir esta aplicação, você consolida habilidades que o mercado exige de um profissional de dados:

- Gerenciar projetos de código com Git e GitHub de forma profissional, entendendo o papel das ramificações e do histórico de modificações.
- Trabalhar com telemetria industrial no formato real de um SCADA: várias fontes, unidades misturadas, códigos de erro e lacunas de comunicação.
- Executar pipelines de engenharia de dados em Python, evitando armadilhas clássicas como vazamento de dados, imputação que inventa informação e assimetria estatística.
- Construir indicadores de domínio (como o Performance Ratio) que tornam comparável o que parece diferente.
- Desenvolver raciocínio crítico em IA: a escolha de um modelo não se baseia apenas em acurácia, mas no alinhamento entre as falhas do modelo (matriz de confusão) e a saúde financeira e operacional do negócio.
