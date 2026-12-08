"""Kafka producer: streams simulated patient vitals."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kafka import KafkaProducer
from common import config
from common.simulator import PatientSimulator


def main(interval=2.0):
    producer = KafkaProducer(
        bootstrap_servers=config.KAFKA_BOOTSTRAP,
        value_serializer=lambda x: json.dumps(x).encode("utf-8"),
    )
    sim = PatientSimulator()
    print(f"Producing to '{config.KAFKA_TOPIC}' on {config.KAFKA_BOOTSTRAP} (Ctrl+C to stop)")
    try:
        while True:
            data = sim.next_reading()
            future = producer.send(config.KAFKA_TOPIC, data)
            future.add_callback(
                lambda metadata: print(f"Delivered to {metadata.topic}:{metadata.partition}")
            )
            future.add_errback(
                lambda error: print(f"Kafka delivery failed: {error}")
            )
            print("Sent:", data)
            time.sleep(interval)
    except KeyboardInterrupt:
        producer.flush()
        print("Stopped.")
    finally:
        producer.close()


if __name__ == "__main__":
    main()
