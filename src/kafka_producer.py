
from __future__ import annotations

import json
import os
import time

from kafka import KafkaProducer
from src.opensky_client import fetch_states


KAFKA_BOOTSTRAP_SERVERS = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"
)
KAFKA_TOPIC = os.getenv(
    "KAFKA_TOPIC", "opensky-flight-data"
)
POLL_INTERVAL = int(os.getenv("KAFKA_POLL_INTERVAL", "60"))


def create_producer() -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
        retries=5,
        acks="all",
    )


def publish_flight_data(producer: KafkaProducer) -> None:
    payload = fetch_states()

    future = producer.send(KAFKA_TOPIC, value=payload)
    metadata = future.get(timeout=30)

    print(
        f"Published flight data: topic={metadata.topic}, "
        f"partition={metadata.partition}, offset={metadata.offset}, "
        f"states={len(payload.get('states') or [])}"
    )


def main() -> None:
    producer = create_producer()
    print(f"Kafka producer started. Sending data every {POLL_INTERVAL} seconds.")

    try:
        while True:
            try:
                publish_flight_data(producer)
            except Exception as error:
                print(f"Error publishing flight data: {error}")

            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        print("Kafka producer stopped.")
    finally:
        producer.flush()
        producer.close()


if __name__ == "__main__":
    main()
