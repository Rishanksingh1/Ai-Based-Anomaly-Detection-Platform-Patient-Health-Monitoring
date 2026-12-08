---
name: vitals-anomaly-detector
description: Screens CSV, JSON or Excel patient-vitals files for abnormal adult readings using explainable ranges plus optional IsolationForest scoring, and produces a Markdown report that distinguishes flagged readings from missing or invalid data. Use for educational anomaly screening. Not a medical device or diagnosis tool.
---

# Vitals Anomaly Detector

## When to use
The user gives you a CSV/spreadsheet of vital signs and wants abnormal readings found and explained.

## Steps
1. Locate the CSV, JSON or Excel (`.xlsx`/`.xls`) file. It needs heart rate, SpO2 and temperature columns and may include systolic blood pressure and a patient ID. Common names are auto-detected (`hr`, `pulse`, `oxygen`, `temp`, `bp`, `systolic`, ...).
2. Install the skill dependencies from its folder:
   ```bash
   pip install -r requirements.txt
   ```
3. Run:
   ```bash
   python scripts/detect.py <input.csv|input.json|input.xlsx> --out report.md --flagged flagged.csv
   ```
4. Read `report.md` and summarise for the user: number of rows, number of alerts, the critical ones first, and the reason for each.
5. Always include the safety note below in your answer.

## Safety rules (always follow)
- This is a **screening/education tool, not medical advice or a medical device**. Never tell the user a patient is "fine" or give a diagnosis or treatment.
- Recommend that flagged readings be reviewed by a qualified clinician.
- Do not process real identifiable patient data unless the user confirms they are authorised to do so; suggest de-identifying it first.
- Thresholds are approximate adult screening ranges, not medical standards or diagnosis criteria. Paediatric or special populations need different limits. Read `references/threshold_sources.md` before changing or interpreting thresholds.
- Missing, invalid or out-of-range readings are reported as `unscored`, never as normal.

## Output
- `report.md`: summary table + every flagged row with reasons and severity (critical / warning / watch).
- `flagged.csv`: the flagged rows only.

See `examples/sample_vitals.csv` for the expected format.
