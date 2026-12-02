[English](README.en.md)

[![CI](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/novatech-data-generator)](https://github.com/amaral-code/novatech-data-generator/releases)

# NovaTech Data Generator

Dados sintéticos de uma empresa SaaS B2B fictícia, a NovaTech, do lead ao cancelamento: 13 tabelas relacionadas, uma cópia com erros de propósito e um relatório gerado a cada execução.

![Indicadores e MRR do relatório gerado com seed 42](docs/relatorio-topo.png)

<sub>Topo do relatório HTML. [Ver o relatório inteiro](docs/relatorio.png).</sub>

## Em resumo

- **13 tabelas coerentes:** leads, contas, contatos, oportunidades com histórico de etapas, assinaturas, faturas, tickets e avaliações em português.
- **Sinais de negócio de verdade nos dados:** sazonalidade, conversão por perfil e engajamento, cliente insatisfeito que abre mais tickets e cancela mais.
- **Cópia suja com gabarito:** 4.444 problemas registrados (duplicatas, telefones fora do padrão, e-mails inválidos) para praticar qualidade de dados.
- **Pronto para SQL:** banco SQLite com chaves primárias e estrangeiras e os KPIs escritos em SQL (CTE e window functions), conferidos contra o Python por teste.
- **CSV, Parquet ou SQLite**, instalável por pip, e arquivos idênticos byte a byte com a mesma seed.

## Resultado (seed 42, 8.000 leads)

| Métrica | Valor |
| --- | --- |
| Contas / contatos | 1.653 / 3.114 |
| Oportunidades (abertas) | 1.894 (94) |
| Conversão de lead | 20,7% |
| Conversão com demonstração pedida / sem | 46,4% / 16,5% |
| Conversão por indicação / por e-mail | 32,9% / 16,4% |
| Taxa de ganho: novo negócio / expansão | 35,8% / 59,8% |
| Ciclo de venda mediano | 34 dias |
| Clientes / cancelados | 562 / 172 (30,6% no período) |
| Churn mensal de clientes | 2,1% |
| MRR em novembro de 2026 | R$ 928.579 |
| Tickets por mês: quem cancelou / quem ficou | 0,40 / 0,24 |
| Nota média: quem cancelou / quem ficou | 3,43 / 3,91 |
| Problemas de qualidade no gabarito | 4.444 |

## Problema

Projetos de CRM, análise e ciência de dados precisam de dados relacionados entre si, com histórico no tempo e problemas reais de qualidade. Base de cliente de verdade não pode ser publicada, e datasets prontos costumam ter uma tabela só.

## Solução

Um comando gera as 13 tabelas, a cópia suja, o gabarito dos erros e o relatório.

### Instalar como pacote

```bash
pip install "novatech[parquet] @ git+https://github.com/amaral-code/novatech-data-generator@v1.1.0"
novatech --leads 8000 --seed 42 --format csv parquet
```

Sem `[parquet]` a instalação fica menor e grava só CSV. Os outros projetos do portfólio instalam o gerador assim, fixando a versão.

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

Saída: `data/clean/` (referência), `data/raw/` (com sujeira em contas, contatos e leads), `data/quality_issues.csv` (gabarito) e `data/relatorio.html`. São 27 arquivos CSV, cerca de 7 MB, gerados em menos de 1 minuto. Cada coluna está descrita no [dicionário de dados](docs/dicionario-de-dados.md).

### Relatório

`data/relatorio.html` é um arquivo só, sem dependência nem internet, com 5 indicadores e 9 gráficos calculados das tabelas geradas: MRR, leads por mês, conversão por canal, funil, quem cancelou x quem ficou e a sujeira injetada. Passe o mouse nos gráficos para ver os valores; cada um tem também a versão em tabela.

## Consultar em SQL

```bash
novatech --format sqlite        # grava data/novatech.db
```

O banco tem as 13 tabelas com chaves primárias e estrangeiras (o próprio SQLite recusa linha órfã na carga), mais as cópias sujas `raw_accounts`, `raw_contacts` e `raw_leads` e o gabarito `quality_issues`. Abre no DBeaver, no DB Browser for SQLite ou em qualquer cliente de SQL.

A pasta [`sql/`](sql) traz os KPIs do relatório escritos em SQL, cada um com a pergunta de negócio e a definição no topo:

| Consulta | Pergunta | Técnica |
| --- | --- | --- |
| [01](sql/01_conversao_de_leads.sql) | Que fração dos leads virou cliente? | agregação condicional |
| [02](sql/02_mrr_mensal.sql) | Quanto entra por mês e quanto cresce? | CTE, `LAG` |
| [03](sql/03_churn_mensal.sql) | Que fração dos clientes cancela por mês? | CTE |
| [04](sql/04_conversao_por_canal.sql) | Qual canal traz os leads que mais convertem? | `RANK` |
| [05](sql/05_funil_de_oportunidades.sql) | Onde as oportunidades se perdem no funil? | `VALUES`, `FIRST_VALUE`, `LAG` |
| [06](sql/06_sinais_de_churn.sql) | O que diferencia quem cancelou de quem ficou? | várias CTEs, `LEFT JOIN` |

Um teste roda cada consulta e compara com o número que o Python calcula para o relatório. A definição de cada métrica, e por que ela foi escolhida, está no [glossário de métricas](docs/metricas.md).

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

Com `--format parquet`, cada tabela também sai em Parquet, o formato de data lake que os projetos de AWS (05 e 06) vão usar.

| Seed 42, 8.000 leads | CSV | Parquet |
| --- | --- | --- |
| 27 arquivos | 7,51 MB | 2,13 MB (3,5 vezes menor) |
| Ler `leads` inteiro | 25 ms | 28 ms |
| Ler só 2 colunas de `leads` | 25 ms | 7 ms |

O ganho está no tamanho e em ler só as colunas necessárias, que é o que o Athena cobra. Lendo o arquivo inteiro num computador, o tempo empata. Colunas só de data são gravadas como `DATE`, e data com hora como timestamp em milissegundos, porque Athena e Spark não leem bem o nanossegundo padrão do pandas.

## Como o realismo foi construído

- **Sazonalidade:** março, agosto e setembro fortes, janeiro e dezembro fracos, fim de semana com 25% do volume e crescimento de 25% ao ano.
- **Conversão:** depende de setor, porte, cargo, canal e engajamento. O interesse do lead é uma variável escondida: só os sinais dele vão para a tabela.
- **Saúde do cliente:** variável escondida que influencia tickets, satisfação, avaliações, atraso de fatura e cancelamento.
- **Cross-sell:** há afinidades entre produtos, como Analytics com Assistente IA.
- **Reprodutibilidade:** um gerador aleatório por tabela e datas fixas, nunca "hoje".
- **Sujeira:** duplicatas, caixa trocada, espaços sobrando, telefones em vários formatos, campos vazios e e-mails inválidos.

## Limitações

- Os padrões acima foram **programados**. Um modelo treinado aqui os redescobre, o que demonstra método, não um achado sobre o mercado.
- Os textos de tickets e avaliações são frases combinadas ao acaso, mais fáceis que texto real.
- E-mails usam o domínio reservado `.example`. Nomes e telefones são fictícios.
- Três limites apareceram ao analisar os dados em SQL no projeto 09:
  - o motivo de perda é sorteado sem relação com a etapa, então não há padrão a descobrir ali;
  - a prioridade do ticket não acelera o atendimento: o urgente demora mais, porque vem de cliente insatisfeito, cujo ticket é mais difícil;
  - o custo das campanhas é baixo perto da receita, e não há custo do time de vendas, então CAC e payback saem otimistas demais.

## Projetos que usam este gerador

Todos os projetos do portfólio são da mesma empresa fictícia e instalam este pacote fixando a versão.

| Projeto | O que faz com os dados |
| --- | --- |
| [sql-revops-analytics](https://github.com/amaral-code/sql-revops-analytics) | carrega no PostgreSQL (Supabase), responde 27 perguntas de negócio em SQL e limpa a cópia suja, medindo precisão e recall contra o gabarito |
| [tableau-sales-funnel](https://github.com/amaral-code/tableau-sales-funnel) | exporta as views do projeto 09 para CSV e monta o dashboard do funil no Tableau, com 3 recomendações de negócio calculadas em SQL |

## Testes

```bash
pytest
```

58 testes cobrem chaves únicas e estrangeiras, ordem das datas, nada acontecendo depois do cancelamento, sinais de negócio, gabarito de qualidade, reprodutibilidade nos dois formatos, tipos do Parquet, chaves do banco SQLite, KPIs em SQL iguais aos do Python, a linha de comando e os números do relatório. O GitHub Actions roda os testes e instala o pacote numa máquina limpa a cada push.

## Tecnologias

Python 3.11, SQL (SQLite), pandas, numpy, Faker, pyarrow (Parquet), pytest, GitHub Actions.

## CI/CD

| Workflow | Quando | O que faz |
| --- | --- | --- |
| CI (`ci.yml`) | push e pull request | lint com ruff; matriz Python 3.11 a 3.13, testes, geração completa e instalação como usuário |
| Release (`release.yml`) | tag `v*` | roda os testes de novo, gera o pacote Python (wheel e sdist) e os dados em CSV, Parquet e SQLite e publica a release sozinho |
| Dependabot | todo mês | pull request para atualizar actions e dependências; o CI decide se entra |

Nova versão: `git tag vX.Y.Z && git push origin vX.Y.Z`.

