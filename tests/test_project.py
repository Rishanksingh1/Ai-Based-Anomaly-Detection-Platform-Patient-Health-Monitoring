import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import pytest
from common import config
from common.detector import evaluate, rule_reasons, load_model
from common.pipeline import process_record
from common.simulator import PatientSimulator

NORMAL = dict(patient_id=1, heart_rate=75, spo2=98, temperature=36.8, blood_pressure=120)


@pytest.fixture(scope="session")
def model():
    return load_model()


def test_rules_normal():
    assert rule_reasons(75, 98, 36.8, 120) == ([], False)


def test_rules_multiple_reasons():
    reasons, critical = rule_reasons(140, 88, 39.5, 120)
    assert set(reasons) == {"High Heart Rate", "Low Oxygen", "High Temperature"}
    assert critical is False


def test_rules_critical():
    assert rule_reasons(75, 80, 36.8, 120)[1] is True


def test_evaluate_normal_and_critical(model):
    assert evaluate(NORMAL, model)["severity"] == "normal"
    bad = {**NORMAL, "spo2": 82, "heart_rate": 155}
    r = evaluate(bad, model)
    assert r["severity"] == "critical" and r["is_alert"] and "Low Oxygen" in r["reasons"]


def test_invalid_and_missing_readings_are_unscored(model):
    invalid = {**NORMAL, "heart_rate": "invalid"}
    r = evaluate(invalid, model)
    assert r["severity"] == "unscored"
    assert r["is_alert"] is False
    assert r["ml_flag"] is False
    missing = {k: v for k, v in NORMAL.items() if k != "spo2"}
    r = evaluate(missing, model)
    assert r["severity"] == "unscored"


def test_model_detects_most_injected_anomalies(model):
    from sklearn.model_selection import train_test_split
    df = pd.read_csv(config.TRAIN_CSV)
    _, df = train_test_split(
        df, test_size=0.25, stratify=df["is_anomaly"], random_state=42
    )
    pred = model.predict(df[config.FEATURES]) == -1
    recall = pred[df.is_anomaly == 1].mean()
    assert recall > 0.8


def test_pipeline_writes_header_and_rows(tmp_path, model):
    path = tmp_path / "live.csv"
    process_record({**NORMAL, "timestamp": "t"}, model, path)
    process_record({**NORMAL, "timestamp": "t", "heart_rate": 160}, model, path)
    df = pd.read_csv(path)
    assert list(df.columns) == config.LIVE_COLUMNS and len(df) == 2
    assert df["is_alert"].astype(str).tolist() == ["False", "True"]


def test_api_endpoints(tmp_path, monkeypatch, model):
    path = tmp_path / "live.csv"
    monkeypatch.setattr(config, "LIVE_CSV", path)
    from backend.app import app
    c = app.test_client()
    assert c.get("/vitals").get_json() == []          # empty state works
    sim = PatientSimulator(anomaly_rate=0.5, seed=1)
    for _ in range(40):
        process_record(sim.next_reading(), model, path)
    assert len(c.get("/vitals").get_json()) == 1
    assert len(c.get("/vitals/history?limit=10").get_json()) == 10
    assert c.get("/stats").get_json()["total"] == 40
    assert all(a["is_alert"] in (True, "True") for a in c.get("/alerts").get_json())
