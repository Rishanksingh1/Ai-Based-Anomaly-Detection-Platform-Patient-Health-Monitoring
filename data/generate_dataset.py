"""Generate a labelled synthetic training dataset (data/patient_data.csv)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from common import config


def generate(n=4000, anomaly_rate=0.06, seed=42):
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "heart_rate": rng.normal(76, 9, n),
        "spo2": np.clip(rng.normal(97.3, 1.1, n), 80, 100),
        "temperature": rng.normal(36.8, 0.28, n),
        "blood_pressure": rng.normal(120, 10, n),
    })
    df["is_anomaly"] = 0
    idx = rng.choice(n, int(n * anomaly_rate), replace=False)
    for i in idx:
        kind = rng.integers(0, 5)
        if kind == 0: df.loc[i, "heart_rate"] = rng.uniform(135, 170)
        elif kind == 1: df.loc[i, "spo2"] = rng.uniform(78, 89)
        elif kind == 2: df.loc[i, "temperature"] = rng.uniform(39.1, 40.8)
        elif kind == 3: df.loc[i, "blood_pressure"] = rng.uniform(165, 200)
        else:
            df.loc[i, ["heart_rate", "spo2", "temperature"]] = [rng.uniform(125, 150), rng.uniform(86, 91), rng.uniform(38.5, 39.8)]
        df.loc[i, "is_anomaly"] = 1
    df["heart_rate"] = df["heart_rate"].round().astype(int)
    df["spo2"] = df["spo2"].round().astype(int)
    df["temperature"] = df["temperature"].round(2)
    df["blood_pressure"] = df["blood_pressure"].round().astype(int)
    return df


if __name__ == "__main__":
    config.DATA_DIR.mkdir(exist_ok=True)
    df = generate()
    df.to_csv(config.TRAIN_CSV, index=False)
    print(f"Wrote {len(df)} rows to {config.TRAIN_CSV} ({int(df.is_anomaly.sum())} anomalies)")
