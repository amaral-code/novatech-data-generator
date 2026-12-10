[Português](README.md)

[![CI](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/novatech-data-generator)](https://github.com/amaral-code/novatech-data-generator/releases)

# NovaTech Data Generator

**The data source for a whole portfolio.** It generates NovaTech, a fictional B2B SaaS company, from lead to churn: 13 tables linked by keys, a dirty copy with an answer key, and a report. 18 other projects install this package by version and build on it: Salesforce, SQL, dbt, Airflow, AWS, Power BI, statistics and machine learning.

![KPIs and MRR from the report generated with seed 42](docs/relatorio-topo.png)

<sub>Top of the HTML report (labels in Portuguese). [See the full report](docs/relatorio.png).</sub>

## The one-minute version

1. **Problem:** to show CRM, data engineering and ML end to end I needed a company with related data, history and dirt, and real customer data cannot be published.
2. **Decision:** generate it from rules with hidden variables (lead interest, customer health). Only their signals reach the tables, so the ML projects have a **known ground truth** to check against.
3. **Engineering:** it is a versioned Python package. The 18 consumers pin a version, and a **schema contract** blocks a renamed column from shipping in anything but a MAJOR release.
4. **Proof:** same seed, same bytes on Windows and Linux, on Python 3.11 to 3.13. The 4 business signals show up in **30 of 30 seeds**.
5. **What went wrong:** 5 of 6 tiny inputs (1 lead, a 31-day period) crashed the generator; I fixed the root cause and locked it with tests. And seed 42, used across the portfolio, sits **below the 5th percentile** of 30 other seeds for customer count and new-business win rate: the published numbers are true, but from a low-side seed, and that is now written down.

## Where it fits

```mermaid
flowchart LR
    G["novatech-data-generator<br/>pip install @vX.Y.Z"]
    G --> CRM["Salesforce CRM<br/>03 migration · 04 Service Cloud · 20 AI assistant"]
    G --> SQL["SQL and BI<br/>09 SQL · 07 dbt · 11 Power BI"]
    G --> ENG["Engineering and cloud<br/>08 Airflow · 06 AWS data lake · 19 MLOps · 24 data quality"]
    G --> EST["Analytics and statistics<br/>12 cohorts and RFM · 13 A/B test · 30 pricing"]
    G --> ML["Machine learning<br/>14 lead scoring · 15 churn · 16 forecast · 17 NLP · 18 cross-sell"]
    SQL --> T["10 Tableau"]
```

## What ran where

| Piece | Tool | Runs on | Why |
| --- | --- | --- | --- |
| Generation | Python 3.11+, numpy, pandas, Faker `pt_BR` | local and CI | one random stream per table, fixed dates |
| Formats | CSV, Parquet (pyarrow), SQLite | local | Parquet with ms timestamps for Athena and Spark; SQLite with 13 PKs and 16 FKs |
| Distribution | pip package from a GitHub tag | 18 repositories | each consumer decides when to upgrade |
| Contract | `contrato/esquema.json` + test + release check | CI and release | a removed or renamed column requires a MAJOR version |
| CI | GitHub Actions: ruff, pytest on 3.11/3.12/3.13, clean install, hashes | Linux | proves reproducibility off my machine |
| CD | automatic release on `v*` tags: wheel, sdist and data in 3 formats | GitHub Releases | ships only if tests, version and contract agree |
| Report | HTML with SVG generated in Python | any browser, offline | no new dependency |

## Results (seed 42, 8,000 leads)

The last column is the 5th to 95th percentile range over 30 other seeds ([`resultados/sementes_resumo.csv`](resultados/sementes_resumo.csv)).

| Metric | Seed 42 | 30 other seeds (p5 to p95) |
| --- | --- | --- |
| Accounts / contacts | 1,653 / 3,114 | |
| Opportunities (open) | 1,894 (94) | |
| Lead conversion | 20.7% | 19.9% to 20.9% |
| Conversion with / without demo request | 46.4% / 16.5% | 43.7% to 47.0% / 15.8% to 16.9% |
| Conversion from referral / email | 32.9% / 16.4% | |
| Win rate: new business / expansion | **35.8%** / 59.8% | **38.1% to 44.0%** / 54.0% to 66.0% |
| Median sales cycle | 34 days | |
| Customers / churned | **562** / 172 | **588 to 687** customers |
| Monthly logo churn | 2.1% | 1.7% to 2.2% |
| MRR in November 2026 | R$ 928,579 | R$ 904k to R$ 1.11M |
| Tickets per month: churned / retained | 0.40 / 0.24 | 0.34 to 0.42 / 0.22 to 0.24 |
| Average rating: churned / retained | 3.43 / 3.91 | 3.26 to 3.54 / 3.87 to 4.07 |
| Quality issues in the answer key | 4,444 | 4,393 to 4,482 |

In bold, the two seed-42 numbers outside the range.

## Provoked failures and robustness

| Question | How it was measured | Result |
| --- | --- | --- |
| Do the numbers depend on the seed? | [`experimentos/sementes.py`](experimentos/sementes.py), 30 seeds of 8,000 leads | the 4 signals (demo converts more, expansion wins more, churners open more tickets and rate lower) hold in **30 of 30**; seed 42 is below p5 on customers and new-business win rate |
| Same seed, same bytes on another OS? | hashes of the 27 CSVs recorded on Windows, checked by CI on Linux | **identical** on Python 3.11, 3.12 and 3.13 |
| Would a renamed column slip through? | a test renames `leads.company` and changes the type of `invoices.amount` | both caught; the release refuses to ship without a MAJOR version |
| Who breaks if a column changes? | [`experimentos/uso_das_colunas.py`](experimentos/uso_das_colunas.py) reads the code of the 18 consumers | `opportunities.closed_date` is used in 10 projects, `leads.lead_id` in 9, `tickets.opened_at` in 8 |
| How far does it scale? | [`experimentos/limites.py`](experimentos/limites.py), 2k to 64k leads | **linear**: 8k leads in 16 s and 129 MB; 64k in 95 s and 309 MB ([`escala.csv`](resultados/escala.csv)) |
| What about tiny inputs? | 1, 10 and 100 leads, 2- and 31-day periods | **5 of 6 crashed** with `KeyError` or `TypeError` ([before](resultados/bordas_antes_da_correcao.csv)). Fixed: 6 of 6 produce valid tables, empty when there is nothing to generate, and the report says why it was not built ([after](resultados/bordas.csv)) |

Rejected alternatives and the cost of each choice: [`docs/decisoes.md`](docs/decisoes.md). What to do when something breaks: [`docs/runbook.md`](docs/runbook.md) (both in Portuguese).

## Problem

CRM, analytics and data science projects need related data with history over time and real quality problems. Real customer data cannot be published, and ready-made datasets are usually a single table.

## Solution

One command generates the 13 tables, the dirty copy, the answer key and the report.

### Install as a package

```bash
pip install "novatech[parquet] @ git+https://github.com/amaral-code/novatech-data-generator@v1.2.0"
novatech --leads 8000 --seed 42 --format csv parquet
```

Without `[parquet]` the install is smaller and writes CSV only. The other portfolio projects install the generator this way, pinned to a version.

### Run from source

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux and macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m novatech --leads 8000 --seed 42
python -m novatech --format csv parquet   # both formats
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--leads` | 8000 | number of leads, which scales everything else |
| `--seed` | 42 | the same seed produces identical files |
| `--start`, `--end` | 2023-01-01, 2026-11-30 | simulated period |
| `--out` | `data` | output folder |
| `--format` | `csv` | one or more of `csv`, `parquet`, `sqlite` |

Output: `data/clean/` (reference), `data/raw/` (dirty accounts, contacts and leads), `data/quality_issues.csv` (answer key) and `data/relatorio.html`. Every column is described in the [data dictionary](docs/dicionario-de-dados.md) (Portuguese).

Table and column names are in English. Category values and free text are in Brazilian Portuguese.

### Report

`data/relatorio.html` is a single file with no dependencies or internet access, with 5 KPIs and 9 charts computed from the generated tables: MRR, leads per month, conversion by channel, funnel, churned vs retained and the injected dirt. Hover the charts for values; each one also has a table view.

## Query in SQL

```bash
novatech --format sqlite        # writes data/novatech.db
```

The database has the 13 tables with primary and foreign keys (SQLite itself rejects orphan rows on load), plus the dirty copies `raw_accounts`, `raw_contacts` and `raw_leads` and the `quality_issues` answer key. It opens in DBeaver, DB Browser for SQLite or any SQL client.

The [`sql/`](sql) folder holds the report KPIs written in SQL, each with the business question and the definition at the top (comments in Portuguese):

| Query | Question | Technique |
| --- | --- | --- |
| [01](sql/01_conversao_de_leads.sql) | What share of leads became customers? | conditional aggregation |
| [02](sql/02_mrr_mensal.sql) | Monthly recurring revenue and growth | CTE, `LAG` |
| [03](sql/03_churn_mensal.sql) | What share of customers churn per month? | CTE |
| [04](sql/04_conversao_por_canal.sql) | Which channel brings the best-converting leads? | `RANK` |
| [05](sql/05_funil_de_oportunidades.sql) | Where do opportunities drop out of the funnel? | `VALUES`, `FIRST_VALUE`, `LAG` |
| [06](sql/06_sinais_de_churn.sql) | What separates churned from retained customers? | multiple CTEs, `LEFT JOIN` |

A test runs every query and compares it with the number Python computes for the report. Each metric definition, and why it was chosen, is in the [metrics glossary](docs/metricas.md) (Portuguese).

## Data model

```mermaid
erDiagram
    campaigns ||--o{ leads : attracts
    sales_reps ||--o{ leads : owns
    leads ||--o| accounts : converts
    accounts ||--o{ contacts : has
    accounts ||--o{ opportunities : negotiates
    opportunities ||--o{ opportunity_stage_history : moves_through
    opportunities ||--o{ opportunity_line_items : contains
    products ||--o{ opportunity_line_items : sold_as
    opportunities ||--o{ subscriptions : creates
    accounts ||--o{ invoices : pays
    accounts ||--o{ tickets : opens
    accounts ||--o{ reviews : writes
```

## Parquet

With `--format parquet`, every table is also written as Parquet, the data lake format used by the AWS data lake project (06).

| Seed 42, 8,000 leads | CSV | Parquet |
| --- | --- | --- |
| 27 files | 7.51 MB | 2.13 MB (3.5x smaller) |
| Read all of `leads` | 25 ms | 28 ms |
| Read 2 columns of `leads` | 25 ms | 7 ms |

The gain is in size and in reading only the needed columns, which is what Athena charges for. Reading a whole file on a laptop is a tie. Date-only columns are stored as `DATE` and date-times as millisecond timestamps, because Athena and Spark do not handle pandas' default nanoseconds well.

## How realism was built

- **Seasonality:** strong March, August and September, weak January and December, weekends at 25% volume, 25% yearly growth.
- **Conversion:** depends on industry, company size, seniority, channel and engagement. Lead interest is a hidden variable; only its signals are saved.
- **Customer health:** hidden variable driving tickets, satisfaction, reviews, late payments and churn.
- **Cross-sell:** built-in product affinities, such as Analytics with AI Assistant.
- **Reproducibility:** one random generator per table and fixed dates, never "today".
- **Dirt:** duplicates, wrong casing, extra spaces, mixed phone formats, missing fields and invalid emails.

## Limitations

- The patterns above were **programmed in**. A model trained here rediscovers them, which shows method, not a market insight.
- **Seed 42 is on the low side** for customer count and new-business win rate. Comparing two portfolio projects is still fair, since they share the seed; for "a typical NovaTech", use the 30-seed range.
- Ticket and review texts are randomly combined sentences, easier than real text.
- Emails use the reserved `.example` domain. Names and phones are fictional.
- Dirt rates were chosen, not measured from a real CRM.
- Analyzing the data in SQL (project 09) surfaced three limits:
  - loss reasons are drawn at random regardless of stage;
  - ticket priority does not speed up support, because urgent tickets come from unhappy customers whose tickets are harder;
  - campaign costs are low relative to revenue and there is no sales team cost, so CAC and payback come out optimistic.
- Column usage is found by text search: common names (`status`, `name`) are left out of the ranking.
- **Scale measured up to 64k leads.** Beyond that there is no number; everything is generated in memory, and the way forward would be generating in batches by period.

## Projects built on this generator

| Layer | Project | What it does with the data |
| --- | --- | --- |
| CRM | [crm-data-migration](https://github.com/amaral-code/crm-data-migration) | cleans the dirty copy and loads 14,320 records into Salesforce, measuring precision and recall against the answer key |
| CRM | [crm-service-cloud-security](https://github.com/amaral-code/crm-service-cloud-security) | support cases with SLAs and role-based security in the org |
| CRM | [ai-sales-assistant](https://github.com/amaral-code/ai-sales-assistant) | Salesforce sales assistant whose AI answers are checked by code |
| SQL and BI | [sql-revops-analytics](https://github.com/amaral-code/sql-revops-analytics) | 27 business questions in PostgreSQL |
| SQL and BI | [dbt-novatech-warehouse](https://github.com/amaral-code/dbt-novatech-warehouse) | star schema in dbt with 93 data tests |
| SQL and BI | [powerbi-revops-kpis](https://github.com/amaral-code/powerbi-revops-kpis) | MRR, churn, LTV and forecast dashboard in Power BI |
| Engineering | [airflow-revops-pipeline](https://github.com/amaral-code/airflow-revops-pipeline) | daily pipeline with Airflow and dbt |
| Engineering | [aws-data-lake-revops](https://github.com/amaral-code/aws-data-lake-revops) | layered data lake with PySpark and Athena |
| Engineering | [mlops-lead-scoring-aws](https://github.com/amaral-code/mlops-lead-scoring-aws) | lead model served on AWS |
| Engineering | [data-quality-observability](https://github.com/amaral-code/data-quality-observability) | Soda data contracts and alerts |
| Analytics | [customer-cohorts-rfm](https://github.com/amaral-code/customer-cohorts-rfm) | cohorts, retention, LTV and RFM |
| Analytics | [ab-testing-campaigns](https://github.com/amaral-code/ab-testing-campaigns) | campaign A/B test with a decision in reais |
| Analytics | [cpq-pricing-analytics](https://github.com/amaral-code/cpq-pricing-analytics) | discount vs win rate and margin |
| ML | [lead-scoring-ml](https://github.com/amaral-code/lead-scoring-ml) | lead scoring with a protocol committed before the test |
| ML | [churn-prediction](https://github.com/amaral-code/churn-prediction) | churn with leak-free quarterly snapshots |
| ML | [sales-forecasting](https://github.com/amaral-code/sales-forecasting) | forecasting with time-based backtests |
| ML | [customer-voice-nlp](https://github.com/amaral-code/customer-voice-nlp) | sentiment and topics in Portuguese text |
| ML | [cross-sell-recommender](https://github.com/amaral-code/cross-sell-recommender) | next product to offer |

[tableau-sales-funnel](https://github.com/amaral-code/tableau-sales-funnel) uses the data through the project 09 views.

## Tests

```bash
pytest
```

70 tests cover primary and foreign keys, date ordering, nothing happening after churn, business signals, the quality answer key, reproducibility, Parquet types, SQLite keys, SQL KPIs matching Python, the command line, the report numbers, the schema contract and edge inputs.

## CI/CD

| Workflow | When | What it does |
| --- | --- | --- |
| CI (`ci.yml`) | push and pull request | ruff; Python 3.11 to 3.13 matrix with tests, a full generation and a check against hashes recorded on Windows; install as a user |
| Release (`release.yml`) | `v*` tag | tests, tag equals package version, version compatible with the schema contract; publishes wheel, sdist and data in CSV, Parquet and SQLite |
| Dependabot | monthly | pull requests to update actions and dependencies; CI decides |

## Stack

Python 3.11, pandas, numpy, Faker, pyarrow (Parquet), SQLite, SQL, pytest, ruff, GitHub Actions.
