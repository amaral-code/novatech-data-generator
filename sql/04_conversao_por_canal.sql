-- Pergunta: qual canal de aquisição traz os leads que mais viram cliente?
-- Definição: taxa de conversão por canal, com a posição no ranking via RANK.
SELECT
    channel                                              AS canal,
    COUNT(*)                                             AS leads,
    SUM(status = 'convertido')                           AS convertidos,
    ROUND(AVG(status = 'convertido'), 4)                 AS taxa_conversao,
    RANK() OVER (ORDER BY AVG(status = 'convertido') DESC) AS posicao
FROM leads
GROUP BY channel
ORDER BY posicao, canal;
