"""Generate live data WITHOUT Kafka (handy for trying the API and dashboard).

    python scripts/offline_demo.py --n 300 --delay 0
"""
import argparse
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from common import config
from common.detector import load_model
from common.pipeline import process_record
from common.simulator import PatientSimulator

p = argparse.ArgumentParser()
p.add_argument("--n", type=int, default=300)
p.add_argument("--delay", type=float, default=0.0, help="seconds between readings")
p.add_argument("--fresh", action="store_true", help="delete existing live_data.csv first")
a = p.parse_args()

if a.fresh and config.LIVE_CSV.exists():
    config.LIVE_CSV.unlink()
model, sim, alerts = load_model(), PatientSimulator(), 0
for _ in range(a.n):
    r = process_record(sim.next_reading(), model)
    alerts += r["is_alert"]
    time.sleep(a.delay)
print(f"Wrote {a.n} readings ({alerts} alerts) to {config.LIVE_CSV}")
