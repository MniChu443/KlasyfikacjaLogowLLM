# SSH log classification: LLM vs regex

[![pl](https://img.shields.io/badge/lang-pl-red.svg)](README.md) [![en](https://img.shields.io/badge/lang-en-blue.svg)](README.en.md)

Does a language model classify security logs better than simple regex rules, and is it worth its cost? This project answers that question on real OpenSSH logs: a hand-labeled set of 100 lines is the reference for both classifiers.

> **Results in brief:** on 80 test lines, both classifiers get the event type right 100% of the time. Regex also extracts `ip` and `username` without errors, while the LLM gets 6 of 160 fields wrong. The LLM costs about $0.34 per 1000 lines, regex costs nothing. On this data regex wins. An LLM makes sense only where log formats are unknown or change often.

## How it works

```mermaid
flowchart LR
    A[data/OpenSSH_2k.log<br/>2000 lines] --> B[make_sample.py<br/>stratified sample]
    B --> C[sample_100.log]
    C --> D[make_labels.py<br/>skeleton]
    D --> E[labels.csv<br/>hand labels]
    C --> F[Regex baseline<br/>baseline.py]
    C --> G[LLM classifier<br/>llm.py, Gemini]
    E --> H[Evaluation<br/>evaluate.py]
    F --> H
    G --> H
```

## Categories

A closed list of 8 labels. Full definitions, `severity` levels and the rules for extracting `ip` and `username` are in [LABELING.md](LABELING.md) (in Polish).

| `event_type` | Meaning | Lines in full log |
|---|---|---:|
| `failed_password` | failed password attempt, logged by `sshd` | 524 |
| `auth_failure` | failed authentication, logged by the PAM module | 514 |
| `disconnect` | closed or dropped connection | 504 |
| `invalid_user` | login attempt on a non-existent account | 361 |
| `break_in_attempt` | the DNS hostname does not map back to the client IP | 85 |
| `no_identification` | connection without an SSH header, typical of scanners | 10 |
| `login_success` | successful login | 2 |
| `other` | anything else | 0 |

`failed_password` and `auth_failure` are often the same login attempt recorded by two layers (`sshd` and PAM). I tell them apart by source, not by meaning.

## Data

- **Source:** [Loghub](https://github.com/logpai/loghub), file `data/OpenSSH_2k.log` with 2000 lines of real SSH server logs.
- **Sample:** 100 lines, stratified: at least 5 lines per category (`login_success` has only 2 in the whole log), the rest at random, `random.seed(42)`. Plain random sampling gave 0 lines of `no_identification` and `login_success`, so those categories could not be evaluated.
- **Split:** 20 `dev` lines to tune the prompt and 80 `test` lines to measure. Nothing is tuned on the test set.

## Results

Test set: 80 lines, hand labels. LLM: `gemini-3.5-flash-lite`, temperature 0, output enforced by a Pydantic schema (`schema.py`).

### Field accuracy

| Field | Regex | LLM |
|---|---:|---:|
| `event_type` | 100% | 100% |
| `severity` | 100% | 100% |
| `ip` | 100% | 99% |
| `username` | 100% | 94% |

Precision and recall are 1.0 for every category for both classifiers, and the confusion matrices have counts only on the diagonal. The `other` category did not appear in the test set.

### LLM errors

- **`username`, 5 lines:** in `pam_unix(sshd:auth): check pass; user unknown` the model returned `unknown` as the user name. Here the word `user` does not precede a name; the line says the user is unknown.
- **`ip`, 1 line:** in a `POSSIBLE BREAK-IN ATTEMPT` line the model returned the DNS hostname instead of the IP address in brackets `[...]`.

I did not change the prompt to fix these errors: the test set is only for measuring.

### Tuning on the dev set

The first prompt scored 19/20 on `dev`. The only error: the model labeled `Failed password for invalid user admin` as `invalid_user`, while the guide says `failed_password` (the source of the message decides). After adding this exception to the prompt: 20/20.

### Cost

| | Regex | LLM |
|---|---:|---:|
| Tokens per line (input / output) | 0 | 479 / 80 |
| Cost per 1000 lines | $0 | $0.34 |

Paid-tier prices for `gemini-3.5-flash-lite`: $0.30 per 1M input tokens, $2.50 per 1M output tokens (AI Studio, December 2026). The project ran on the free tier. Most of the input is the same prompt repeated for every line, so sending many lines in one request would cut the cost several times.

## Conclusions

1. **On a known log format, regex is enough.** It makes no errors, costs nothing and runs instantly. The LLM gave no quality gain here.
2. **The 100% regex score is inflated.** The regex rules and the labeling guide were written from the same logs, so regex is measured on data it "knows". On a new log format regex will return `other`, while the LLM will probably still cope. I did not measure this.
3. **The LLM fails at field extraction, not at classification.** All 6 errors come from reading a rule too literally, e.g. "the name after `user`". Field descriptions in the schema are part of the prompt and need testing just like the prompt.
4. **Small test set.** It has 2 `login_success` lines and 5 `no_identification` lines. A 100% score for such categories is weak evidence.

## Running

Requires Python 3.10+.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Put a Gemini API key (free in Google AI Studio) in a `.env` file, which is not committed:

```
GEMINI_API_KEY=...
```

```bash
python klasyfikator.py      # regex baseline on the full log, lines per category
python make_sample.py       # creates data/sample_100.log
python make_labels.py       # creates an empty data/labels.csv (never overwrites an existing one)
python check_labels.py      # validates the hand labels
python schema.py            # Pydantic schema tests
python llm.py test          # LLM classification, writes data/pred_llm_test.csv (80 API requests)
python evaluate.py          # compares regex and LLM with the labels, no API requests
```

`llm.py` retries a request on a 503 error and resumes a run from the last saved row. To recompute everything, delete the predictions file.

## Structure

| File | Role |
|---|---|
| `klasyfikator.py` | baseline: closed label list and regex rules |
| `schema.py` | Pydantic schema `LogClassification` (output format of the LLM and the baseline) |
| `make_sample.py` | groups lines by category and draws a stratified sample |
| `check_sample.py` | counts the category distribution in the sample |
| `make_labels.py` | creates the `labels.csv` skeleton with the dev/test split |
| `check_labels.py` | validates labels: allowed values, `ip`/`username` present in the line |
| `baseline.py` | regex baseline: category, severity, `ip` and `username` as `LogClassification` |
| `llm.py` | LLM classifier: prompt, structured outputs, retries, saving predictions |
| `evaluate.py` | accuracy, precision and recall, confusion matrix, cost per 1000 lines |
| `LABELING.md` | labeling guide: definitions, severity, rules for `ip` and `username` (in Polish) |
| `data/OpenSSH_2k.log` | raw logs from Loghub |
| `data/sample_100.log` | 100-line sample |
| `data/labels.csv` | hand labels (ground truth) |
| `data/pred_llm_test.csv` | LLM predictions for the test set, with token counts |

## Known limitation and next steps

One log line is not enough to spot an attack. An example from this data: the address `123.235.32.19` has one `no_identification` line, which on its own looks like a harmless port knock. The same address also has 7 failed password attempts on the `root` account. Neither regex nor an LLM judging single lines will see this. Planned extension: group logs by IP and time window, and judge the whole group.
