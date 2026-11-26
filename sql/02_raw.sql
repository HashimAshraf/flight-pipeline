-- RAW LAYER: one row per API call or Kafka-delivered API response.
CREATE TABLE IF NOT EXISTS raw.opensky_api_response (
    raw_id          BIGSERIAL PRIMARY KEY,
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    api_time        BIGINT,
    request_params  JSONB,
    state_count     INTEGER,
    payload         JSONB NOT NULL,

    -- Kafka message identification (NULL for direct Airflow ingestion).
    kafka_topic     TEXT,
    kafka_partition INTEGER,
    kafka_offset    BIGINT
);

-- Support queries by ingestion time.
CREATE INDEX IF NOT EXISTS idx_raw_ingested_at
    ON raw.opensky_api_response (ingested_at);

-- Prevent the same Kafka message from being stored twice.
CREATE UNIQUE INDEX IF NOT EXISTS idx_raw_kafka_message
    ON raw.opensky_api_response (kafka_topic, kafka_partition, kafka_offset)
    WHERE kafka_topic IS NOT NULL;