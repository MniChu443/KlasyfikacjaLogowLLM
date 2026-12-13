# Klasyfikacja logów SSH: LLM kontra regex

Czy model językowy klasyfikuje logi bezpieczeństwa lepiej niż proste reguły regex, i czy jest wart swojego kosztu? Projekt odpowiada na to pytanie na prawdziwych logach OpenSSH: ręcznie oznaczony zbiór 100 linii służy jako punkt odniesienia dla obu klasyfikatorów.

> **Wynik w skrócie:** na 80 liniach testowych oba klasyfikatory trafiają kategorię zdarzenia w 100%. Regex wyciąga też `ip` i `username` bezbłędnie, LLM myli się w 6 polach z 160. LLM kosztuje około 0,34 $ za 1000 linii, regex nic. Na tych danych regex wygrywa, a LLM ma sens dopiero tam, gdzie formaty logów są nieznane lub zmienne.

## Jak to działa

```mermaid
flowchart LR
    A[data/OpenSSH_2k.log<br/>2000 linii] --> B[make_sample.py<br/>próbka warstwowa]
    B --> C[sample_100.log]
    C --> D[make_labels.py<br/>szkielet]
    D --> E[labels.csv<br/>etykiety ręczne]
    C --> F[Baseline regex<br/>baseline.py]
    C --> G[Klasyfikator LLM<br/>llm.py, Gemini]
    E --> H[Ewaluacja<br/>evaluate.py]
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

## Wyniki

Zbiór testowy: 80 linii, ręczne etykiety. Model LLM: `gemini-3.5-flash-lite`, temperatura 0, odpowiedź wymuszona schematem Pydantic (`schema.py`).

### Dokładność pól

| Pole | Regex | LLM |
|---|---:|---:|
| `event_type` | 100% | 100% |
| `severity` | 100% | 100% |
| `ip` | 100% | 99% |
| `username` | 100% | 94% |

Precision i recall wynoszą 1,0 dla każdej kategorii u obu klasyfikatorów, a macierze pomyłek mają liczby tylko na przekątnej. Kategoria `other` nie wystąpiła w zbiorze testowym.

### Błędy LLM

- **`username`, 5 linii:** w `pam_unix(sshd:auth): check pass; user unknown` model wpisał `unknown` jako nazwę użytkownika. Słowo `user` w tej linii nie poprzedza nazwy, tylko mówi, że użytkownik jest nieznany.
- **`ip`, 1 linia:** w linii `POSSIBLE BREAK-IN ATTEMPT` model wpisał nazwę hosta z DNS zamiast adresu IP z nawiasów `[...]`.

Promptu nie poprawiałem pod te błędy: zbiór testowy służy tylko do pomiaru.

### Strojenie na zbiorze dev

Pierwsza wersja promptu dała 19/20 na `dev`. Jedyny błąd: `Failed password for invalid user admin` model oznaczył jako `invalid_user`, a według instrukcji to `failed_password` (decyduje źródło komunikatu). Po dopisaniu tego wyjątku do promptu: 20/20.

### Koszt

| | Regex | LLM |
|---|---:|---:|
| Tokeny na linię (wejście / wyjście) | 0 | 479 / 80 |
| Koszt na 1000 linii | 0 $ | 0,34 $ |

Ceny płatnego planu `gemini-3.5-flash-lite`: 0,30 $ za 1M tokenów wejścia, 2,50 $ za 1M tokenów wyjścia (AI Studio, grudzień 2026). Projekt wykonano na darmowym planie. Większość wejścia to ten sam prompt powtarzany przy każdej linii, więc grupowanie wielu linii w jednym zapytaniu obniżyłoby koszt kilkukrotnie.

## Wnioski

1. **Na znanym formacie logów regex wystarcza.** Jest bezbłędny, darmowy i natychmiastowy. LLM nie dał tu żadnej przewagi jakości.
2. **Wynik 100% regexa jest zawyżony.** Reguły regex i instrukcja etykietowania powstały z tych samych logów, więc regex mierzy się na danych, które „zna”. Na nowym formacie logów regex zwróci `other`, a LLM prawdopodobnie nadal sobie poradzi. Tego nie zmierzyłem.
3. **LLM myli się w ekstrakcji pól, a nie w klasyfikacji.** Wszystkie 6 błędów to dosłowne odczytanie reguły, np. „nazwa po `user`”. Opisy pól w schemacie są częścią promptu i trzeba je testować tak samo jak prompt.
4. **Mały zbiór testowy.** `login_success` ma w nim 2 linie, `no_identification` 5. Wynik 100% dla takich kategorii to słaby dowód.

## Uruchomienie

Wymagany Python 3.10+.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Klucz API Gemini (darmowy w Google AI Studio) wpisz do pliku `.env`, który nie trafia do repozytorium:

```
GEMINI_API_KEY=...
```

```bash
python klasyfikator.py      # baseline regex na pełnym logu, liczba linii na kategorię
python make_sample.py       # tworzy data/sample_100.log
python make_labels.py       # tworzy pusty data/labels.csv (nie nadpisuje istniejącego)
python check_labels.py      # waliduje ręczne etykiety
python schema.py            # testy schematu Pydantic
python llm.py test          # klasyfikacja LLM, zapis do data/pred_llm_test.csv (80 zapytań do API)
python evaluate.py          # porównanie regex i LLM z etykietami, bez zapytań do API
```

`llm.py` ponawia zapytanie przy błędzie 503 i wznawia przebieg od ostatniego zapisanego wiersza. Żeby policzyć wszystko od nowa, usuń plik z predykcjami.

## Struktura

| Plik | Rola |
|---|---|
| `klasyfikator.py` | baseline: zamknięta lista etykiet i reguły regex |
| `schema.py` | schemat Pydantic `LogClassification` (format odpowiedzi LLM i baseline) |
| `make_sample.py` | grupuje linie po kategorii i losuje próbkę warstwową |
| `check_sample.py` | liczy rozkład kategorii w próbce |
| `make_labels.py` | tworzy szkielet `labels.csv` z podziałem dev/test |
| `check_labels.py` | waliduje etykiety: dozwolone wartości, `ip`/`username` obecne w linii |
| `baseline.py` | baseline regex: kategoria, severity, `ip` i `username` jako `LogClassification` |
| `llm.py` | klasyfikator LLM: prompt, structured outputs, ponawianie, zapis predykcji |
| `evaluate.py` | accuracy, precision i recall, macierz pomyłek, koszt na 1000 linii |
| `LABELING.md` | instrukcja etykietowania: definicje, severity, zasady dla `ip` i `username` |
| `data/OpenSSH_2k.log` | surowe logi z Loghub |
| `data/sample_100.log` | próbka 100 linii |
| `data/labels.csv` | ręczne etykiety (ground truth) |
| `data/pred_llm_test.csv` | predykcje LLM dla zbioru testowego, z liczbą tokenów |

## Plan

- [x] Dane: wybór zbioru i próbka warstwowa
- [x] Instrukcja etykietowania
- [x] Ręczne etykiety dla 100 linii
- [x] Schemat odpowiedzi w Pydantic
- [x] Baseline regex
- [x] Klasyfikacja przez LLM (structured outputs, temperatura 0)
- [x] Ewaluacja: precision i recall dla każdej kategorii, macierz pomyłek, koszt na 1000 linii
- [x] Wnioski i ograniczenia

## Znane ograniczenie i dalszy rozwój

Jedna linia logu nie wystarcza, żeby rozpoznać atak. Przykład z tych danych: adres `123.235.32.19` ma w logu jedną linię `no_identification`, która sama w sobie wygląda na niegroźne pukanie w port. Ten sam adres ma jednak 7 nieudanych prób hasła na konto `root`. Ani regex, ani LLM oceniający pojedyncze linie tego nie zobaczy. Planowane rozszerzenie: grupowanie logów po IP i oknie czasowym, z oceną całej grupy.
