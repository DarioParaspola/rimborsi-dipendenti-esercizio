# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Internal HR tool for managing employee expense-reimbursement requests (`rimborsi spese`). For each request the app computes the IRPEF tax-**exempt** portion (`quota esente`) and the **taxable** portion (`quota imponibile`) according to current Italian tax law, validates the request, and tracks each employee's monthly exemption ceiling (`plafond`).

The UI and the entire domain vocabulary are in Italian. Keep new identifiers, templates, and messages in Italian to match.

## Commands

```bash
# Setup
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run the web app (http://127.0.0.1:5000)
flask --app src.app run

# All tests
pytest

# Single test file / single test
pytest tests/test_calculator.py
pytest tests/test_app.py::test_plafond_mensile_condiviso_tra_richieste
```

`pyproject.toml` sets `pythonpath = ["."]` so `from src import ...` resolves in tests without installation. There is no linter or build step configured.

## Architecture

Flask app, no database, no external services. State lives in `data/richieste.json`, rewritten in full on every save.

The design deliberately separates **pure domain logic** from **I/O and web glue**. When changing behavior, find the right layer:

- `src/rules.py` — all statutory parameters as module constants (daily maximums, per-km/per-night rates, monthly plafond, category map). Single source of truth for the numbers; change the law here, nowhere else.
- `src/calculator.py` — pure functions computing `(quota_esente, quota_imponibile, dettaglio)`. No I/O. The core formula applies **two ceilings**: the per-request category maximum (`massimale_teorico`) and the per-employee monthly plafond (selected by request date via `rules.parametri_per_data`). Anything above either ceiling spills into the taxable portion.
- `src/validator.py` — pure request validation; returns `(ok, motivazione)`. Required quantity field depends on category (`giorni` / `km` / `notti`). Also rejects requests with a future `data` (validated against `oggi`).
- `src/storage.py` — JSON load/save plus monthly aggregation helpers. `esente_riconosciuta_nel_mese()` sums already-granted exemptions for an employee in a month; `giornate_agili_nel_mese()` counts approved `lavoro_agile` days in a month.
- `src/incompatibilita.py` — pure module. `verifica(richiesta, richieste_esistenti)` checks that a `lavoro_agile` or trasferta request (from 01/01/2026) does not overlap in days with an existing approved request of the incompatible category.
- `src/app.py` — Flask routes and the `_registra()` orchestrator that wires validate → incompatibilità check → look up prior monthly exemption → calculate → persist. Rejected requests are still stored, with `stato="respinta"` and zeroed amounts.

### Calculation contract (the heart of the app)

The regime applied depends on the **data di sostenimento** (expense date):

- Up to 31/12/2025: parameters from `MASSIMALI_2025` (Circolare MEF n. 41/2024), plafond 1.200 €/month.
- From 01/01/2026: parameters from `MASSIMALI_2026` (Circolare MEF n. 18/2026), plafond 1.400 €/month.

```text
params            = rules.parametri_per_data(richiesta["data"])
massimale_teorico = category_rate(params) × quantity   # giorni | km | notti
                    # for lavoro_agile: capped at CAP_GIORNATE_AGILI_MESE - giornate_agili_già
                    # for trasferta_estero (2026, >5 days): FASCE_ESTERO_2026 progressive tiers
esente_teorica    = min(importo, massimale_teorico)
capienza          = max(params["plafond"] - esente_già_riconosciuta, 0)
quota_esente      = min(esente_teorica, capienza)
quota_imponibile  = importo - quota_esente
```

The monthly plafond is **shared across all of an employee's requests in the same month** — order of entry matters, because earlier requests consume capacity. See `test_plafond_mensile_condiviso_tra_richieste` for the canonical example.

Categories split into `CATEGORIE_A_GIORNATE` (day-based: `trasferta_italia`, `trasferta_estero`, `pasto`, `lavoro_agile`) versus `chilometrico` (km) and `alloggio` (nights). Adding a category means touching `rules.py` (rate + `CATEGORIE`, and `CATEGORIE_A_GIORNATE` if day-based), `calculator.massimale_teorico`, and `validator.valida` in the same change — otherwise `massimale_teorico` raises `ValueError`.

**Additional rules from Circolare MEF n. 18/2026 (from 01/01/2026):**

- **Lavoro agile (home office)**: new category at 3,50 €/day, capped at `CAP_GIORNATE_AGILI_MESE` = 12 days/month per employee. Only valid for dates ≥ 2026-01-01.
- **Progressive reduction for foreign travel > 5 days**: tiers defined in `FASCE_ESTERO_2026` (full rate up to day 5, −10% days 6-10, −20% beyond day 10).
- **Incompatibility lavoro agile / trasferta**: a `lavoro_agile` request and a trasferta cannot cover the same calendar days; overlapping requests are rejected.
- **Date validation**: the expense date (`data`) cannot be in the future relative to the submission date (`data_presentazione`).

### Routes

- `/` → redirect to `/richieste`
- `/nuova` (GET/POST) — new request form + result
- `/richieste` — list, filterable by employee and month
- `/riepilogo` — monthly exempt/taxable totals per (month, employee) with plafond %
- `/normativa` — displays the active statutory maximums

## Tests

Three layers mirror the architecture: `test_calculator.py`, `test_validator.py`, `test_app.py` (route-level via Flask test client). The `client` fixture monkeypatches `storage.PERCORSO_DATI` to a `tmp_path`, so tests never touch the real `data/richieste.json`.

## Code style

- Python 3.10+, standard library only beyond Flask; no linter or formatter is configured, so match the surrounding style rather than reformatting.
- 4-space indentation, double-quoted strings, f-strings for interpolation.
- **Domain vocabulary is Italian**: function, variable, route, and template names follow the business language (`valida`, `calcola`, `massimale_teorico`, `quota_esente`). New names must stay Italian and `snake_case`.
- Every module and public function has a short Italian docstring (see existing files) — keep this convention.
- Pure functions return plain tuples/dicts (`(ok, motivazione)`, `(esente, imponibile, dettaglio)`); the web layer adapts them. Don't introduce classes or frameworks for logic that fits a function.
- Imports are absolute from the package root (`from src import rules, storage`), relying on `pythonpath = ["."]`.

## Git workflow

- **Commit only when the user asks.** Don't commit or push as a side effect of making changes.
- If on `main`, create a branch before committing.
- **One logical change per commit.** The 18/2026 adequacy work is explicitly designed as atomic steps (`docs/raw/spec_circolare_18_2026.md`); each step is its own commit, with `pytest` green before committing.
- **Commit messages and their descriptions MUST be in English** (Conventional Commits, imperative mood) — e.g. `feat(calculator): select caps and plafond by request date`. This holds even though the codebase domain language is Italian; only the commit text is English.
- End commit messages with the required co-author trailer:
  `Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>`
- Never commit `data/richieste.json` noise or local editor files (`.vscode/`).

## Sviluppo: TDD

Lo sviluppo segue il ciclo **rosso → implementazione → verde**:

1. **Rosso** — scrivi prima il test che codifica il comportamento atteso (per la normativa: l'oracolo del Caso, es. 6.1-6.7). Eseguilo e verifica che **fallisca** per il motivo giusto.
2. **Implementazione** — scrivi il codice minimo necessario a soddisfare il test.
3. **Verde** — `pytest` passa. Nessun altro test preesistente deve diventare rosso.

Non scrivere l'implementazione prima del test che la giustifica.

### Test blindati

Una volta scritti e verdi, **i test sono blindati**: non si modificano per far passare un'implementazione. Si toccano **solo** in due casi, e con modifica esplicita e motivata:

- **Non sono più validi** — il requisito o la normativa è cambiato e l'oracolo non riflette più il comportamento atteso.
- **Contengono un bug** — il test asserisce qualcosa di errato rispetto al requisito.

In ogni altro caso, se un test è rosso si corregge il **codice**, non il test. Mai indebolire un assert per ottenere il verde.

## Guardrails

Hard constraints for any change in this repo:

- **Statutory numbers live only in `src/rules.py`.** Never hardcode a maximum, rate, or the plafond elsewhere. Do not change those constants unless the task explicitly asks to update the law, and when you do, keep `RIFERIMENTO_NORMATIVO` consistent with the values.
- **Keep the pure layers pure.** `calculator.py` and `validator.py` must have no I/O, no Flask, no file or network access — only `rules` and stdlib. Persistence and request parsing belong in `storage.py` / `app.py`.
- **Money is always rounded to 2 decimals** at the boundary of a computed amount, as the existing code does. Don't accumulate unrounded floats across requests.
- **A category is defined in three places at once.** Adding/removing one means editing `rules.py` (rate + `CATEGORIE`, and `CATEGORIE_A_GIORNATE` if day-based), `calculator.massimale_teorico`, and `validator.valida` in the same change — otherwise `massimale_teorico` raises `ValueError`.
- **Never silently drop or overwrite stored data.** `data/richieste.json` is the only persistence; a failed read must not lead to saving an empty list over real data.
- **Rejected requests are still persisted** with `stato="respinta"` and zeroed amounts — preserve this; do not skip storing invalid input.
- **Italian domain language** for identifiers, templates, validation messages, and UI text.
- **Run `pytest` before considering a change done.** The three test layers (calculator/validator/app) are the contract; update them in the same change as behavior, never weaken an assertion to make a test pass.
- **Don't commit `data/richieste.json` noise** produced by manual testing.
- **Never read files in `docs/raw/` on your own initiative** — especially the PDFs (source legislation). They are reference material the user opens deliberately. Read a file under `docs/raw/` only when the user explicitly tells you to read that specific file.

## Note

The code implements **Circolare MEF n. 18/2026** (`rules.RIFERIMENTO_NORMATIVO`) with a transitional regime: requests with an expense date up to 31/12/2025 continue to use the parameters of Circolare MEF n. 41/2024 (`MASSIMALI_2025`); from 01/01/2026 the updated parameters apply (`MASSIMALI_2026`). The function `rules.parametri_per_data(data)` selects the correct set based on the expense date string.
