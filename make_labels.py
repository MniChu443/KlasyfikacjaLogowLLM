import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent
out = BASE / "data" / "labels.csv"

if out.exists():
    raise SystemExit(f"{out} już istnieje, nie nadpisuję ręcznych etykiet")

with open(BASE / "data" / "sample_100.log", encoding="utf-8") as f:
    lines = [l.strip() for l in f if l.strip()]

with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "line", "split", "event_type", "severity", "ip", "username","notes"])                    # nagłówek: nazwy kolumn
    for i, line in enumerate(lines):
        split = "dev" if i < 20 else "test"
        w.writerow([i, line, split, "", "", "", "",""]) # wiersz: id, linia, split, event_type, severity, ip, username, notes   