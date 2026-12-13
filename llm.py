import csv, sys, time
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from schema import LogClassification

load_dotenv()                     # wczytuje GEMINI_API_KEY z .env
client = genai.Client()           # sam bierze klucz ze zmiennej środowiskowej

MODEL = "gemini-3.5-flash-lite"
PROMPT = """Jesteś analitykiem bezpieczeństwa. Klasyfikujesz jedną linię logu serwera SSH (OpenSSH).

Kategorie (event_type) i ich severity:
- failed_password (low): nieudane logowanie zgłoszone przez sshd: "Failed password for" albo "Failed none for".
- invalid_user (low): próba logowania na nieistniejącego użytkownika: "Invalid user X from", "input_userauth_request: invalid user".
- auth_failure (medium): nieudane uwierzytelnienie zgłoszone przez PAM: "pam_unix(sshd:auth): authentication failure;", "more authentication failures;", "ignoring max retries".
- break_in_attempt (high): nazwa hosta z DNS nie wskazuje z powrotem na IP klienta: "POSSIBLE BREAK-IN ATTEMPT".
- no_identification (medium): klient połączył się i rozłączył bez wysłania nagłówka SSH: "Did not receive identification string".
- login_success (info): poprawne zalogowanie istniejącego użytkownika: "Accepted password", "session opened".
- disconnect (info): zakończona lub zerwana sesja: "Received disconnect", "Connection closed by", "Connection reset", "session closed".
- other (info): wszystkie inne linie, niepasujące do kategorii powyżej.

Wyjątki:
- "pam_unix(sshd:auth): check pass; user unknown" to invalid_user, nie auth_failure.
- "Disconnecting: Too many authentication failures" to auth_failure, nie disconnect.
- "Failed password for invalid user X" to failed_password, nie invalid_user.
    

Zasady:
- Wartości ip i username kopiuj z linii 1:1, niczego nie zgaduj.
- reasoning: jedno zdanie po polsku.
"""

def classify_llm(line, retries=5):
    for attempt in range(retries):
        try:
            return _classify_once(line)
        except errors.ServerError as e:              # 503: model chwilowo przeciążony
            if attempt == retries - 1:
                raise
            print(f"{e.code}, ponawiam za {15 * (attempt + 1)} s")
            time.sleep(15 * (attempt + 1))

def _classify_once(line):
    resp = client.models.generate_content(
        model=MODEL,
        contents=PROMPT + "\n\nLinia logu:\n" + line,
        config=types.GenerateContentConfig(
            temperature= 0 ,
            response_mime_type="application/json",
            response_schema=LogClassification,          # klasa ze schema.py
        ),
    )
    return resp.parsed, resp.usage_metadata

if __name__ == "__main__":
    from pathlib import Path
    BASE = Path(__file__).resolve().parent
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"        # dev albo test

    with open(BASE / "data" / "labels.csv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == split]

    out = BASE / "data" / f"pred_llm_{split}.csv"
    done = set()                                     # wznawianie: pomiń już zapisane id (pełny przebieg od nowa = usuń plik)
    if out.exists():
        with open(out, encoding="utf-8", newline="") as f:
            done = {r["id"] for r in csv.DictReader(f)}
    with open(out, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if not done:
            w.writerow(["id", "event_type", "severity", "ip", "username", "reasoning", "tokens_in", "tokens_out"])
        for row in rows:
            if row["id"] in done:
                continue
            result, usage = classify_llm(row["line"])
            w.writerow([row["id"], result.event_type, result.severity, result.ip, result.username, result.reasoning,
                        usage.prompt_token_count, usage.candidates_token_count])
            time.sleep(4)                                    # limit na minutę
    print(f"zapisano {len(rows) - len(done)} nowych wierszy do {out}")
