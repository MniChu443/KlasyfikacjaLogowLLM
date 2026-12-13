import csv
from collections import Counter
from pathlib import Path
from baseline import baseline
from schema import EventType
from typing import get_args

BASE = Path(__file__).resolve().parent
CATEGORIES = get_args(EventType)
FIELDS = ["event_type", "severity", "ip", "username"]

def load(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}

labels = {i: r for i, r in load(BASE / "data" / "labels.csv").items() if r["split"] == "test"}   # tylko test
llm = load(BASE / "data" / "pred_llm_test.csv")
regex = {i: baseline(r["line"]).model_dump() for i, r in labels.items()}

def norm(v):
    return v if v is not None else ""            # None i "" mają być tym samym

def accuracy(pred, field):
    hits = sum(norm(pred[i][field]) == norm(labels[i][field]) for i in labels)
    return hits / len(labels)

def precision_recall(pred, cat):
    tp = sum(1 for i in labels if pred[i]["event_type"] == cat and labels[i]["event_type"] == cat)
    fp = sum(1 for i in labels if pred[i]["event_type"] == cat and labels[i]["event_type"] != cat)
    fn = sum(1 for i in labels if pred[i]["event_type"] != cat and labels[i]["event_type"] == cat)
    p = tp / (tp + fp) if tp + fp else None
    r = tp / (tp + fn) if tp + fn else None
    return p, r

def confusion(pred):
    return Counter((labels[i]["event_type"], pred[i]["event_type"]) for i in labels)

def print_confusion(pred):
    cm = confusion(pred)
    cats = [c for c in CATEGORIES if any(c in pair for pair in cm)]   # tylko kategorie, które wystąpiły
    print(" " * 18 + "".join(f"{c[:8]:>9}" for c in cats))
    for true in cats:
        print(f"{true:<18}" + "".join(f"{cm[(true, p)]:>9}" for p in cats))

PRICE_IN = 0.30      # $ za 1M tokenów wejścia (paid tier, gemini-3.5-flash-lite, AI Studio 2026-12-13)
PRICE_OUT = 2.50    # $ za 1M tokenów wyjścia

def cost_per_1000(pred):
    n = len(pred)
    avg_in = sum(int(r["tokens_in"]) for r in pred.values()) / n
    avg_out = sum(int(r["tokens_out"]) for r in pred.values()) / n
    per_line = avg_in * PRICE_IN + avg_out * PRICE_OUT
    return avg_in, avg_out, per_line / 1000        # ceny są za 1M tokenów: /1e6 * 1000 = /1000

if __name__ == "__main__":
    for name, pred in [("regex", regex), ("llm", llm)]:
        print(f"\n== {name} ==")
        for field in FIELDS:
            print(f"{field}: {accuracy(pred, field):.0%}")
        for cat in CATEGORIES:
            print(cat, precision_recall(pred, cat))
        print_confusion(pred)
    avg_in, avg_out, cost = cost_per_1000(llm)
    print(f"\nśrednio tokenów: in={avg_in:.0f}, out={avg_out:.0f}")
    print(f"koszt LLM na 1000 linii: ${cost:.4f}")