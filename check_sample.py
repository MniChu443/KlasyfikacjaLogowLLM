from klasyfikator import classify
from collections import Counter
from pathlib import Path


BASE = Path(__file__).resolve().parent

with open(BASE / "data" / "sample_100.log", encoding="utf-8") as f:
    msgs = [l.split(": ", 1)[-1].strip() for l in f if l.strip()]
counts = Counter(classify(m) for m in msgs)
print(counts)