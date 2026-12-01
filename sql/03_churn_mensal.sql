-- Pergunta: que fração dos clientes cancela por mês?
-- Definição: clientes que cancelaram no período divididos pelos clientes-mês
-- faturados. É a média ponderada do churn mensal de clientes (logo churn),
-- e não a fração da base que cancelou no período inteiro.
WITH cancelados AS (
    SELECT COUNT(DISTINCT account_id) AS n
    FROM subscriptions
    WHERE status = 'cancelada'
),
clientes_mes AS (
    SELECT COUNT(*) AS n
    FROM invoices
)
SELECT
    c.n                         AS cancelados,
    m.n                         AS clientes_mes,
    ROUND(1.0 * c.n / m.n, 4)   AS churn_mensal
FROM cancelados AS c
CROSS JOIN clientes_mes AS m;
