"""Flask REST API serving data written by the consumer."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
from flask import Flask, jsonify, request
from common import config

app = Flask(__name__)


def _load():
    try:
        if not config.LIVE_CSV.exists() or config.LIVE_CSV.stat().st_size == 0:
            return pd.DataFrame(columns=config.LIVE_COLUMNS)
        return pd.read_csv(config.LIVE_CSV).fillna({"reasons": ""})
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame(columns=config.LIVE_COLUMNS)


def _records(df):
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


@app.route("/")
def home():
    return "Patient Monitoring API Running"


@app.route("/health")
def health():
    df = _load()
    return jsonify(status="ok", records=len(df), data_ready=config.LIVE_CSV.exists())


@app.route("/vitals")
def latest():
    df = _load()
    return jsonify(_records(df.tail(1)) if not df.empty else [])


@app.route("/vitals/history")
def history():
    df = _load()
    pid = request.args.get("patient_id")
    if pid is not None:
        try:
            pid = int(pid)
        except (TypeError, ValueError):
            return jsonify(error="patient_id must be an integer"), 400
    if pid is not None:
        df = df[df["patient_id"] == pid]
    limit_arg = request.args.get("limit", "200")
    try:
        limit = int(limit_arg)
    except (TypeError, ValueError):
        return jsonify(error="limit must be an integer"), 400
    if limit < 1 or limit > 5000:
        return jsonify(error="limit must be between 1 and 5000"), 400
    return jsonify(_records(df.tail(limit)))


@app.route("/alerts")
def alerts():
    df = _load()
    df = df[df["is_alert"].astype(str) == "True"]
    limit_arg = request.args.get("limit", "50")
    try:
        limit = int(limit_arg)
    except (TypeError, ValueError):
        return jsonify(error="limit must be an integer"), 400
    if limit < 1 or limit > 1000:
        return jsonify(error="limit must be between 1 and 1000"), 400
    return jsonify(_records(df.tail(limit)))


@app.route("/stats")
def stats():
    df = _load()
    if df.empty:
        return jsonify(total=0, alerts=0, by_severity={}, by_patient={})
    al = df[df["is_alert"].astype(str) == "True"]
    return jsonify(
        total=len(df), alerts=len(al),
        by_severity=al["severity"].value_counts().to_dict(),
        by_patient={str(k): int(v) for k, v in al["patient_id"].value_counts().items()},
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
