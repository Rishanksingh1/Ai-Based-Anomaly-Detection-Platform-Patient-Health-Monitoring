#!/usr/bin/env python3
"""Standalone vitals screening: explainable rules plus optional IsolationForest."""
import argparse
import math
import sys
from pathlib import Path

import pandas as pd

ALIASES = {
    "heart_rate": ["heart_rate", "hr", "pulse", "heartrate", "bpm"],
    "spo2": ["spo2", "oxygen", "o2", "oxygen_saturation", "sao2"],
    "temperature": ["temperature", "temp", "body_temp"],
    "blood_pressure": ["blood_pressure", "bp", "systolic", "sbp", "systolic_bp"],
    "patient_id": ["patient_id", "patient", "id", "pid"],
}
RULES = {
    "heart_rate": dict(high=130, low=40, crit_high=150),
    "spo2": dict(low=90, crit_low=85),
    "temperature": dict(high=39.0, low=35.0, crit_high=40.0),
    "blood_pressure": dict(high=160, low=90, crit_high=180),
}
VALID_RANGES = {
    "heart_rate": (20, 300),
    "spo2": (30, 100),
    "temperature": (25.0, 45.0),
    "blood_pressure": (30, 300),
}


def find_columns(df):
    low = {str(c).lower().strip().replace(" ", "_").replace("-", "_"): c for c in df.columns}
    found = {}
    for key, names in ALIASES.items():
        for name in names:
            if name in low:
                found[key] = low[name]
                break
    return found


def load_input(path):
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix == ".json":
        frame = pd.read_json(path)
        if isinstance(frame, dict):
            return pd.DataFrame(frame)
        return frame
    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(path)
    raise ValueError("Unsupported input format. Use CSV, JSON, XLSX or XLS.")


def rules(row):
    reasons, crit = [], False
    hr, sp, temp, bp = (
        row.get("heart_rate"), row.get("spo2"),
        row.get("temperature"), row.get("blood_pressure"),
    )
    if pd.notna(hr):
        if hr > RULES["heart_rate"]["high"]:
            reasons.append("High Heart Rate")
            crit |= hr > RULES["heart_rate"]["crit_high"]
        elif hr < RULES["heart_rate"]["low"]:
            reasons.append("Low Heart Rate")
            crit = True
    if pd.notna(sp) and sp < RULES["spo2"]["low"]:
        reasons.append("Low Oxygen")
        crit |= sp < RULES["spo2"]["crit_low"]
    if pd.notna(temp):
        if temp > RULES["temperature"]["high"]:
            reasons.append("High Temperature")
            crit |= temp > RULES["temperature"]["crit_high"]
        elif temp < RULES["temperature"]["low"]:
            reasons.append("Low Temperature")
    if pd.notna(bp):
        if bp > RULES["blood_pressure"]["high"]:
            reasons.append("High Blood Pressure")
            crit |= bp > RULES["blood_pressure"]["crit_high"]
        elif bp < RULES["blood_pressure"]["low"]:
            reasons.append("Low Blood Pressure")
    return reasons, crit


def validate_numeric_values(df):
    missing_columns = []
    for feature in ("heart_rate", "spo2", "temperature"):
        if feature not in df:
            missing_columns.append(feature)
    if missing_columns:
        raise ValueError("Missing required columns: " + ", ".join(missing_columns))

    status = pd.Series("valid", index=df.index)
    for feature in ("heart_rate", "spo2", "temperature", "blood_pressure"):
        if feature not in df:
            continue
        numeric = pd.to_numeric(df[feature], errors="coerce")
        low, high = VALID_RANGES[feature]
        invalid = numeric.isna() | ~numeric.map(math.isfinite) | numeric.lt(low) | numeric.gt(high)
        df[feature] = numeric.where(~invalid)
        status.loc[invalid] = "invalid"
    return df, status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input")
    parser.add_argument("--out", default="report.md")
    parser.add_argument("--flagged", default="flagged.csv")
    parser.add_argument("--contamination", type=float, default=0.05)
    args = parser.parse_args()

    if not 0.001 <= args.contamination < 0.5:
        parser.error("--contamination must be at least 0.001 and less than 0.5")

    try:
        raw = load_input(args.input)
    except Exception as exc:
        parser.error(str(exc))
    if raw.empty:
        parser.error("Input file is empty")

    columns = find_columns(raw)
    df = pd.DataFrame()
    df["patient_id"] = raw[columns["patient_id"]] if "patient_id" in columns else "n/a"
    for feature in ("heart_rate", "spo2", "temperature", "blood_pressure"):
        if feature in columns:
            df[feature] = raw[columns[feature]]

    try:
        df, status = validate_numeric_values(df)
    except ValueError as exc:
        parser.error(str(exc))

    features = [c for c in ("heart_rate", "spo2", "temperature", "blood_pressure") if c in df]
    ml = pd.Series(False, index=df.index)
    clean = df[features].dropna()
    ml_error = ""
    if len(clean) >= 30:
        try:
            from sklearn.ensemble import IsolationForest
            model = IsolationForest(
                n_estimators=200,
                contamination=args.contamination,
                random_state=42,
            ).fit(clean)
            ml.loc[clean.index] = model.predict(clean) == -1
        except Exception as exc:
            ml_error = f"ML scoring unavailable: {exc}"
    elif len(clean) > 0:
        ml_error = "Fewer than 30 complete rows; ML scoring was skipped."

    severities, reasons_out = [], []
    for index, row in df.iterrows():
        reasons, critical = rules(row)
        if status.loc[index] == "invalid":
            severity = "unscored"
            invalid_names = [
                feature for feature in features
                if pd.isna(row[feature]) and feature in row
            ]
            reasons = ["Invalid or out-of-range values: " + ", ".join(invalid_names)]
        elif row[features].isna().any():
            severity = "unscored"
            missing_names = [feature for feature in features if pd.isna(row[feature])]
            reasons = ["Missing values: " + ", ".join(missing_names)]
        elif critical:
            severity = "critical"
        elif reasons:
            severity = "warning"
        elif ml.loc[index]:
            severity = "watch"
            reasons = ["Unusual combination of vitals (ML)"]
        else:
            severity = "normal"
        severities.append(severity)
        reasons_out.append("; ".join(reasons))

    df["severity"], df["reasons"], df["ml_flag"] = severities, reasons_out, ml
    df["scoring_status"] = status
    flagged = df[df["severity"].isin(("critical", "warning", "watch"))]
    unscored = df[df["severity"] == "unscored"]
    flagged.to_csv(args.flagged, index=False)

    counts = df["severity"].value_counts()
    lines = [
        "# Vitals Anomaly Report", "",
        "> Educational screening only - not a diagnosis or medical advice. Have a clinician review every alert.",
        "> The unscored, invalid and missing readings below are not classified as normal.",
        "",
        f"- Rows analysed: **{len(df)}**",
        f"- Flagged: **{len(flagged)}**",
        f"- Unscored: **{len(unscored)}**",
    ]
    for severity in ("critical", "warning", "watch", "normal", "unscored"):
        lines.append(f"- {severity}: **{int(counts.get(severity, 0))}**")
    if ml_error:
        lines.extend(["", f"- Model note: {ml_error}"])
    lines.extend(["", "## Flagged readings", ""])
    if flagged.empty:
        lines.append("No readings flagged by the screening rules or ML model.")
    else:
        order = {"critical": 0, "warning": 1, "watch": 2}
        table = flagged.assign(_order=flagged["severity"].map(order)).sort_values("_order").drop(columns="_order")
        lines.append("| row | patient | " + " | ".join(features) + " | severity | reasons |")
        lines.append("|" + "---|" * (len(features) + 4))
        for index, row in table.iterrows():
            lines.append(
                f"| {index} | {row.patient_id} | "
                + " | ".join(str(row[c]) for c in features)
                + f" | {row.severity} | {row.reasons} |"
            )

    if not unscored.empty:
        lines.extend(["", "## Unscored readings", "",
                      "These rows contain missing or invalid data and were not classified as normal.", ""])
        for index, row in unscored.iterrows():
            lines.append(f"- Row {index}, patient {row.patient_id}: {row.reasons}")

    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Analysed {len(df)} rows, flagged {len(flagged)}, unscored {len(unscored)} -> {args.out}, {args.flagged}")


if __name__ == "__main__":
    main()
