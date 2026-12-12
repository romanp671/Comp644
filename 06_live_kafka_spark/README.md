# COMP 644 — Live Kafka to Spark Integration

This is a **new integrated streaming module** for the existing crash project. Unlike the earlier independent Spark file replay and Kafka producer/consumer tests, **Spark actually reads messages from a Kafka topic here**. As a message arrives through HTTP, the producer publishes it to Kafka and Spark consumes it in a micro-batch.

**Important distinction:** this is a running *live message-processing system*. It does **not** automatically receive current CHP traffic incidents. The included test message is clearly labeled as a test. To claim *live reported traffic data*, you would need to connect a genuine live traffic source to the HTTP endpoint and verify that source.

## Windows + Docker Desktop + WSL2 setup

Place this folder at `C:\Users\Roman\Downloads\COMP644_Crash_Project\06_live_kafka_spark`.

**1. Windows PowerShell — start a broker:**

```powershell
docker compose up -d
```

Wait for the broker to be ready. Then create the topic:

```powershell
docker exec comp644-kafka-live /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --if-not-exists --topic comp644-live-collisions --partitions 1 --replication-factor 1
```

If it says broker unavailable, check `docker logs comp644-kafka-live` and retry after Kafka starts.

**2. WSL2 Ubuntu terminal — start Spark and leave it running:**

```bash
cd /mnt/c/Users/Roman/Downloads/COMP644_Crash_Project/06_live_kafka_spark
spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.2.0 live_spark_consumer.py
```

This command assumes **Spark/PySpark 4.2.0**, available from your earlier project, and Java 17 or 21 in WSL2. For another Spark version, change `4.2.0` in the Kafka connector coordinate to match `spark-submit --version`. The connector JAR must be downloaded from Maven the first time, so internet access may be needed.

Wait for Spark to print `SPARK QUERY ACTIVE: waiting for new Kafka messages` before sending a test event. If you change checkpoint state or restart with the same checkpoint, Spark will resume from recorded offsets.

**3. Second Windows PowerShell terminal — start the HTTP producer:**

```powershell
cd "C:\Users\Roman\Downloads\COMP644_Crash_Project\06_live_kafka_spark"
py -m pip install -r requirements_producer.txt
py http_ingest.py
```

**4. Third Windows PowerShell terminal — send a test event AFTER Spark is running:**

```powershell
cd "C:\Users\Roman\Downloads\COMP644_Crash_Project\06_live_kafka_spark"
py send_test_event.py
```

The HTTP response should say `delivered_to_kafka` and give an event ID. That proves the broker acknowledged the message; it does **not** on its own prove Spark consumed it. Watch the **Spark terminal** for `LIVE KAFKA -> SPARK: BATCH ...`, then inspect:

```powershell
py check_stream.py
```

Look inside `live_results/batch_000000.json` (the batch number may differ). It contains the event ID and its source. Seeing the same new event ID in Kafka's acknowledgement and Spark's saved batch is evidence of the *integrated* connection.

**5. Sending another new event manually:**

```powershell
$event = @{
    collision_type = "Side swipe"
    weather = "Cloudy"
    lighting = "Daylight"
    road_condition = "Wet"
    number_injured = 0
    number_killed = 0
    source = "manual_entry"
} | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:8765/collision" -Method Post -ContentType "application/json" -Body $event
```

Only submit actual observations as `manual_entry`. For testing, set `source` to `TEST_EVENT_NOT_REAL_COLLISION` or `test` and describe it accurately.

## What gets saved

`live_results/batch_*.json` contains per-micro-batch metrics from Kafka events consumed by Spark: counts by collision type, injury-outcome category, first 100 event IDs, and up to five samples. `live_checkpoint/` stores Spark streaming offsets; both stay on your own machine and should not be committed. The program derives an outcome only when numbers make it possible; unknown outcome values remain `Unknown`.

## Current scope

- Live HTTP ingestion → Kafka producer → Kafka topic → **Spark Structured Streaming** → JSON batch results.
- **No historical CSV replay required** for this module.
- Local Docker broker and local Spark worker threads, not a production cluster.
- No automatic external real-time traffic source and no continuously updating dashboard (yet).
- This module should only be described as completed in the final submission **after you run it and confirm a matching event ID on both sides**.

## Reference documentation

- [Spark Kafka Integration](https://spark.apache.org/docs/4.2.0/structured-streaming-kafka-integration.html)
- [Apache Kafka Docker](https://kafka.apache.org/41/getting-started/docker/)
