from __future__ import annotations

import json
import psycopg2

from src.config import database_config
from src.opensky_client import fetch_states


def store_raw_payload(
    payload: dict,
    kafka_topic: str | None = None,
    kafka_partition: int | None = None,
    kafka_offset: int | None = None,
) -> int:
    conn = psycopg2.connect(**database_config())

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO raw.opensky_api_response (
                        api_time,
                        request_params,
                        state_count,
                        payload,
                        kafka_topic,
                        kafka_partition,
                        kafka_offset
                    )
                    VALUES (%s, %s::jsonb, %s, %s::jsonb, %s, %s, %s)
                    ON CONFLICT (
                        kafka_topic,
                        kafka_partition,
                        kafka_offset
                    )
                    WHERE kafka_topic IS NOT NULL
                    DO NOTHING
                    RETURNING raw_id
                    """,
                    (
                        payload.get("time"),
                        json.dumps(payload.get("_request_params", {})),
                        len(payload.get("states") or []),
                        json.dumps(payload),
                        kafka_topic,
                        kafka_partition,
                        kafka_offset,
                    ),
                )

                result = cur.fetchone()

                if result is not None:
                    return int(result[0])

                # The Kafka message was already inserted.
                cur.execute(
                    """
                    SELECT raw_id
                    FROM raw.opensky_api_response
                    WHERE kafka_topic = %s
                      AND kafka_partition = %s
                      AND kafka_offset = %s
                    """,
                    (kafka_topic, kafka_partition, kafka_offset),
                )

                existing = cur.fetchone()

                if existing is None:
                    raise RuntimeError(
                        "Could not find the existing Kafka message record."
                    )

                return int(existing[0])

    finally:
        conn.close()


def extract_and_load() -> int:
    payload = fetch_states()
    return store_raw_payload(payload)


if __name__ == "__main__":
    raw_id = extract_and_load()
    print(
        "Stored OpenSky response in raw.opensky_api_response "
        f"(raw_id={raw_id})"
    )