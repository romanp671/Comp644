"""Inspect Spark micro-batch output. This is not a substitute for running Kafka."""
import json
from pathlib import Path

folder = Path(__file__).resolve().parent / "live_results"
batches = sorted(folder.glob("batch_*.json"))
if not batches:
    print("NO SPARK BATCHES YET. Start Kafka, Spark consumer, then send an event.")
    raise SystemExit(1)

count = 0
for path in batches:
    record = json.loads(path.read_text(encoding="utf-8"))
    count += record["valid_records"]
    print(f"{path.name}: Kafka records={record['kafka_records']}, valid={record['valid_records']}")
    print("  event IDs:", record.get("event_ids_first_100", []))
print(f"SPARK PROCESSED {count} valid events in {len(batches)} saved batch(es).")
