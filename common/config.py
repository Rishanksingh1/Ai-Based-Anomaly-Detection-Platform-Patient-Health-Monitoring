"""Central configuration. Override Kafka settings with environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
TRAIN_CSV = DATA_DIR / "patient_data.csv"   # labelled synthetic training set
LIVE_CSV = DATA_DIR / "live_data.csv"       # written by the consumer, read by API/dashboard
MODEL_PATH = ROOT / "model" / "anomaly_model.pkl"

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "patient-vitals")
API_URL = os.getenv("API_URL", "http://localhost:5000")

FEATURES = ["heart_rate", "spo2", "temperature", "blood_pressure"]
LIVE_COLUMNS = ["timestamp", "patient_id", *FEATURES,
                "is_alert", "severity", "reasons", "ml_flag"]

# Educational adult-screener thresholds. See skill/references/threshold_sources.md.
# heart_rate: bpm | spo2: % | temperature: deg C | blood_pressure: systolic mmHg
RULES = {
    "heart_rate": {"high": 130, "low": 40, "critical_high": 150},
    "spo2": {"low": 90, "critical_low": 85},
    "temperature": {"high": 39.0, "low": 35.0, "critical_high": 40.0},
    "blood_pressure": {"high": 160, "low": 90, "critical_high": 180},
}
