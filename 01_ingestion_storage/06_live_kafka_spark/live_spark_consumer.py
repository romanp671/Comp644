"""Genuine Kafka -> Spark Structured Streaming connection.

Run with spark-submit + the Spark Kafka connector. Spark reads actual
Kafka messages as they arrive, not CSVs or replay files.
"""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, from_json, when
from pyspark.sql.types import IntegerType, StringType, StructField, StructType

BROKER = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPIC = os.environ.get("KAFKA_TOPIC", "comp644-live-collisions")
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "live_results"
CHECKPOINT = ROOT / "live_checkpoint"

SCHEMA = StructType([
    StructField("event_id", StringType()),
    StructField("received_at", StringType()),
    StructField("collision_type", StringType()),
    StructField("weather", StringType()),
    StructField("lighting", StringType()),
    StructField("road_condition", StringType()),
    StructField("number_injured", IntegerType()),
    StructField("number_killed", IntegerType()),
    StructField("source", StringType()),
])


def process_batch(batch, batch_id):
    """Save proof of each Kafka micro-batch after Spark processes it."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    batch.persist()
    try:
        total = batch.count()
        if not total:
            return
        valid = batch.filter(col("event_id").isNotNull() & col("collision_type").isNotNull())
        valid.persist()
        try:
            count = valid.count()
            # Simple categories: absent outcome fields are NOT treated as zero.
            with_outcome = valid.withColumn(
                "outcome",
                when(
                    (col("number_injured") > 0) | (col("number_killed") > 0),
                    "Injury/Fatal",
                ).when(
                    (col("number_injured") == 0) & (col("number_killed") == 0),
                    "No Injury",
                ).otherwise("Unknown"),
            )
            types = {r["collision_type"]: r["count"] for r in with_outcome.groupBy("collision_type").count().collect()}
            outcomes = {r["outcome"]: r["count"] for r in with_outcome.groupBy("outcome").count().collect()}
            ids = [r["event_id"] for r in valid.select("event_id").limit(100).collect()]
            sample = [r.asDict() for r in valid.select("event_id", "source", "received_at", "collision_type").limit(5).collect()]
            result = {
                "stream": "LIVE Kafka -> Spark Structured Streaming",
                "processed_utc": datetime.now(timezone.utc).isoformat(),
                "topic": TOPIC,
                "batch_id": int(batch_id),
                "kafka_records": int(total),
                "valid_records": int(count),
                "invalid_records": int(total - count),
                "collision_type_counts": types,
                "outcome_counts": outcomes,
                "event_ids_first_100": ids,
                "sample_events": sample,
            }
            out = OUTPUT / f"batch_{int(batch_id):06d}.json"
            out.write_text(json.dumps(result, indent=2), encoding="utf-8")
            (OUTPUT / "latest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            print("\n" + "=" * 58, flush=True)
            print(f"LIVE KAFKA -> SPARK: BATCH {batch_id}", flush=True)
            print(f"Received {total} Kafka records, {count} valid", flush=True)
            print("Collision types:", types, flush=True)
            print("Injury outcomes:", outcomes, flush=True)
            print("Saved:", out, flush=True)
            print("=" * 58 + "\n", flush=True)
        finally:
            valid.unpersist()
    finally:
        batch.unpersist()


def main():
    spark = (
        SparkSession.builder.appName("COMP644-Live-Kafka-to-Spark")
        .master("local[2]")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    print("Spark version:", spark.version, flush=True)
    print("Kafka broker:", BROKER, "topic:", TOPIC, flush=True)
    print("Waiting for NEW events sent AFTER this query begins...", flush=True)

    incoming = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", BROKER)
        .option("subscribe", TOPIC)
        .option("startingOffsets", "latest")
        .option("failOnDataLoss", "true")
        .load()
    )
    events = incoming.select(
        from_json(col("value").cast("string"), SCHEMA).alias("event")
    ).select("event.*")

    query = (
        events.writeStream
        .queryName("comp644_live_kafka_to_spark")
        .foreachBatch(process_batch)
        .option("checkpointLocation", str(CHECKPOINT))
        .trigger(processingTime="3 seconds")
        .start()
    )
    print("SPARK QUERY ACTIVE: waiting for new Kafka messages", flush=True)
    try:
        query.awaitTermination()
    except KeyboardInterrupt:
        query.stop()
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
