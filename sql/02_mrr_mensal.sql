-- Pergunta: quanto a empresa fatura por mês em receita recorrente, e quanto cresce?
-- Definição: MRR é a soma das faturas do mês (uma por cliente ativo).
-- Crescimento compara com o mês anterior via LAG.
WITH mensal AS (
    SELECT
        substr(invoice_date, 1, 7) AS mes,
        SUM(amount)                AS mrr,
        COUNT(*)                   AS clientes_ativos
    FROM invoices
    GROUP BY mes
)
SELECT
    mes,
    ROUND(mrr, 2)                                          AS mrr,
    clientes_ativos,
    ROUND(mrr / LAG(mrr) OVER (ORDER BY mes) - 1, 4)       AS crescimento_mensal
FROM mensal
ORDER BY mes;
