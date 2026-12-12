"""Accept NEW collision events by HTTP and publish each event to Kafka.

This is a live HTTP-to-Kafka event producer, not a CHP live-data connector.
POST /collision with a JSON object to publish a new event.
"""
import json
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

from confluent_kafka import Producer

BROKER = os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPIC = os.environ.get("KAFKA_TOPIC", "comp644-live-collisions")
HOST = os.environ.get("INGEST_HOST", "127.0.0.1")
PORT = int(os.environ.get("INGEST_PORT", "8765"))

producer = Producer({"bootstrap.servers": BROKER, "client.id": "comp644-live-http-ingest"})


def prepare_event(raw):
    """Validate request and stamp when the new event was received."""
    if not isinstance(raw, dict):
        raise ValueError("Request must be a JSON object.")
    collision_type = raw.get("collision_type")
    if not isinstance(collision_type, str) or not collision_type.strip():
        raise ValueError("collision_type is required and must be text.")

    def count_or_none(name):
        value = raw.get(name)
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be a nonnegative integer or null.")
        return value

    for name in ("weather", "lighting", "road_condition"):
        value = raw.get(name)
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{name} must be text or null.")

    source = raw.get("source", "manual_entry")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("source must be a nonempty string.")

    return {
        "event_id": str(uuid4()),
        "received_at": datetime.now(timezone.utc).isoformat(),
        "collision_type": collision_type.strip(),
        "weather": raw.get("weather"),
        "lighting": raw.get("lighting"),
        "road_condition": raw.get("road_condition"),
        "number_injured": count_or_none("number_injured"),
        "number_killed": count_or_none("number_killed"),
        "source": source.strip(),
    }


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, obj):
        payload = json.dumps(obj, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/health":
            self.respond(200, {"http_server": "running", "kafka_broker_configured": BROKER})
        else:
            self.respond(404, {"error": "Use POST /collision"})

    def do_POST(self):
        if self.path != "/collision":
            return self.respond(404, {"error": "Use POST /collision"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 65536:
                return self.respond(400, {"error": "JSON body must be 1-65536 bytes"})
            raw = json.loads(self.rfile.read(length).decode("utf-8"))
            event = prepare_event(raw)
            delivery = {"error": "No Kafka acknowledgement was received."}

            def callback(err, msg):
                if err is None:
                    delivery["error"] = None
                    delivery["partition"] = msg.partition()
                    delivery["offset"] = msg.offset()
                else:
                    delivery["error"] = str(err)

            producer.produce(
                TOPIC,
                key=event["event_id"].encode("utf-8"),
                value=json.dumps(event).encode("utf-8"),
                on_delivery=callback,
            )
            remaining = producer.flush(10)
            if remaining or delivery["error"] is not None:
                return self.respond(503, {"error": "Kafka did not confirm delivery", "detail": delivery["error"]})

            print(f"KAFKA ACK: event_id={event['event_id']} offset={delivery['offset']}", flush=True)
            self.respond(201, {
                "status": "delivered_to_kafka",
                "topic": TOPIC,
                "event_id": event["event_id"],
                "partition": delivery["partition"],
                "offset": delivery["offset"],
            })
        except (ValueError, UnicodeError, json.JSONDecodeError) as exc:
            self.respond(400, {"error": str(exc)})
        except Exception as exc:
            print("ERROR:", exc, flush=True)
            self.respond(503, {"error": "Could not publish event to Kafka", "detail": str(exc)})


if __name__ == "__main__":
    print("LIVE HTTP -> KAFKA PRODUCER", flush=True)
    print(f"Listening at http://{HOST}:{PORT}/collision", flush=True)
    print(f"Kafka broker {BROKER}; topic {TOPIC}", flush=True)
    print("Only POSTed NEW events are published. This is not a live CHP feed.", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
