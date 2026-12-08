"""Train and evaluate the IsolationForest anomaly model."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import joblib
import pandas as pd
import json
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

from common import config


def train(verbose=True):
    if not config.TRAIN_CSV.exists():
        from data.generate_dataset import generate
        config.DATA_DIR.mkdir(exist_ok=True)
        generate().to_csv(config.TRAIN_CSV, index=False)

    df = pd.read_csv(config.TRAIN_CSV)
    X, y = df[config.FEATURES], df.get("is_anomaly")
    if y is not None:
        X_tr, X_te, _, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
    else:
        X_tr, X_te, y_te = X, None, None

    model = IsolationForest(n_estimators=200, contamination=0.06, random_state=42)
    model.fit(X_tr)

    metrics = None
    if X_te is not None:
        pred = (model.predict(X_te) == -1).astype(int)
        metrics = classification_report(y_te, pred, target_names=["normal", "anomaly"], digits=3, output_dict=True)
        if verbose:
            print("Hold-out evaluation (1 = anomaly):")
            print(classification_report(y_te, pred, target_names=["normal", "anomaly"], digits=3))
    config.MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(model, config.MODEL_PATH)
    metadata = {
        "feature_names": config.FEATURES,
        "model_type": "IsolationForest",
        "contamination": 0.06,
        "training_rows": int(len(X_tr)),
        "holdout_rows": int(len(X_te)) if X_te is not None else 0,
        "synthetic_training_data": True,
        "clinical_status": "educational-screening-only",
        "metrics": metrics,
    }
    (config.MODEL_PATH.parent / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    if verbose:
        print(f"Model saved to {config.MODEL_PATH}")
    return model


if __name__ == "__main__":
    train()
