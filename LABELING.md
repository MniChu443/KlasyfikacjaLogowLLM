# Instrukcja etykietowania

## Kategorie (`event_type`)

### failed_password

**Definicja:** Nieudana proba logowania zapisana przez sshd (linie "Failed password/none for ..."), na istniejace lub nieistniejace konto. Ta sama proba ma zwykle tez linie `auth_failure` od PAM.

**Przyklad:**

```
Failed password for root from ...
```

**Severity:** `low`

### invalid_user

**Definicja:** Podanie nieistniejacego uzytkownika. Wyjatek od podzialu po zrodle: linia PAM `pam_unix(sshd:auth): check pass; user unknown` tez trafia tutaj, bo mowi o nieistniejacym koncie, a nie o zlym hasle.

**Severity:** `low`

### auth_failure

**Definicja:** Nieudane uwierzytelnienie zapisane przez modul PAM (linie "pam_unix(sshd:auth): authentication failure", "PAM ... more authentication failures", "ignoring max retries"). Wyjatek: "Disconnecting: Too many authentication failures" pisze sshd, ale tez trafia tutaj, bo podsumowuje wiele nieudanych prob, a nie jedna. To ta sama proba co linia `failed_password`, tylko z innej warstwy.

**Przyklad:**

```
pam_unix(sshd:auth): authentication failure; ... user=root
```

**Severity:** `medium`

### break_in_attempt

**Definicja:** Nazwa hosta z DNS nie wskazuje z powrotem na IP klienta.

**Przyklady:**

```
Dec 10 06:55:46 LabSZ sshd[24200]: reverse mapping checking getaddrinfo for ns.marryaldkfaczcz.com [173.234.31.186] failed - POSSIBLE BREAK-IN ATTEMPT!
Dec 10 07:08:28 LabSZ sshd[24208]: reverse mapping checking getaddrinfo for ns.marryaldkfaczcz.com [173.234.31.186] failed - POSSIBLE BREAK-IN ATTEMPT!
Dec 10 07:48:00 LabSZ sshd[24321]: reverse mapping checking getaddrinfo for 191-210-223-172.user.vivozap.com.br [191.210.223.172] failed - POSSIBLE BREAK-IN ATTEMPT!
```

**Severity:** `high`

### no_identification

**Definicja:** klient połączył się i rozłączył bez wysłania nagłówka SSH.

**Przyklady:**

```
Dec 10 07:34:33 LabSZ sshd[24301]: Did not receive identification string from 123.235.32.19
Dec 10 07:35:15 LabSZ sshd[24303]: Did not receive identification string from 177.79.82.136
Dec 10 07:51:09 LabSZ sshd[24323]: Did not receive identification string from 195.154.37.122
```

**Severity:** `medium`

### login_success

**Definicja:** Poprawne zalogowanie istniejacego uzytkownika.

**Severity:** `info`

### disconnect

**Definicja:** Zakonczona lub rozlaczona sesja.

**Severity:** `info`

### other

**Definicja:** Wszystkie inne logi niepasujace do wymienionych typow.

**Severity:** `info`

## Zasady dla `ip` i `username`

1. Wartosci wpisujesz tylko ze sprawdzanej linii, a nie z sasiednich lub innych, nawet jezeli wiesz, kto to byl.
2. Brak = puste. Nie dopisujesz zadnych innych wartosci typu `?`, `none`, `null` ani podobnych.
3. Kopiujesz tekst 1 do 1: nie zmieniasz wielkich liter, spacji ani niczego podobnego.
4. Nietypowa nazwa uzytkownika, np. `0` w linii `Failed none for invalid user  0 from ...`, to prawdziwa wartosc z logu. Wpisujesz ja (`0`) w `username`, a nie zostawiasz pola pustego, i zaznaczasz w kolumnie `notes`: `nietypowy username`.

Kolumna `notes` w `labels.csv` sluzy tez do innych watpliwych przypadkow: krotki opis, dlaczego linia jest nietypowa. Gdy nie ma uwag, zostaje pusta.

### Gdzie szukac wartosci

| kategoria | wzorzec linii | `ip` | `username` |
|---|---|---|---|
| failed_password | `Failed password for root from IP port ...` | po `from` | po `for` |
| failed_password | `Failed password for invalid user admin from IP ...` | po `from` | po `invalid user` |
| invalid_user | `Invalid user admin from IP` | po `from` | po `Invalid user` |
| invalid_user | `input_userauth_request: invalid user admin [preauth]` | puste | po `invalid user` |
| invalid_user | `check pass; user unknown` | puste | puste |
| auth_failure | `... rhost=IP  user=root` | po `rhost=` (takze nazwa hosta) | po `user=`, jesli jest |
| auth_failure | `ignoring max retries; 6 > 3` | puste | puste |
| auth_failure | `Too many authentication failures for root` | puste | po `for` |
| break_in_attempt | `... for <host> [IP] failed ...` | w `[ ]` | puste |
| no_identification | `Did not receive identification string from IP` | po `from` | puste |
| login_success | `Accepted password for fztu from IP ...` | po `from` | po `for` |
| login_success | `session opened for user fztu by (uid=0)` | puste | po `user` |
| disconnect | `Received disconnect from IP: 11: ...` / `Connection closed by IP` | po `from` / `by` | puste |
| disconnect | `session closed for user fztu` | puste | po `user` |
| disconnect | `fatal: Write failed: Connection reset by peer` | puste | puste |
