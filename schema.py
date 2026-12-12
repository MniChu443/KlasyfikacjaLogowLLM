from typing import Literal
from pydantic import BaseModel, Field

EventType = Literal["failed_password", "invalid_user", "auth_failure", "break_in_attempt",
                     "disconnect", "no_identification", "login_success","other"]          # 8 nazw z LABELING.md
Severity = Literal["info","low","medium","high"]           # 4 poziomy

class LogClassification(BaseModel):
    event_type: EventType
    severity: Severity
    ip: str | None = Field(
        description="Adres IP z tej linii: po 'from', 'by', 'rhost=' albo w nawiasach [ ]. "
                    "Jeśli zamiast IP jest nazwa hosta po 'rhost=', wpisz nazwę hosta. "
                    "Null, jeśli linia nie zawiera adresu."
    )
    username: str | None = Field(
        description="Nazwa użytkownika z tej linii, kopiowana 1:1. Reguły po kolei: "
                    "1) jeśli jest 'invalid user X' (dowolna wielkość liter), to X; "
                    "2) w przeciwnym razie wartość po 'user=', po 'for user' albo po 'for'. "
                    "Null, jeśli linia nie zawiera nazwy użytkownika."
    )
    reasoning: str = Field(description="Jedno zdanie: dlaczego ta kategoria.")


if __name__ == "__main__":
    from typing import get_args
    from pydantic import ValidationError
    from klasyfikator import LABELS

    # 1. poprawny wiersz (labels.csv, id 1)
    ok = LogClassification.model_validate({
        "event_type": "auth_failure", "severity": "medium",
        "ip": "103.99.0.122", "username": None,
        "reasoning": "PAM zgłasza błędy uwierzytelnienia.",
    })
    print("OK:", ok)

    # 2. zła kategoria musi być odrzucona
    try:
        LogClassification.model_validate({
            "event_type": "Disconnect", "severity": "info",
            "ip": None, "username": None, "reasoning": "x",
        })
        raise SystemExit("BŁĄD: 'Disconnect' przeszło walidację")
    except ValidationError as e:
        print("Odrzucone zgodnie z oczekiwaniem:", e.errors()[0]["msg"])

    # 3. schemat zgodny z klasyfikatorem
    assert set(get_args(EventType)) == set(LABELS) | {"other"}
    print("Kategorie zgodne z klasyfikator.py")