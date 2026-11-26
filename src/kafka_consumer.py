from __future__ import annotations

import json
import os

from kafka import KafkaConsumer

from src.load_raw import store_raw_payload
from src.transform import transform_raw


KAFKA_BOOTSTRAP_SERVERS = os.getenv(
    "KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"
)
KAFKA_TOPIC = os.getenv(
    "KAFKA_TOPIC", "opensky-flight-data"
)


def create_consumer() -> KafkaConsumer:
    return KafkaConsumer(
        KAFKA_TOPIC,
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(","),
        group_id="opensky-postgres-consumer",
        auto_offset_reset="earliest",
        enable_auto_commit=False,
        value_deserializer=lambda value: json.loads(value.decode("utf-8")),
    )


def main() -> None:
    consumer = create_consumer()
    print(f"Listening for messages on topic: {KAFKA_TOPIC}")

    try:
        for message in consumer:
            payload = message.value

            raw_id = store_raw_payload(
                payload,
                kafka_topic=message.topic,
                kafka_partition=message.partition,
                kafka_offset=message.offset,
            )

            transform_raw(raw_id)

            consumer.commit()

            print(
                f"Processed Kafka message: raw_id={raw_id}, "
                f"partition={message.partition}, "
                f"offset={message.offset}"
            )

    except KeyboardInterrupt:
        print("Kafka consumer stopped.")

    finally:
        consumer.close()


if __name__ == "__main__":
    main()
