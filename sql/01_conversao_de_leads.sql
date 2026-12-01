-- Pergunta: que fração dos leads virou cliente?
-- Definição: leads com status 'convertido' divididos por todos os leads do período.
SELECT
    COUNT(*)                             AS leads,
    SUM(status = 'convertido')           AS convertidos,
    ROUND(AVG(status = 'convertido'), 4) AS taxa_conversao
FROM leads;
