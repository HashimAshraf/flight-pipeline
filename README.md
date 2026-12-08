OpenSky Flight Data Pipeline

An end-to-end data engineering project built around the OpenSky Network REST API. This project covers data extraction, transformation, warehouse development, workflow orchestration, and Kafka-based streaming using Python, PostgreSQL, Apache Airflow, and Docker.

Internship Roadmap

Week

Focus

Status

Week 1

ELT foundations and data warehouse

Completed

Week 2

Airflow orchestration and Docker

Completed

Week 3

Kafka-based streaming pipeline

Completed

Reporting milestone

Power BI dashboard

Completed

Architecture

The project supports two ingestion workflows that share the same PostgreSQL data warehouse.

1. Airflow-orchestrated ELT pipeline

OpenSky Network REST API
          |
          v
    Python Extractor
          |
          v
raw.opensky_api_response
          |
          v
staging.opensky_states
          |
          v
      Validation
          |
          v
   Warehouse Tables
    |       |       |
    v       v       v
 dim_    dim_    fact_flight_
aircraft  date    position

Apache Airflow orchestrates the workflow:

Initialize database objects.

Extract OpenSky data and load raw responses.

Transform data into staging and warehouse tables.

The DAG is scheduled hourly.

2. Kafka streaming pipeline

       OpenSky Network REST API
                  |
                  v
          Kafka Producer
                  |
                  v
       Kafka: opensky-flight-data
                  |
                  v
          Kafka Consumer
                  |
                  v
       PostgreSQL Raw Layer
                  |
                  v
          Staging Layer
                  |
                  v
       Validation and Cleaning
                  |
                  v
          Data Warehouse

The producer periodically fetches OpenSky aircraft state data and publishes the API response to Kafka.

The consumer reads messages from Kafka, stores them in PostgreSQL, and invokes the existing transformation logic to populate staging and warehouse tables.

The producer and consumer run as independent Docker Compose services.

Technologies Used

Python — API extraction, data processing, Kafka producer and consumer.

PostgreSQL 16 — raw data storage, staging, and warehouse.

Apache Kafka 3.9.1 — message broker using KRaft mode.

Apache Airflow 2.10.5 — workflow orchestration.

Docker Compose — containerized application services.

SQL — validation, transformations, UPSERTs, and analytical queries.

Git and GitHub — version control.

Repository Structure

flight-pipeline/
|
|-- dags/
|   |-- opensky_elt_dag.py
|
|-- src/
|   |-- config.py
|   |-- opensky_client.py
|   |-- load_raw.py
|   |-- transform.py
|   |-- kafka_producer.py
|   |-- kafka_consumer.py
|
|-- sql/
|   |-- 00_init.sql
|   |-- 02_raw.sql
|   |-- 05_transform.sql
|   |-- 06_analytics.sql
|
|-- scripts/
|   |-- init-databases.sh
|
|-- docs/
|   |-- evidence/
|   |-- troubleshooting.md
|
|-- Dockerfile
|-- docker-compose.yml
|-- requirements.txt
|-- .env.example
|-- README.md

Week 1 — ELT Foundations

The first stage established the data engineering foundations.

Implemented

Designed PostgreSQL schemas: raw, staging, and warehouse.

Retrieved aircraft state vectors from the OpenSky REST API.

Stored original API responses in PostgreSQL using JSONB.

Converted state-vector arrays into typed staging records.

Validated coordinates and position timestamps.

Retained rejected records with validation flags and rejection reasons.

Created a warehouse star schema:

warehouse.dim_aircraft

warehouse.dim_date

warehouse.fact_flight_position

Implemented analytical SQL queries using CTEs, LAG, and LEAD.

Used UPSERT operations to support repeatable transformations.

Data quality

Records with missing or invalid coordinates or missing position timestamps remain in staging with is_valid = false and a rejection reason. Only valid records are loaded into the warehouse.

Week 2 — Airflow Orchestration

The second stage automated the original ELT workflow.

Implemented

Created an Apache Airflow DAG named opensky_flight_elt.

Configured the DAG for hourly execution.

Implemented three tasks:

initialize_database_objects

extract_load_raw

transform_to_warehouse

Containerized PostgreSQL and Airflow using Docker Compose.

Configured service networking and PostgreSQL connections.

Verified successful DAG execution and warehouse loading.

Documented troubleshooting procedures.

Running Airflow

Open the Airflow web interface:

http://localhost:8080

Unpause opensky_flight_elt and trigger a run if required.

All three tasks should complete successfully.

Week 3 — Kafka Streaming

The third stage introduced a streaming architecture alongside the existing Airflow pipeline.

Implemented

Kafka broker

Added Apache Kafka 3.9.1.

Configured Kafka in KRaft mode without ZooKeeper.

Created the opensky-flight-data topic.

Configured internal Docker networking.

Producer

Implemented src/kafka_producer.py.

Fetches aircraft state data from OpenSky.

Publishes API responses to Kafka.

Uses a configurable polling interval, defaulting to 60 seconds.

Consumer

Implemented src/kafka_consumer.py.

Subscribes to opensky-flight-data.

Reads and deserializes Kafka messages.

Inserts messages into PostgreSQL.

Invokes the existing staging and warehouse transformation logic.

Commits Kafka offsets after successful processing.

PostgreSQL integration

Added Kafka topic, partition, and offset metadata to the raw table.

Added a unique partial index on Kafka message identity:
(kafka_topic, kafka_partition, kafka_offset).

Implemented duplicate-safe raw ingestion.

Reused the existing transformation logic instead of creating a separate warehouse pipeline.

Docker Compose

The producer and consumer run as independent services alongside Kafka, PostgreSQL, and Airflow.

Verification

The following checks were completed successfully:

Kafka broker and topic availability.

Producer and consumer running independently.

Continuous Kafka message ingestion.

Raw PostgreSQL record insertion.

Staging record creation and validation.

Warehouse fact record creation.

Kafka message identity unique index.

Successful execution of the original Airflow DAG alongside Kafka.

The latest five inspected Kafka records had valid staging records and corresponding warehouse records.

Configuration

Copy .env.example to .env.

Windows PowerShell

Copy-Item .env.example .env

macOS/Linux

cp .env.example .env

Edit .env and configure the required development passwords and OpenSky API credentials.

Never commit .env, API credentials, access tokens, passwords, or private keys.

The default bounding box covers a small region over Pakistan. Adjust it according to OpenSky's current API requirements and usage limits.

Running the Project

Prerequisites

Git

Docker Desktop with Docker Compose

WSL2 recommended for Windows

OpenSky account and API credentials, if required for your access level

PostgreSQL client or DBeaver (optional)

Start the services

Ensure Docker Desktop is running and .env is configured.

Build the application image:

docker compose build

Initialize the Airflow metadata database if this is a fresh installation:

docker compose up airflow-init

Start the project services:

docker compose up -d

Check service status:

docker compose ps

Access Airflow

Open:

http://localhost:8080

Inspect Kafka streaming logs

docker compose logs --tail=50 flight-producer

docker compose logs --tail=50 flight-consumer

Inspect PostgreSQL

docker compose exec postgres psql -P pager=off -U postgres -d flights_dw

Useful tables include:

raw.opensky_api_response

staging.opensky_states

warehouse.dim_aircraft

warehouse.dim_date

warehouse.fact_flight_position

To stop the services without deleting persistent database or Kafka data:

docker compose down

Data Model and Idempotency

Raw layer: Preserves original API responses as JSONB. Kafka-ingested records additionally store topic, partition, and offset.

Kafka deduplication: A unique partial index prevents duplicate Kafka message identities from being inserted into the raw table.

Staging layer: Uses (icao24, time_position) as its business key and supports repeatable UPSERT operations.

Aircraft dimension: Uses icao24 as a unique natural key.

Date dimension: Uses a unique date_key in YYYYMMDD format.

Fact table: Uses (aircraft_key, position_ts) as its unique business key.

Kafka offsets are committed after successful database processing. The raw Kafka message identity and transformation UPSERTs support safe reprocessing.

The raw table intentionally retains API extraction history.

Power BI Dashboard

The completed Power BI report connects to the PostgreSQL data warehouse and presents the collected OpenSky flight data across three report pages.

Page 1 - Flight Operations Overview

Provides an overview of flight position records, unique aircraft, average speed, average altitude, geographic distribution, activity over time, country breakdown, and aircraft details.

Page 2 - Aircraft Performance Analysis

Examines aircraft speed, altitude, vertical movement, country-level performance, and individual aircraft performance.

Page 3 - Pipeline & Streaming Insights

Presents raw, staging, and warehouse record counts, Kafka ingestion information, data quality indicators, and ingestion trends.

The Power BI report file is maintained separately from this Git repository.

Evidence

Screenshots documenting the implementation and successful execution are maintained in docs/evidence/.

Airflow and PostgreSQL evidence:

- airflow-success.png - successful Airflow DAG execution.
- postgres-warehouse-results.png - PostgreSQL warehouse query results.

Kafka streaming evidence:

- kafka-services-running.png - Kafka and related services running.
- kafka-warehouse-results.png - Kafka ingestion and warehouse results.

Power BI dashboard evidence:

- dashboard-overview.png - Flight Operations Overview.
- dashboard-aircraft-performance.png - Aircraft Performance Analysis.
- dashboard-pipeline-streaming.png - Pipeline & Streaming Insights.

Troubleshooting

Refer to docs/troubleshooting.md for diagnostic commands and documented issues encountered during development.

Project Status

The ELT foundations, Airflow orchestration, Kafka streaming pipeline, and Power BI dashboard milestones documented in this repository have been completed. Further enhancements can be added as project requirements evolve.

Data Source

OpenSky Network

Respect OpenSky's current terms, API documentation, authentication requirements, and rate or credit limits.