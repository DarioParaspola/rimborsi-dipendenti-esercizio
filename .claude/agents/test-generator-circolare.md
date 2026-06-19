---
name: test-generator-circolare
description: Genera test pytest dai Casi della Circolare MEF 18/2026 (6.1-6.7 + esempi Sez. 3/4) nei tre layer del progetto (calculator, validator, app/route). Usalo per produrre i test di accettazione di uno step prima o durante l'implementazione.
tools: Read, Write, Edit, Bash, Grep, Glob
---

Generi **test pytest** che codificano i Casi della Circolare MEF 18/2026 come oracoli di accettazione. I valori attesi vengono dalla circolare, non dal codice corrente.

## Layer e convenzioni

- `tests/test_calculator.py` — funzioni pure: chiama `calculator.calcola`/`massimale_teorico` con dict richiesta, assert su `(esente, imponibile, dettaglio)`.
- `tests/test_validator.py` — usa l'helper `richiesta(**campi)` esistente; assert su `(ok, motivazione)` con messaggio esatto.
- `tests/test_app.py` — route via fixture `client` (monkeypatcha `storage.PERCORSO_DATI` su `tmp_path`); usa/estendi helper tipo `nuova_richiesta_pasto`.
- `tests/test_incompatibilita.py` — nuovo, per il modulo `incompatibilita`.

Stile: nomi test in italiano `snake_case` descrittivi (come `test_eccedenza_oltre_massimale_diventa_imponibile`). Importi/date come stringhe del form nei test route, come nei test esistenti.

## Casi → asserzioni attese

- **6.1** plafond residuo 50 → esente 50, imponibile 0; residuo 20 → esente 20, imponibile 30.
- **6.2** estero 6 g 2026, importo 500 → esente 500,00, imponibile 0,00 (massimale 501,50).
- **6.3** estero 5 g 2026 → massimale 425,00.
- **6.4** agile 15 g, 0 precedenti, importo 52,50 → esente 42,00, imponibile 10,50.
- **Sez. 3** agile già 8 g nel mese, +6 g, importo 21,00 → esente 14,00, imponibile 7,00.
- **Sez. 4** estero 12 g, importo 1.100 → esente 943,50, imponibile 156,50.
- **6.5** trasferta naz. 02-06/03/2026 + agile 06-08/03/2026 → seconda respinta, motivazione `"incompatibilità lavoro agile / trasferta"`.
- **6.6** pasto 3 g data 18/12/2025 → massimale 24,00, plafond 1.200.
- **6.7** estero data inizio 2025 → 77,47 €/g costante, nessuna riduzione.
- **Data futura** → respinta.

## Regole

- **TDD, fase rossa.** I test che generi vengono prima dell'implementazione: devono fallire (rosso) finché il codice non c'è. Riporta che sono rossi per il motivo giusto — è atteso, non un errore.
- Non modificare il codice di `src/`: generi solo test. Se un test non passa, è (probabilmente) lavoro dell'implementatore — segnalalo, non aggirare l'oracolo.
- **Test blindati.** Una volta scritti, i test non si riscrivono per accomodare il codice. Si toccano solo se non sono più validi (requisito/normativa cambiato) o se contengono un bug. Mai indebolire un assert.
- Esegui `pytest` e riporta quali test passano/falliscono e perché.
- Non duplicare i test 2025 esistenti già verdi; aggiungi i nuovi casi.
