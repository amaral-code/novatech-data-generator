-- Pergunta: o que diferencia quem cancelou de quem ficou?
-- Definição: médias por cliente de tickets por mês faturado e de faturas pagas
-- com atraso; nota média por avaliação.
WITH cancelados AS (
    SELECT DISTINCT account_id
    FROM subscriptions
    WHERE status = 'cancelada'
),
por_cliente AS (
    SELECT
        i.account_id,
        CASE WHEN c.account_id IS NULL THEN 'ficou' ELSE 'cancelou' END AS grupo,
        COUNT(*)                AS meses,
        AVG(i.status <> 'paga') AS atraso
    FROM invoices AS i
    LEFT JOIN cancelados AS c ON c.account_id = i.account_id
    GROUP BY i.account_id
),
tickets_por_cliente AS (
    SELECT account_id, COUNT(*) AS tickets
    FROM tickets
    GROUP BY account_id
),
notas AS (
    SELECT
        CASE WHEN c.account_id IS NULL THEN 'ficou' ELSE 'cancelou' END AS grupo,
        AVG(r.rating) AS nota_media
    FROM reviews AS r
    LEFT JOIN cancelados AS c ON c.account_id = r.account_id
    GROUP BY grupo
)
SELECT
    p.grupo,
    COUNT(*)                                                  AS clientes,
    ROUND(AVG(COALESCE(t.tickets, 0) * 1.0 / p.meses), 4)     AS tickets_por_mes,
    ROUND(AVG(p.atraso), 4)                                   AS faturas_com_atraso,
    ROUND(n.nota_media, 4)                                    AS nota_media
FROM por_cliente AS p
LEFT JOIN tickets_por_cliente AS t ON t.account_id = p.account_id
JOIN notas AS n ON n.grupo = p.grupo
GROUP BY p.grupo, n.nota_media
ORDER BY p.grupo DESC;
