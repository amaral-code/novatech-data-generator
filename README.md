[English](README.en.md)

[![CI](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/novatech-data-generator)](https://github.com/amaral-code/novatech-data-generator/releases)

# NovaTech Data Generator

**A fonte de dados de um portfólio inteiro.** Gera a NovaTech, uma SaaS B2B fictícia, do lead ao cancelamento: 13 tabelas com chaves entre si, uma cópia suja com gabarito dos erros e um relatório. 18 outros projetos instalam este pacote por versão e constroem em cima dele: Salesforce, SQL, dbt, Airflow, AWS, Power BI, estatística e machine learning.

![Indicadores e MRR do relatório gerado com seed 42](docs/relatorio-topo.png)

<sub>Topo do relatório HTML. [Ver o relatório inteiro](docs/relatorio.png).</sub>

## Como explicar em 1 minuto

1. **Problema:** para mostrar CRM, engenharia de dados e ML de ponta a ponta, eu precisava de uma empresa com dados relacionados, histórico e sujeira, e base real de cliente não se publica.
2. **Decisão:** gerar por regras com variáveis escondidas (interesse do lead, saúde do cliente). Só os sinais delas vão para as tabelas, então os projetos de ML têm uma **verdade conhecida** para conferir.
3. **Engenharia:** é um pacote Python versionado. Os 18 consumidores fixam a versão, e um **contrato de esquema** impede que uma coluna renomeada saia numa versão que não seja MAJOR.
4. **Prova:** mesma seed, mesmos bytes no Windows e no Linux, em Python 3.11 a 3.13. Os 4 sinais de negócio aparecem em **30 de 30 seeds**.
5. **O que deu errado:** 5 de 6 entradas pequenas (1 lead, período de 31 dias) quebravam o gerador; corrigi na causa e travei com teste. E a seed 42, usada em todo o portfólio, fica **abaixo do p5** das outras 30 em clientes e em ganho de novo negócio: os números publicados são verdadeiros, mas de uma seed do lado baixo, e isso agora está escrito.

## Onde ele entra

```mermaid
flowchart LR
    G["novatech-data-generator<br/>pip install @vX.Y.Z"]
    G --> CRM["CRM no Salesforce<br/>03 migração · 04 Service Cloud · 20 assistente IA"]
    G --> SQL["SQL e BI<br/>09 SQL · 07 dbt · 11 Power BI"]
    G --> ENG["Engenharia e nuvem<br/>08 Airflow · 06 data lake AWS · 19 MLOps · 24 qualidade"]
    G --> EST["Análise e estatística<br/>12 coortes e RFM · 13 teste A/B · 30 preço e desconto"]
    G --> ML["Machine learning<br/>14 lead scoring · 15 churn · 16 forecast · 17 NLP · 18 cross-sell"]
    SQL --> T["10 Tableau"]
```

## O que rodou e onde

| Peça | Ferramenta | Onde roda | Por quê |
| --- | --- | --- | --- |
| Geração | Python 3.11+, numpy, pandas, Faker `pt_BR` | local e CI | um gerador aleatório por tabela, datas fixas |
| Formatos | CSV, Parquet (pyarrow), SQLite | local | Parquet com timestamp em ms para Athena e Spark; SQLite com 13 PKs e 16 FKs |
| Distribuição | pacote pip a partir de tag do GitHub | 18 repositórios | cada consumidor escolhe quando atualizar |
| Contrato | `contrato/esquema.json` + teste + checagem na release | CI e release | coluna removida ou renomeada exige versão MAJOR |
| CI | GitHub Actions: ruff, pytest em 3.11/3.12/3.13, instalação limpa, hashes | Linux | prova reprodutibilidade fora da minha máquina |
| CD | release automática na tag `v*`: wheel, sdist e dados em 3 formatos | GitHub Releases | a release só sai se testes, versão e contrato baterem |
| Relatório | HTML com SVG gerado em Python | qualquer navegador, offline | zero dependência nova |

## Resultado (seed 42, 8.000 leads)

A última coluna é a faixa entre o p5 e o p95 de outras 30 seeds ([`resultados/sementes_resumo.csv`](resultados/sementes_resumo.csv)).

| Métrica | Seed 42 | 30 outras seeds (p5 a p95) |
| --- | --- | --- |
| Contas / contatos | 1.653 / 3.114 | |
| Oportunidades (abertas) | 1.894 (94) | |
| Conversão de lead | 20,7% | 19,9% a 20,9% |
| Conversão com demonstração pedida / sem | 46,4% / 16,5% | 43,7% a 47,0% / 15,8% a 16,9% |
| Conversão por indicação / por e-mail | 32,9% / 16,4% | |
| Taxa de ganho: novo negócio / expansão | **35,8%** / 59,8% | **38,1% a 44,0%** / 54,0% a 66,0% |
| Ciclo de venda mediano | 34 dias | |
| Clientes / cancelados | **562** / 172 | **588 a 687** clientes |
| Churn mensal de clientes | 2,1% | 1,7% a 2,2% |
| MRR em novembro de 2026 | R$ 928.579 | R$ 904 mil a R$ 1,11 milhão |
| Tickets por mês: quem cancelou / quem ficou | 0,40 / 0,24 | 0,34 a 0,42 / 0,22 a 0,24 |
| Nota média: quem cancelou / quem ficou | 3,43 / 3,91 | 3,26 a 3,54 / 3,87 a 4,07 |
| Problemas de qualidade no gabarito | 4.444 | 4.393 a 4.482 |

Em negrito, os dois números da seed 42 que ficam fora da faixa.

## Falhas provocadas e robustez

| Pergunta | Como foi medido | Resultado |
| --- | --- | --- |
| Os números dependem da seed? | [`experimentos/sementes.py`](experimentos/sementes.py), 30 seeds com 8.000 leads | os 4 sinais (demo converte mais, expansão ganha mais, quem cancela abre mais tickets e dá nota menor) valem em **30 de 30**; a seed 42 fica abaixo do p5 em clientes e ganho de novo negócio |
| Mesma seed dá os mesmos bytes em outro sistema? | hashes dos 27 CSVs gravados no Windows, conferidos pelo CI no Linux | **idênticos** em Python 3.11, 3.12 e 3.13 |
| Uma coluna renomeada passaria despercebida? | teste que renomeia `leads.company` e troca o tipo de `invoices.amount` | pega as duas; a release recusa publicar sem versão MAJOR |
| Quem quebra se uma coluna mudar? | [`experimentos/uso_das_colunas.py`](experimentos/uso_das_colunas.py) lê o código dos 18 consumidores | `opportunities.closed_date` está em 10 projetos, `leads.lead_id` em 9, `tickets.opened_at` em 8 |
| Quanto ele aguenta? | [`experimentos/limites.py`](experimentos/limites.py), de 2 mil a 64 mil leads | **linear**: 8 mil leads em 16 s e 129 MB; 64 mil em 95 s e 309 MB ([`escala.csv`](resultados/escala.csv)) |
| E com entrada pequena? | 1 lead, 10 leads, 100 leads, períodos de 2 e 31 dias | **5 de 6 quebravam** com `KeyError` ou `TypeError` ([antes](resultados/bordas_antes_da_correcao.csv)). Corrigido: 6 de 6 geram tabelas válidas, vazias quando não há o que gerar, e o relatório diz por que não foi montado ([depois](resultados/bordas.csv)) |

## Problema

Projetos de CRM, análise e ciência de dados precisam de dados relacionados entre si, com histórico no tempo e problemas reais de qualidade. Base de cliente de verdade não pode ser publicada, e datasets prontos costumam ter uma tabela só.

## Solução

Um comando gera as 13 tabelas, a cópia suja, o gabarito dos erros e o relatório. As alternativas descartadas, e o que cada escolha custa, estão em [`docs/decisoes.md`](docs/decisoes.md).

### Instalar como pacote

```bash
pip install "novatech[parquet] @ git+https://github.com/amaral-code/novatech-data-generator@v1.2.0"
novatech --leads 8000 --seed 42 --format csv parquet
```

Sem `[parquet]` a instalação fica menor e grava só CSV.

### Rodar a partir do código

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux e macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m novatech --leads 8000 --seed 42
python -m novatech --format csv parquet   # os dois formatos
```

| Parâmetro | Padrão | O que faz |
| --- | --- | --- |
| `--leads` | 8000 | quantidade de leads, que dimensiona o resto |
| `--seed` | 42 | mesma seed gera arquivos idênticos |
| `--start`, `--end` | 2023-01-01, 2026-11-30 | período simulado |
| `--out` | `data` | pasta de saída |
| `--format` | `csv` | um ou mais de `csv`, `parquet`, `sqlite` |

Saída: `data/clean/` (referência), `data/raw/` (com sujeira em contas, contatos e leads), `data/quality_issues.csv` (gabarito) e `data/relatorio.html`. Cada coluna está descrita no [dicionário de dados](docs/dicionario-de-dados.md).

### Relatório

`data/relatorio.html` é um arquivo só, sem dependência nem internet, com 5 indicadores e 9 gráficos calculados das tabelas geradas: MRR, leads por mês, conversão por canal, funil, quem cancelou x quem ficou e a sujeira injetada. Cada gráfico tem também a versão em tabela.

## Consultar em SQL

```bash
novatech --format sqlite        # grava data/novatech.db
```

O banco tem as 13 tabelas com chaves primárias e estrangeiras (o próprio SQLite recusa linha órfã na carga), mais as cópias sujas e o gabarito. A pasta [`sql/`](sql) traz os KPIs do relatório em SQL, e um teste compara cada um com o número que o Python calcula:

| Consulta | Pergunta | Técnica |
| --- | --- | --- |
| [01](sql/01_conversao_de_leads.sql) | Que fração dos leads virou cliente? | agregação condicional |
| [02](sql/02_mrr_mensal.sql) | Quanto entra por mês e quanto cresce? | CTE, `LAG` |
| [03](sql/03_churn_mensal.sql) | Que fração dos clientes cancela por mês? | CTE |
| [04](sql/04_conversao_por_canal.sql) | Qual canal traz os leads que mais convertem? | `RANK` |
| [05](sql/05_funil_de_oportunidades.sql) | Onde as oportunidades se perdem no funil? | `VALUES`, `FIRST_VALUE`, `LAG` |
| [06](sql/06_sinais_de_churn.sql) | O que diferencia quem cancelou de quem ficou? | várias CTEs, `LEFT JOIN` |

A definição de cada métrica está no [glossário](docs/metricas.md).

## Modelo de dados

```mermaid
erDiagram
    campaigns ||--o{ leads : atrai
    sales_reps ||--o{ leads : atende
    leads ||--o| accounts : converte
    accounts ||--o{ contacts : tem
    accounts ||--o{ opportunities : negocia
    opportunities ||--o{ opportunity_stage_history : percorre
    opportunities ||--o{ opportunity_line_items : contem
    products ||--o{ opportunity_line_items : item
    opportunities ||--o{ subscriptions : origina
    accounts ||--o{ invoices : paga
    accounts ||--o{ tickets : abre
    accounts ||--o{ reviews : avalia
```

## Parquet

| Seed 42, 8.000 leads | CSV | Parquet |
| --- | --- | --- |
| 27 arquivos | 7,51 MB | 2,13 MB (3,5 vezes menor) |
| Ler `leads` inteiro | 25 ms | 28 ms |
| Ler só 2 colunas de `leads` | 25 ms | 7 ms |

O ganho está no tamanho e em ler só as colunas necessárias, que é o que o Athena cobra. Colunas só de data são gravadas como `DATE`, e data com hora como timestamp em milissegundos, porque Athena e Spark não leem bem o nanossegundo padrão do pandas.

## Como o realismo foi construído

- **Sazonalidade:** março, agosto e setembro fortes, janeiro e dezembro fracos, fim de semana com 25% do volume e crescimento de 25% ao ano.
- **Conversão:** depende de setor, porte, cargo, canal e engajamento. O interesse do lead é uma variável escondida: só os sinais dele vão para a tabela.
- **Saúde do cliente:** variável escondida que influencia tickets, satisfação, avaliações, atraso de fatura e cancelamento.
- **Cross-sell:** há afinidades entre produtos, como Analytics com Assistente IA.
- **Reprodutibilidade:** um gerador aleatório por tabela e datas fixas, nunca "hoje".
- **Sujeira:** duplicatas, caixa trocada, espaços sobrando, telefones em vários formatos, campos vazios e e-mails inválidos.

## Limites

- **Os padrões foram programados.** Um modelo treinado aqui os redescobre, o que demonstra método, não um achado sobre o mercado.
- **A seed 42 é do lado baixo** em clientes e em ganho de novo negócio. Comparar dois projetos do portfólio continua valendo, porque todos usam a mesma seed; para "a NovaTech típica", use a faixa das 30 seeds.
- Os textos de tickets e avaliações são frases combinadas ao acaso, mais fáceis que texto real.
- E-mails usam o domínio reservado `.example`. Nomes e telefones são fictícios.
- As taxas de sujeira foram escolhidas, não medidas de um CRM real.
- Três limites apareceram ao analisar os dados em SQL no projeto 09:
  - o motivo de perda é sorteado sem relação com a etapa;
  - a prioridade do ticket não acelera o atendimento, porque o urgente vem de cliente insatisfeito, cujo ticket é mais difícil;
  - o custo das campanhas é baixo perto da receita, e não há custo do time de vendas, então CAC e payback saem otimistas.
- A busca de uso das colunas é por texto: nomes comuns (`status`, `name`) não entram no ranking.
- **Escala medida até 64 mil leads.** Acima disso não há número; tudo é gerado em memória, e o caminho seria gerar em lotes por período.

O que fazer quando algo quebra (contrato, release, reprodutibilidade, consumidor quebrado) está no [runbook](docs/runbook.md).

## Projetos que usam este gerador

| Camada | Projeto | O que faz com os dados |
| --- | --- | --- |
| CRM | [crm-data-migration](https://github.com/amaral-code/crm-data-migration) | limpa a cópia suja e carrega 14.320 registros no Salesforce, medindo precisão e recall contra o gabarito |
| CRM | [crm-service-cloud-security](https://github.com/amaral-code/crm-service-cloud-security) | casos de atendimento com SLA e segurança por papel na org |
| CRM | [ai-sales-assistant](https://github.com/amaral-code/ai-sales-assistant) | assistente de vendas no Salesforce com resposta conferida por código |
| SQL e BI | [sql-revops-analytics](https://github.com/amaral-code/sql-revops-analytics) | 27 perguntas de negócio em PostgreSQL |
| SQL e BI | [dbt-novatech-warehouse](https://github.com/amaral-code/dbt-novatech-warehouse) | esquema estrela com dbt e 93 testes de dados |
| SQL e BI | [powerbi-revops-kpis](https://github.com/amaral-code/powerbi-revops-kpis) | painel de MRR, churn, LTV e forecast no Power BI |
| Engenharia | [airflow-revops-pipeline](https://github.com/amaral-code/airflow-revops-pipeline) | pipeline diário com Airflow e dbt |
| Engenharia | [aws-data-lake-revops](https://github.com/amaral-code/aws-data-lake-revops) | data lake em camadas com PySpark e Athena |
| Engenharia | [mlops-lead-scoring-aws](https://github.com/amaral-code/mlops-lead-scoring-aws) | modelo de leads servido na AWS |
| Engenharia | [data-quality-observability](https://github.com/amaral-code/data-quality-observability) | contratos de dados com Soda e alertas |
| Análise | [customer-cohorts-rfm](https://github.com/amaral-code/customer-cohorts-rfm) | coortes, retenção, LTV e RFM |
| Análise | [ab-testing-campaigns](https://github.com/amaral-code/ab-testing-campaigns) | teste A/B de campanha com decisão em reais |
| Análise | [cpq-pricing-analytics](https://github.com/amaral-code/cpq-pricing-analytics) | desconto contra taxa de ganho e margem |
| ML | [lead-scoring-ml](https://github.com/amaral-code/lead-scoring-ml) | lead scoring com protocolo antes do teste |
| ML | [churn-prediction](https://github.com/amaral-code/churn-prediction) | churn com fotos trimestrais sem vazamento |
| ML | [sales-forecasting](https://github.com/amaral-code/sales-forecasting) | forecast com backtest no tempo |
| ML | [customer-voice-nlp](https://github.com/amaral-code/customer-voice-nlp) | sentimento e temas em textos em português |
| ML | [cross-sell-recommender](https://github.com/amaral-code/cross-sell-recommender) | próximo produto a oferecer |

O [tableau-sales-funnel](https://github.com/amaral-code/tableau-sales-funnel) usa os dados por meio das views do projeto 09.

## Testes

```bash
pytest
```

70 testes cobrem chaves únicas e estrangeiras, ordem das datas, nada acontecendo depois do cancelamento, sinais de negócio, gabarito de qualidade, reprodutibilidade, tipos do Parquet, chaves do SQLite, KPIs em SQL iguais aos do Python, a linha de comando, os números do relatório, o contrato de esquema e as entradas nas bordas.

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI (`ci.yml`) | push e pull request | ruff; matriz Python 3.11 a 3.13 com testes, geração completa e conferência dos hashes gravados no Windows; instalação como usuário |
| Release (`release.yml`) | tag `v*` | testes, tag igual à versão do pacote, versão compatível com o contrato de esquema; publica wheel, sdist e dados em CSV, Parquet e SQLite |
| Dependabot | todo mês | pull request para atualizar actions e dependências; o CI decide se entra |

## Tecnologias

Python 3.11, pandas, numpy, Faker, pyarrow (Parquet), SQLite, SQL, pytest, ruff, GitHub Actions.
