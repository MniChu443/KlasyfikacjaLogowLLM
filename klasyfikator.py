import re
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent  # ścieżki względem pliku, nie katalogu uruchomienia

# Zamknięta lista: kolejność ma znaczenie, wygrywa pierwsze dopasowanie.
LABELS = {
    "failed_password":   r"Failed (password|none) for",
    "invalid_user":      r"[Ii]nvalid user|user unknown",
    "auth_failure":      r"authentication failures?;|ignoring max retries|Too many authentication failures",
    "break_in_attempt":  r"POSSIBLE BREAK-IN ATTEMPT",
    "no_identification": r"Did not receive identification string",
    "login_success":     r"Accepted password|session opened",
    "disconnect":        r"Received disconnect|Connection closed|Connection reset|session closed",
}


def classify(msg):
    for label, pat in LABELS.items():
        if re.search(pat, msg):
            return label
    return "other"


if __name__ == "__main__":
    with open(BASE / "data" / "OpenSSH_2k.log", encoding="utf-8") as f:
        msgs = [l.split(": ", 1)[-1].strip() for l in f if l.strip()]

    counts = Counter(classify(m) for m in msgs)
    print(counts)
    assert counts["other"] == 0, "nowy typ zdarzenia: rozszerz listę"
