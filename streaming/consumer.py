"""Kafka consumer: runs hybrid anomaly detection, saves results, sends critical alerts."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kafka import KafkaConsumer
from alerts.email_alert import send_alert
from common import config
from common.detector import load_model
from common.pipeline import process_record

EMAIL_COOLDOWN_S = 300


def main():
    model = load_model()
    def safe_deserialize(payload):
        try:
            return json.loads(payload.decode("utf-8"))
        except (AttributeError, UnicodeDecodeError, json.JSONDecodeError):
            return None
    consumer = KafkaConsumer(
        config.KAFKA_TOPIC,
        bootstrap_servers=config.KAFKA_BOOTSTRAP,
        value_deserializer=safe_deserialize,
        auto_offset_reset="latest",
    )
    last_email = {}
    print(f"Listening on '{config.KAFKA_TOPIC}' ... (Ctrl+C to stop)")
    try:
        for message in consumer:
            data = message.value
            if not isinstance(data, dict):
                print("Skipped malformed Kafka message: expected an object")
                continue
            required = {"patient_id", *config.FEATURES}
            missing = sorted(required.difference(data))
            if missing:
                print(f"Skipped malformed Kafka message: missing {', '.join(missing)}")
                continue
            result = process_record(data, model)
            pid = data["patient_id"]
            print("Received:", data)
            if result["severity"] != "normal":
                print(f"⚠ {result['severity'].upper()} Patient {pid}")
                print("  Reasons:", result["reasons"])
                if result["severity"] == "critical" and time.time() - last_email.get(pid, 0) > EMAIL_COOLDOWN_S:
                    if send_alert(pid, data, result):
                        last_email[pid] = time.time()
            print("-" * 40)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
