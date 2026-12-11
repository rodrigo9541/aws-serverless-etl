-- rodrigo9541 · 2026-07-12
-- Diario de bordo: as tabelas do Athena em cima do S3. O truque esperto aqui e
-- a "partition projection": o Athena descobre as particoes de data sozinho, sem
-- eu ter que ficar rodando MSCK REPAIR TABLE toda hora. Menos trabalho, menos custo.

CREATE EXTERNAL TABLE IF NOT EXISTS curated_transactions (
    txn_id       string,
    amount       double,
    currency     string,
    amount_usd   double,
    ts           string,
    _ingested_at string
)
PARTITIONED BY (dt string)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://etl-curated/curated/'
TBLPROPERTIES (
    'projection.enabled' = 'true',
    'projection.dt.type' = 'date',
    'projection.dt.range' = '2024-01-01,NOW',
    'projection.dt.format' = 'yyyy-MM-dd',
    'storage.location.template' = 's3://etl-curated/curated/${dt}/'
);

-- Example query the BI team runs: daily revenue in USD.
-- SELECT dt, round(sum(amount_usd), 2) AS revenue_usd
-- FROM curated_transactions
-- WHERE dt >= '2024-06-01'
-- GROUP BY dt ORDER BY dt;
