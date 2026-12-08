# Threshold Reference and Limitations

This skill uses deliberately simple adult-screener ranges for educational demonstration:

| Reading | Unit | Screening thresholds used |
|---|---|---|
| Heart rate | bpm | warning above 130 or below 40; critical above 150 |
| SpO2 | percent | warning below 90%; critical below 85% |
| Temperature | degrees Celsius | warning above 39.0 or below 35.0; critical above 40.0 |
| Systolic blood pressure | mmHg | warning above 160 or below 90; critical above 180 |

These values are a conservative, explainable demo configuration. They are not a complete clinical model and should not be presented as diagnostic cutoffs.

For medical-context validation, clinically appropriate references include:

- `American Heart Association, "Understanding Blood Pressure Readings"`
- `American Heart Association, "Target Heart Rates Chart"`
- `World Health Organization, pulse oximetry and oxygen-therapy guidance`
- `CDC/NHS materials for fever and hypothermia guidance`

Population context matters: age, pregnancy, medication, altitude, chronic disease and measurement quality can change interpretation. Do not apply these fixed thresholds to paediatric patients or as an instruction to start or stop treatment.
