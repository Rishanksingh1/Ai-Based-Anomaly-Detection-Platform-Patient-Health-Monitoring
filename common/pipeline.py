"""Shared processing: evaluate a reading and append it to the live CSV."""
import csv
from common import config
from common.detector import evaluate


def process_record(vitals, model=None, path=None):
    path = path or config.LIVE_CSV
    if not isinstance(vitals, dict):
        raise ValueError("vitals must be a dictionary")
    if "patient_id" not in vitals:
        raise ValueError("patient_id is required")
    result = evaluate(vitals, model)
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(config.LIVE_COLUMNS)
        w.writerow([vitals.get("timestamp", ""), vitals["patient_id"],
                    *[vitals.get(k, "") for k in config.FEATURES],
                    result["is_alert"], result["severity"],
                    "; ".join(result["reasons"]), result["ml_flag"]])
    return result
