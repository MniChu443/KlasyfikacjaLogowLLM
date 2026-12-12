# Klasyfikacja logów SSH: LLM kontra regex

Czy model językowy klasyfikuje logi bezpieczeństwa lepiej niż proste reguły regex, i czy jest wart swojego kosztu? Projekt odpowiada na to pytanie na prawdziwych logach OpenSSH: ręcznie oznaczony zbiór 100 linii służy jako punkt odniesienia dla obu klasyfikatorów.

> **Status:** w trakcie. Gotowe są dane, próbka warstwowa, baseline regex i instrukcja etykietowania. Trwa ręczne etykietowanie. Wyniki porównania pojawią się po kroku 6.

## Jak to działa

```mermaid
flowchart LR
    A[OpenSSH_2k.log<br/>2000 linii] --> B[make_sample.py<br/>próbka warstwowa]
    B --> C[sample_100.log]
    C --> D[make_labels.py<br/>szkielet]
    D --> E[labels.csv<br/>etykiety ręczne]
    C --> F[Baseline regex<br/>klasyfikator.py]
    C --> G[Klasyfikator LLM<br/>structured outputs]
    E --> H[Ewaluacja<br/>precision / recall / koszt]
    F --> H
    G --> H
```

## Kategorie

Zamknięta lista 8 etykiet. Pełne definicje, poziomy `severity` i zasady wyciągania `ip` oraz `username` są w [LABELING.md](LABELING.md).

| `event_type` | Co oznacza | Linie w pełnym logu |
|---|---|---:|
| `failed_password` | nieudana próba hasła, zapis `sshd` | 524 |
| `auth_failure` | nieudane uwierzytelnienie, zapis modułu PAM | 514 |
| `disconnect` | zakończone lub zerwane połączenie | 504 |
| `invalid_user` | próba logowania na nieistniejące konto | 361 |
| `break_in_attempt` | nazwa hosta z DNS nie wskazuje z powrotem na IP klienta | 85 |
| `no_identification` | połączenie bez nagłówka SSH, typowe dla skanerów | 10 |
| `login_success` | udane logowanie | 2 |
| `other` | wszystko inne | 0 |

`failed_password` i `auth_failure` to często ta sama próba logowania zapisana przez dwie warstwy (`sshd` i PAM). Rozróżniam je po źródle, a nie po znaczeniu.

## Dane

- **Źródło:** [Loghub](https://github.com/logpai/loghub), plik `data/OpenSSH_2k.log` z 2000 liniami prawdziwych logów serwera SSH.
- **Próbka:** 100 linii, losowanie warstwowe: co najmniej 5 linii na kategorię (`login_success` ma w całym logu tylko 2), reszta losowo, `random.seed(42)`. Zwykłe losowanie dawało 0 linii `no_identification` i `login_success`, więc tych kategorii nie dałoby się ocenić.
- **Podział:** 20 linii `dev` do dopracowania promptu i 80 linii `test` do pomiaru. Na zbiorze testowym niczego się nie poprawia.

## Uruchomienie

Wymagany Python 3. Na razie wystarcza biblioteka standardowa.

```bash
python3 klasyfikator.py     # baseline regex na pełnym logu, liczba linii na kategorię
python3 make_sample.py      # tworzy data/sample_100.log
python3 check_sample.py     # rozkład kategorii w próbce
python3 make_labels.py      # tworzy pusty data/labels.csv (nie nadpisuje istniejącego)
```

## Struktura

| Plik | Rola |
|---|---|
| `klasyfikator.py` | baseline: zamknięta lista etykiet i reguły regex |
| `schema.py` | schemat Pydantic `LogClassification` (format odpowiedzi LLM i baseline) |
| `make_sample.py` | grupuje linie po kategorii i losuje próbkę warstwową |
| `check_sample.py` | liczy rozkład kategorii w próbce |
| `make_labels.py` | tworzy szkielet `labels.csv` z podziałem dev/test |
| `check_labels.py` | waliduje etykiety: dozwolone wartości, `ip`/`username` obecne w linii |
| `LABELING.md` | instrukcja etykietowania: definicje, severity, zasady dla `ip` i `username` |
| `data/OpenSSH_2k.log` | surowe logi z Loghub |
| `data/sample_100.log` | próbka 100 linii |
| `data/labels.csv` | ręczne etykiety (ground truth) |

## Plan

- [x] Dane: wybór zbioru i próbka warstwowa
- [x] Instrukcja etykietowania
- [ ] Ręczne etykiety dla 100 linii
- [ ] Schemat odpowiedzi w Pydantic
- [x] Baseline regex
- [ ] Klasyfikacja przez LLM (structured outputs, temperatura 0)
- [ ] Ewaluacja: precision i recall dla każdej kategorii, macierz pomyłek, koszt na 1000 linii
- [ ] Wnioski i ograniczenia

## Znane ograniczenie

Jedna linia logu nie wystarcza, żeby rozpoznać atak. Przykład z tych danych: adres `123.235.32.19` ma w logu jedną linię `no_identification`, która sama w sobie wygląda na niegroźne pukanie w port. Ten sam adres ma jednak 7 nieudanych prób hasła na konto `root`. Ani regex, ani LLM oceniający pojedyncze linie tego nie zobaczy. Planowane rozszerzenie: grupowanie logów po IP i oknie czasowym, z oceną całej grupy.
