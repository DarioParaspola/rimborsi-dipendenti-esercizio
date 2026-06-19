# Rimborsi Dipendenti

Strumento interno dell'ufficio HR per la gestione delle richieste di rimborso spese dei
dipendenti. Per ogni richiesta l'applicazione calcola la **quota esente** IRPEF e la
**quota imponibile** secondo i massimali della normativa vigente, applica le regole di
validazione e tiene traccia del plafond mensile di esenzione di ciascun dipendente.

## Funzionalità

- **Nuova richiesta**: inserimento di una richiesta di rimborso (trasferta Italia,
  trasferta estero, pasto, chilometrico, alloggio, lavoro agile) con calcolo immediato
  di quota esente e imponibile e dettaglio del calcolo.
- **Richieste**: elenco di tutte le richieste, filtrabile per dipendente e mese, con
  stato (valida / respinta) e dettaglio espandibile.
- **Riepilogo mensile**: totali esente/imponibile per dipendente e mese, con barra di
  utilizzo del plafond mensile (1.200 €/mese fino al 31/12/2025, 1.400 €/mese dal 01/01/2026).
- **Normativa vigente**: massimali e regole applicati dal sistema, con dettaglio dei
  due regimi (Circolare MEF n. 41/2024 previgente e Circolare MEF n. 18/2026 vigente).

## Normativa applicata

Il sistema implementa la **Circolare MEF n. 18/2026** con regime transitorio:

| Categoria | Fino al 31/12/2025 (41/2024) | Dal 01/01/2026 (18/2026) |
|---|---|---|
| Trasferta Italia | 46,48 €/g | 50,00 €/g |
| Trasferta estero | 77,47 €/g | 85,00 €/g (riduzione progressiva oltre 5 gg) |
| Rimborso pasto | 8,00 €/g | 10,00 €/g |
| Rimborso chilometrico | 0,42 €/km | 0,45 €/km |
| Rimborso alloggio | 150,00 €/notte | 170,00 €/notte |
| Lavoro agile | non previsto | 3,50 €/g (max 12 gg/mese) |
| **Plafond mensile** | **1.200,00 €** | **1.400,00 €** |

Regole aggiuntive (dal 01/01/2026):
- **Riduzione progressiva trasferte estere > 5 giorni**: tariffa piena fino al 5° giorno, −10% dal 6° al 10°, −20% oltre il 10°.
- **Incompatibilità lavoro agile / trasferta**: non rimborsabili nelle stesse giornate.
- **Data di sostenimento non futura**: richieste con data successiva alla data di presentazione vengono respinte.

## Requisiti

- Python 3.10 o superiore
- Nessun database e nessun servizio esterno: i dati sono salvati in `data/richieste.json`

## Avvio

```bash
python -m venv .venv
source .venv/bin/activate        # su Windows: .venv\Scripts\activate
pip install -r requirements.txt
flask --app src.app run
```

L'applicazione è raggiungibile su <http://127.0.0.1:5000>.

## Test

```bash
pytest
```

## Struttura del progetto

```
src/
├── app.py          # routes Flask
├── rules.py        # parametri normativi vigenti (massimali, plafond)
├── calculator.py   # calcolo quota esente / quota imponibile
├── validator.py    # regole di validazione delle richieste
├── storage.py      # persistenza su file JSON
├── templates/      # pagine HTML (Jinja)
└── static/         # CSS e JavaScript
data/
└── richieste.json  # archivio delle richieste
tests/              # test pytest (calcolo, validazione, routes)
```
