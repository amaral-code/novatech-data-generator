[Português](README.md)

[![CI](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml) [![Release](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/release.yml) [![Versão](https://img.shields.io/github/v/release/amaral-code/novatech-data-generator)](https://github.com/amaral-code/novatech-data-generator/releases)

# NovaTech Data Generator

Synthetic data for NovaTech, a fictional B2B SaaS company, from lead to churn: 13 related tables, a copy with deliberate errors and a report generated on every run.

![KPIs and MRR from the report generated with seed 42](docs/relatorio-topo.png)

<sub>Top of the HTML report (labels in Portuguese). [See the full report](docs/relatorio.png).</sub>

## At a glance

- **13 consistent tables:** leads, accounts, contacts, opportunities with stage history, subscriptions, invoices, tickets and reviews in Portuguese.
- **Real business signals in the data:** seasonality, conversion driven by profile and engagement, unhappy customers who open more tickets and churn more.
- **Dirty copy with an answer key:** 4,444 logged issues (duplicates, malformed phones, invalid emails) to practice data quality.
- **SQL-ready:** SQLite database with primary and foreign keys, and the KPIs written in SQL (CTEs and window functions), checked against Python by tests.
- **CSV, Parquet or SQLite**, pip-installable, and byte-identical files for the same seed.

## Results (seed 42, 8,000 leads)

| Metric | Value |
| --- | --- |
| Accounts / contacts | 1,653 / 3,114 |
| Opportunities (open) | 1,894 (94) |
| Lead conversion | 20.7% |
| Conversion with / without demo request | 46.4% / 16.5% |
| Conversion from referral / email | 32.9% / 16.4% |
| Win rate: new business / expansion | 35.8% / 59.8% |
| Median sales cycle | 34 days |
| Customers / churned | 562 / 172 (30.6% over the period) |
| Monthly logo churn | 2.1% |
| MRR in November 2026 | R$ 928,579 |
| Tickets per month: churned / retained | 0.40 / 0.24 |
| Average rating: churned / retained | 3.43 / 3.91 |
| Quality issues in the answer key | 4,444 |

## Problem

CRM, analytics and data science projects need related data with history over time and real quality problems. Real customer data cannot be published, and ready-made datasets are usually a single table.

## Solution

One command generates the 13 tables, the dirty copy, the answer key and the report.

### Install as a package

```bash
pip install "novatech[parquet] @ git+https://github.com/amaral-code/novatech-data-generator@v1.1.0"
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

Output: `data/clean/` (reference), `data/raw/` (dirty accounts, contacts and leads), `data/quality_issues.csv` (answer key) and `data/relatorio.html`. 27 CSV files, about 7 MB, generated in under 1 minute. Every column is described in the [data dictionary](docs/dicionario-de-dados.md) (Portuguese).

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

With `--format parquet`, every table is also written as Parquet, the data lake format the AWS projects (05 and 06) will use.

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
- Ticket and review texts are randomly combined sentences, easier than real text.
- Emails use the reserved `.example` domain. Names and phones are fictional.
- Analyzing the data in SQL (project 09) surfaced three limits:
  - loss reasons are drawn at random regardless of stage, so there is no pattern to find there;
  - ticket priority does not speed up support: urgent tickets take longer, because they come from unhappy customers whose tickets are harder;
  - campaign costs are low relative to revenue and there is no sales team cost, so CAC and payback come out too optimistic.

## Projects built on this generator

Every portfolio project uses the same fictional company and installs this package pinned to a version.

| Project | What it does with the data |
| --- | --- |
| [sql-revops-analytics](https://github.com/amaral-code/sql-revops-analytics) | loads it into PostgreSQL (Supabase), answers 27 business questions in SQL and cleans the dirty copy, measuring precision and recall against the answer key |
| [tableau-sales-funnel](https://github.com/amaral-code/tableau-sales-funnel) | exports the project 09 views to CSV and builds the funnel dashboard in Tableau, with 3 business recommendations computed in SQL |

## Tests

```bash
pytest
```

58 tests cover primary and foreign keys, date ordering, nothing happening after churn, business signals, the quality answer key, reproducibility in both formats, Parquet types, SQLite keys, SQL KPIs matching Python, the command line and the report numbers. GitHub Actions runs the tests and installs the package on a clean machine on every push.

## Stack

Python 3.11, SQL (SQLite), pandas, numpy, Faker, pyarrow (Parquet), pytest, GitHub Actions.
