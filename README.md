[English](README.en.md)

[![CI](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/novatech-data-generator/actions/workflows/ci.yml)

# NovaTech Data Generator

Gerador de dados sintéticos de uma empresa SaaS B2B fictícia, a NovaTech: do lead ao cancelamento.

## Problema

Projetos de CRM, análise e ciência de dados precisam de dados relacionados entre si, com histórico no tempo e problemas reais de qualidade. Base de cliente de verdade não pode ser publicada, e datasets prontos costumam ter uma tabela só.

## Solução

Um comando gera 13 tabelas coerentes, uma cópia "suja" delas e um gabarito dos erros injetados.

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux e macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m novatech --leads 8000 --seed 42
```

| Parâmetro | Padrão | O que faz |
| --- | --- | --- |
| `--leads` | 8000 | quantidade de leads, que dimensiona o resto |
| `--seed` | 42 | mesma seed gera arquivos idênticos |
| `--start`, `--end` | 2023-01-01, 2026-11-30 | período simulado |
| `--out` | `data` | pasta de saída |

Saída: `data/clean/` (referência), `data/raw/` (com sujeira em contas, contatos e leads), `data/quality_issues.csv` (gabarito) e `data/relatorio.html`. São 27 arquivos CSV, cerca de 7 MB, gerados em menos de 1 minuto. Cada coluna está descrita no [dicionário de dados](docs/dicionario-de-dados.md).

## Relatório

Cada execução grava `data/relatorio.html`: um arquivo só, sem dependência nem internet, com os indicadores e os gráficos calculados das tabelas geradas. Passe o mouse nos gráficos para ver os valores; cada um tem também a versão em tabela.

![Relatório gerado com seed 42](docs/relatorio.png)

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

## Testes

```bash
pytest
```

33 testes cobrem chaves únicas e estrangeiras, ordem das datas, nada acontecendo depois do cancelamento, sinais de negócio, gabarito de qualidade, reprodutibilidade e os números do relatório. O GitHub Actions roda tudo a cada push.

## Tecnologias

Python 3.11, pandas, numpy, Faker, pytest.
