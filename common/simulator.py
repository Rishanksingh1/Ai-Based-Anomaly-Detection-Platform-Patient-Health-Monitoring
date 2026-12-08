"""Realistic synthetic vitals generator (per-patient baselines + occasional events)."""
import random
from datetime import datetime, timezone

PATIENT_IDS = [1, 2, 3, 4, 5]


class PatientSimulator:
    def __init__(self, anomaly_rate=0.06, seed=None):
        self.rng = random.Random(seed)
        self.anomaly_rate = anomaly_rate
        self.baseline = {
            pid: {
                "heart_rate": self.rng.uniform(62, 88),
                "spo2": self.rng.uniform(96, 99),
                "temperature": self.rng.uniform(36.5, 37.1),
                "blood_pressure": self.rng.uniform(108, 130),
            }
            for pid in PATIENT_IDS
        }

    def next_reading(self):
        pid = self.rng.choice(PATIENT_IDS)
        b = self.baseline[pid]
        hr = self.rng.gauss(b["heart_rate"], 5)
        spo2 = self.rng.gauss(b["spo2"], 0.8)
        temp = self.rng.gauss(b["temperature"], 0.15)
        bp = self.rng.gauss(b["blood_pressure"], 6)
        if self.rng.random() < self.anomaly_rate:
            event = self.rng.choice(["tachycardia", "hypoxia", "fever", "hypertension", "sepsis_like"])
            if event == "tachycardia":
                hr = self.rng.uniform(135, 165)
            elif event == "hypoxia":
                spo2 = self.rng.uniform(80, 89)
            elif event == "fever":
                temp = self.rng.uniform(39.1, 40.6)
            elif event == "hypertension":
                bp = self.rng.uniform(165, 195)
            else:  # combined deterioration
                hr, spo2, temp = self.rng.uniform(125, 150), self.rng.uniform(86, 91), self.rng.uniform(38.6, 39.8)
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "patient_id": pid,
            "heart_rate": int(round(hr)),
            "spo2": int(max(70, min(100, round(spo2)))),
            "temperature": round(temp, 2),
            "blood_pressure": int(round(bp)),
        }
