from collections import defaultdict
from pathlib import Path
from klasyfikator import classify
import random


BASE = Path(__file__).resolve().parent

with open(BASE / "data" / "OpenSSH_2k.log", encoding="utf-8") as f:
    lines = [l.strip() for l in f if l.strip()]

groups = defaultdict(list)
for line in lines:
    msg = line.split(": ", 1)[-1]         # wiadomość, tak jak w check_sample.py
    groups[classify(msg)].append(line)

for label, items in groups.items():
    print(label, len(items))

MIN = 5
SIZE = 100
random.seed(42)

sample = []
for label, items in groups.items():
    k = min(MIN, len(items))
    sample.extend(random.sample(items, k))

chosen = set(sample)
rest = [l for l in lines if l not in chosen]
sample.extend(random.sample(rest, SIZE - len(sample)))
random.shuffle(sample)

with open(BASE / "data" / "sample_100.log", "w", encoding="utf-8") as f:
    f.write("\n".join(sample) + "\n")