# Glossário de métricas

Como cada indicador do relatório é calculado. A mesma métrica existe em Python (`novatech/report.py`) e em SQL (pasta [`sql/`](../sql)), e um teste prova que as duas dão o mesmo número.

Valores com seed 42 e 8.000 leads.

| Métrica | Definição | Valor | SQL |
| --- | --- | --- | --- |
| Taxa de conversão de lead | leads com status `convertido` ÷ todos os leads | 20,7% (1.653 de 8.000) | [01](../sql/01_conversao_de_leads.sql) |
| MRR | soma das faturas do mês; cada cliente ativo tem uma fatura por mês | R$ 928.579 em nov 2026 | [02](../sql/02_mrr_mensal.sql) |
| Crescimento do MRR | MRR do mês ÷ MRR do mês anterior − 1 | 3,5% em nov 2026 | [02](../sql/02_mrr_mensal.sql) |
| Clientes ativos | clientes com fatura no mês | 390 em nov 2026 | [02](../sql/02_mrr_mensal.sql) |
| Churn mensal de clientes | clientes que cancelaram ÷ clientes-mês faturados no período | 2,1% (172 ÷ 8.199) | [03](../sql/03_churn_mensal.sql) |
| Conversão por canal | taxa de conversão dentro de cada canal, ranqueada | indicação 32,9%, e-mail 16,4% | [04](../sql/04_conversao_por_canal.sql) |
| Funil | oportunidades que chegaram a cada etapa ÷ as da primeira etapa | 36,9% chegam a Fechada Ganha | [05](../sql/05_funil_de_oportunidades.sql) |
| Sinais de churn | tickets por mês faturado, faturas com atraso e nota média, por grupo | tickets 0,40 x 0,24; atraso 9,0% x 5,7%; nota 3,43 x 3,91 | [06](../sql/06_sinais_de_churn.sql) |

## Decisões de definição

- **Churn mensal, e não churn do período.** 172 de 562 clientes cancelaram em quase quatro anos (30,6%), mas esse número cresce só com o tempo de observação. Dividir pelos clientes-mês dá a taxa por mês, comparável entre períodos de tamanhos diferentes.
- **Churn de clientes (logo churn), e não de receita.** Um cliente grande e um pequeno pesam igual. Churn de receita pesaria pelo MRR perdido.
- **Funil por "chegou à etapa"**, e não pela etapa atual: a oportunidade perdida em Proposta conta em Qualificação, Descoberta e Proposta. Assim a taxa entre etapas mostra onde o negócio se perde. A maior queda está entre Proposta e Negociação: 74,0% passam.
- **Oportunidades de expansão entram no funil.** Separar novo negócio de expansão é um filtro por `type` na consulta.
- **Taxa de conversão conta leads ainda em aberto** no denominador. Os 697 leads com status `novo` ou `em_qualificacao` ainda podem converter, então a taxa dos meses mais recentes fica subestimada. Para comparar safras, use só leads com mais de 90 dias.
