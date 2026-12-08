"""Hybrid detector: explainable clinical rules + IsolationForest (ML)."""
import joblib
import numpy as np
import pandas as pd
import math

from common import config

_MODEL = None


def validate_vitals(vitals):
    """Validate and normalize one reading. Returns (values, missing, invalid)."""
    values = {}
    missing = []
    invalid = []
    for feature in config.FEATURES:
        raw = vitals.get(feature)
        if raw is None or (isinstance(raw, str) and not raw.strip()):
            missing.append(feature)
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            invalid.append(feature)
            continue
        if not math.isfinite(value):
            invalid.append(feature)
        else:
            values[feature] = value

    patient_id = vitals.get("patient_id")
    if patient_id is None or (isinstance(patient_id, str) and not patient_id.strip()):
        missing.append("patient_id")

    ranges = {
        "heart_rate": (20, 300),
        "spo2": (30, 100),
        "temperature": (25.0, 45.0),
        "blood_pressure": (30, 300),
    }
    for feature, value in list(values.items()):
        low, high = ranges[feature]
        if value < low or value > high:
            invalid.append(feature)
            values.pop(feature)
    return values, sorted(set(missing)), sorted(set(invalid))


def rule_reasons(hr, spo2, temp, bp):
    """Return (reasons, is_critical) from threshold rules."""
    r = config.RULES
    reasons, critical = [], False
    if hr > r["heart_rate"]["high"]:
        reasons.append("High Heart Rate")
        critical |= hr > r["heart_rate"]["critical_high"]
    elif hr < r["heart_rate"]["low"]:
        reasons.append("Low Heart Rate"); critical = True
    if spo2 < r["spo2"]["low"]:
        reasons.append("Low Oxygen")
        critical |= spo2 < r["spo2"]["critical_low"]
    if temp > r["temperature"]["high"]:
        reasons.append("High Temperature")
        critical |= temp > r["temperature"]["critical_high"]
    elif temp < r["temperature"]["low"]:
        reasons.append("Low Temperature")
    if bp > r["blood_pressure"]["high"]:
        reasons.append("High Blood Pressure")
        critical |= bp > r["blood_pressure"]["critical_high"]
    elif bp < r["blood_pressure"]["low"]:
        reasons.append("Low Blood Pressure")
    return reasons, critical


def load_model(force_retrain=False):
    """Load the saved model; train one automatically if missing or incompatible."""
    global _MODEL
    if _MODEL is not None and not force_retrain:
        return _MODEL
    if not force_retrain and config.MODEL_PATH.exists():
        try:
            model = joblib.load(config.MODEL_PATH)
            feature_names = getattr(model, "feature_names_in_", None)
            if feature_names is None or list(feature_names) == config.FEATURES:
                _MODEL = model
                return _MODEL
        except Exception:
            pass  # e.g. different scikit-learn version -> retrain below
    from ml.train_model import train
    _MODEL = train(verbose=False)
    return _MODEL


def ml_flag(vitals, model=None):
    model = model or load_model()
    row = pd.DataFrame([[vitals[f] for f in config.FEATURES]], columns=config.FEATURES)
    return bool(model.predict(row)[0] == -1)


def evaluate(vitals, model=None, use_ml=True):
    """Evaluate one reading -> dict(is_alert, severity, reasons, ml_flag)."""
    values, missing, invalid = validate_vitals(vitals)
    if missing or invalid:
        reasons = []
        if missing:
            reasons.append("Missing: " + ", ".join(missing))
        if invalid:
            reasons.append("Invalid/out-of-range: " + ", ".join(invalid))
        return {
            "is_alert": False,
            "severity": "unscored",
            "reasons": reasons,
            "ml_flag": False,
            "missing": missing,
            "invalid": invalid,
        }
    vitals = {**vitals, **values}
    reasons, critical = rule_reasons(vitals["heart_rate"], vitals["spo2"],
                                     vitals["temperature"], vitals["blood_pressure"])
    rule_hit = bool(reasons)
    flagged = ml_flag(vitals, model) if use_ml else False
    if critical:
        severity = "critical"
    elif rule_hit:
        severity = "warning"
    elif flagged:
        severity = "watch"
        reasons = ["Unusual combination of vitals (ML)"]
    else:
        severity = "normal"
    return {"is_alert": severity != "normal", "severity": severity,
            "reasons": reasons, "ml_flag": flagged}
