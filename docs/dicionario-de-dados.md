# Dicionário de dados

Nomes de tabelas e colunas em inglês; valores de categoria e texto livre em português.
Datas no formato `AAAA-MM-DD`; data e hora em `AAAA-MM-DD HH:MM:SS`. Valores em R$.
No SQLite (`--format sqlite`), as mesmas tabelas têm chaves primárias e estrangeiras, e datas ficam como texto ISO; as cópias sujas se chamam `raw_accounts`, `raw_contacts` e `raw_leads`.
No Parquet, colunas só de data têm tipo `DATE` e data com hora `TIMESTAMP` em milissegundos; `csat` é inteiro com nulos.

## products
| Coluna | Descrição |
| --- | --- |
| product_id | `PRD-000001` |
| name | NovaCRM Starter, Pro e Enterprise (planos) e cinco add-ons |
| category | `plataforma`, `add-on`, `serviço` |
| monthly_price | preço de tabela por mês |

## sales_reps
| Coluna | Descrição |
| --- | --- |
| rep_id | `REP-000001` |
| name, email | vendedor fictício, e-mail em `novatech.example` |
| region | Sudeste, Sul, Nordeste, Centro-Oeste, Norte |
| skill | variável da simulação que mexe na taxa de ganho. **Não use como feature**: numa empresa real ela não existe |

## campaigns
| Coluna | Descrição |
| --- | --- |
| campaign_id | `CMP-000001` |
| name | canal e trimestre, por exemplo `webinar 2025 T3` |
| channel | `google_ads`, `linkedin_ads`, `email`, `webinar`, `evento`, `indicacao`, `organico` |
| start_date, end_date | trimestre da campanha |
| cost | custo da campanha |

## leads
| Coluna | Descrição |
| --- | --- |
| lead_id | `LEA-000001` |
| created_date | entrada do lead |
| first_name, last_name, email, phone, company | dados fictícios. Telefone em `+55DD9XXXXXXXX` |
| industry | 8 setores |
| company_size | `1-10`, `11-50`, `51-200`, `201-1000`, `1000+` |
| seniority | `analista`, `coordenador`, `gerente`, `diretor`, `c-level` |
| state | UF |
| channel, campaign_id | origem do lead |
| owner_rep_id | vendedor responsável |
| page_views, email_opens | engajamento |
| attended_webinar, requested_demo | 0 ou 1 |
| status | `novo` (até 14 dias), `em_qualificacao`, `descartado` (mais de 90 dias sem converter), `convertido` |
| converted_date | vazio se não converteu |

## accounts
Um lead convertido vira uma conta.

| Coluna | Descrição |
| --- | --- |
| account_id | `ACC-000001` |
| source_lead_id | lead de origem |
| name, industry, company_size, state | herdados do lead |
| employees | número dentro da faixa de porte |
| city | cidade |
| owner_rep_id | vendedor da conta |
| created_date | data da conversão |

## contacts
| Coluna | Descrição |
| --- | --- |
| contact_id | `CON-000001` |
| account_id | conta |
| first_name, last_name, email, phone, seniority | pessoa na conta |
| is_primary | `True` para o contato que era o lead |
| created_date | data de criação |

## opportunities
| Coluna | Descrição |
| --- | --- |
| opportunity_id | `OPP-000001` |
| account_id, rep_id | conta e vendedor |
| type | `novo_negocio` (primeira venda) ou `expansao` (venda a quem já é cliente) |
| created_date | abertura |
| stage | `Qualificação`, `Descoberta`, `Proposta`, `Negociação`, `Fechada Ganha`, `Fechada Perdida` |
| expected_close_date | previsão do vendedor; igual a `closed_date` quando fechada |
| closed_date | vazio se ainda aberta |
| amount | valor anual (soma dos itens × 12) |
| loss_reason | motivo da perda, só em `Fechada Perdida` |

## opportunity_stage_history
| Coluna | Descrição |
| --- | --- |
| opportunity_id | oportunidade |
| stage | etapa |
| entered_date | quando entrou na etapa |

## opportunity_line_items
| Coluna | Descrição |
| --- | --- |
| line_item_id | `LIN-000001` |
| opportunity_id, product_id | oportunidade e produto |
| monthly_price | preço mensal já com desconto |
| discount | 0; 0,05; 0,10 ou 0,15 |

## subscriptions
Um item vendido em oportunidade ganha vira uma assinatura.

| Coluna | Descrição |
| --- | --- |
| subscription_id | `SUB-000001` |
| account_id, product_id, opportunity_id | origem |
| start_date | fechamento da venda |
| end_date | data do cancelamento da conta; vazio se ativa |
| mrr | receita mensal do item |
| status | `ativa` ou `cancelada` |

## invoices
Uma fatura por cliente por mês, enquanto ele está ativo.

| Coluna | Descrição |
| --- | --- |
| invoice_id | `INV-000001` |
| account_id | cliente |
| invoice_date | mês de referência |
| amount | MRR do cliente naquele mês |
| status | `paga` ou `paga_com_atraso` |

## tickets
| Coluna | Descrição |
| --- | --- |
| ticket_id | `TIC-000001` |
| account_id | cliente |
| opened_at, closed_at | abertura e fechamento; `closed_at` vazio se aberto |
| category | `desempenho`, `integracao`, `cobranca`, `usabilidade`, `erro` |
| priority | `baixa`, `média`, `alta`, `urgente` |
| subject, description | texto em português |
| status | `resolvido` ou `aberto` |
| csat | satisfação de 1 a 5; vazio quando o cliente não respondeu |

## reviews
| Coluna | Descrição |
| --- | --- |
| review_id | `REV-000001` |
| account_id | cliente |
| review_date | data |
| rating | nota de 1 a 5 |
| text | avaliação em português |

## quality_issues (gabarito)
Só existe para as tabelas em `raw/`: `accounts`, `contacts` e `leads`.

| Coluna | Descrição |
| --- | --- |
| table | tabela afetada |
| record_id | id do registro em `raw/`. Numa duplicata, é o id novo |
| column | coluna alterada |
| issue | `duplicate`, `casing`, `whitespace`, `phone_format`, `missing`, `invalid_email` |
| original_value | valor antes da sujeira. Numa duplicata, o id do registro original |
