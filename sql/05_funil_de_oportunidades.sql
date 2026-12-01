-- Pergunta: onde as oportunidades se perdem no funil?
-- Definição: oportunidades que chegaram a cada etapa, com a fração da
-- primeira etapa (FIRST_VALUE) e da etapa anterior (LAG).
WITH etapas (etapa, ordem) AS (
    VALUES ('Qualificação', 1), ('Descoberta', 2), ('Proposta', 3),
           ('Negociação', 4), ('Fechada Ganha', 5)
),
chegaram AS (
    SELECT
        e.etapa,
        e.ordem,
        COUNT(DISTINCT h.opportunity_id) AS oportunidades
    FROM etapas AS e
    LEFT JOIN opportunity_stage_history AS h ON h.stage = e.etapa
    GROUP BY e.etapa, e.ordem
)
SELECT
    etapa,
    oportunidades,
    ROUND(1.0 * oportunidades / FIRST_VALUE(oportunidades) OVER (ORDER BY ordem), 4) AS da_primeira_etapa,
    ROUND(1.0 * oportunidades / LAG(oportunidades) OVER (ORDER BY ordem), 4)         AS da_etapa_anterior
FROM chegaram
ORDER BY ordem;
