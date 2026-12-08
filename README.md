# AI-Based Anomaly Detection in Patient Health Monitoring

A real-time patient-vitals monitoring pipeline: **Kafka** streams vitals, a **hybrid detector** (explainable clinical rules + scikit-learn **IsolationForest**) flags abnormal readings, a **Flask** API serves the results and a **Streamlit** dashboard visualises them.

> ⚠️ **Educational demo using synthetic data. Not a medical device and not for clinical use.**

## Architecture

```
PatientSimulator → Kafka Producer → topic "patient-vitals" → Kafka Consumer
                                                              │  rules + IsolationForest
                                                              ▼
                                                   data/live_data.csv ──► Flask API ──► Streamlit dashboard
                                                              │
                                                              └─► optional e-mail alert (critical only)
```

## Project structure

```
common/       config, simulator, detector (rules + ML), shared pipeline
streaming/    producer.py, consumer.py            (Kafka)
ml/           train_model.py                      (train + evaluate model)
data/         generate_dataset.py, patient_data.csv (labelled synthetic training set)
backend/      app.py                              (Flask REST API)
dashboard/    dashboard.py                        (Streamlit UI)
alerts/       email_alert.py                      (optional SMTP alerts)
scripts/      offline_demo.py                     (run everything without Kafka)
tests/        pytest suite
skill/        vitals-anomaly-detector/            (AI-agent skill package, see below)
docker-compose.yml                                (local Kafka)
```

## Quick start (no Kafka needed)

```bash
pip install -r requirements.txt
python ml/train_model.py                 # trains + prints hold-out metrics
python scripts/offline_demo.py --n 300   # creates data/live_data.csv
python backend/app.py                    # terminal 1 → http://127.0.0.1:5000
streamlit run dashboard/dashboard.py     # terminal 2 → http://localhost:8501
```

## Full real-time pipeline with Kafka

```bash
docker compose up -d                     # starts Kafka on localhost:9092
python streaming/consumer.py             # terminal 1
python streaming/producer.py             # terminal 2
python backend/app.py                    # terminal 3
streamlit run dashboard/dashboard.py     # terminal 4
```
(Windows without Docker: start a local Kafka and set `KAFKA_BOOTSTRAP` if it isn't `localhost:9092`.)

## How detection works

| Layer | What it does | Severity |
|---|---|---|
| Clinical rules | HR > 130 or < 40, SpO₂ < 90, Temp > 39 or < 35, systolic BP > 160 or < 90 | warning / critical (HR > 150, SpO₂ < 85, Temp > 40, BP > 180) |
| IsolationForest | Catches unusual *combinations* of vitals the rules miss | watch |

Every alert lists human-readable reasons, e.g. `High Heart Rate; Low Oxygen`.

**Model quality:** on the held-out split of the synthetic dataset the model reaches ~0.98 precision/recall for anomalies (run `python ml/train_model.py`). These numbers come from synthetic data and **do not** imply real-world clinical accuracy; validate on real, ethically-approved data before drawing conclusions.

## API

| Endpoint | Description |
|---|---|
| `GET /health` | status + record count |
| `GET /vitals` | latest reading |
| `GET /vitals/history?patient_id=2&limit=200` | recent readings |
| `GET /alerts?limit=50` | recent alerts |
| `GET /stats` | totals by severity and patient |

## E-mail alerts (optional)

Set environment variables (never commit credentials):

```bash
export SMTP_USER=you@gmail.com SMTP_PASSWORD=<gmail-app-password> ALERT_TO=doctor@example.com
```
Critical alerts are e-mailed with a 5-minute per-patient cool-down.

## Tests

```bash
python -m pytest -q
```

## AI-agent skill

`skill/vitals-anomaly-detector/` is a standalone, installable AI-agent skill for CSV, JSON and Excel input. It includes threshold references and limitations, marks invalid/missing readings as unscored, and generates a Markdown report plus flagged CSV.

## Future improvements

- Validate on real, de-identified clinical datasets (e.g. MIMIC) with proper evaluation
- Per-patient adaptive baselines and time-series models (LSTM / autoencoder)
- Authentication and encryption for real deployments
- Cloud deployment and mobile alerts

## Author

Rishank Singh
