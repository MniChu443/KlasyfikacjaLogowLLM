import csv
from pathlib import Path
from klasyfikator import LABELS

BASE = Path(__file__).resolve().parent
EVENT_TYPES = set(LABELS) | {"other"}
SEVERITIES = {"info", "low", "medium", "high"}

errors = []
with open(BASE / "data" / "labels.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        rid = row["id"]
        if None in row or None in row.values():
            errors.append(f"{rid}: zła liczba kolumn")
            continue
        if not row["event_type"]:
            continue              # wiersz jeszcze nieoznaczony
        if row["event_type"] not in EVENT_TYPES:
            errors.append(f"{rid}: nieznany event_type {row['event_type']!r}")
        if row["severity"] not in SEVERITIES:
            errors.append(f"{rid}: nieznane severity {row['severity']!r}")
        for col in ("ip", "username"):
            if row[col] and row[col] not in row["line"]:
                errors.append(f"{rid}: {col} {row[col]!r} nie występuje w linii")

for e in errors:
    print(e)
print(f"{len(errors)} błędów" if errors else "OK")