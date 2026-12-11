from collections import defaultdict
from pathlib import Path
from klasyfikator import classify

BASE = Path(__file__).resolve().parent

with open(BASE / "OpenSSH_2k.log", encoding="utf-8") as f:
    lines = [l.strip() for l in f if l.strip()]

groups = defaultdict(list)
for line in lines:
    msg = line.split(": ", 1)[-1]         # wiadomość, tak jak w check_sample.py
    groups[classify(line)].append(line)

for label, items in groups.items():
    print(label, len(items))