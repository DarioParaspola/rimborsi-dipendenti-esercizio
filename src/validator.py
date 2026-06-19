"""Regole di validazione delle richieste di rimborso."""

from datetime import date

from src import rules


def valida(richiesta, oggi=None):
    """Restituisce (True, "") se la richiesta è valida, altrimenti (False, motivazione)."""
    if oggi is None:
        oggi = date.today()

    if not richiesta.get("dipendente"):
        return False, "dipendente mancante"

    categoria = richiesta.get("categoria")
    if categoria not in rules.CATEGORIE:
        return False, "categoria non riconosciuta"

    importo = richiesta.get("importo")
    if importo is None or importo <= 0:
        return False, "importo non positivo"

    try:
        data_sostenimento = date.fromisoformat(richiesta.get("data") or "")
    except ValueError:
        return False, "data mancante o non valida"

    if data_sostenimento > oggi:
        return False, "data di sostenimento futura"

    if categoria == "lavoro_agile" and richiesta.get("data") < rules.SOGLIA_REGIME_2026:
        return False, "categoria non riconosciuta"

    if categoria in rules.CATEGORIE_A_GIORNATE:
        giorni = richiesta.get("giorni")
        if not giorni or giorni <= 0:
            return False, "numero di giornate non valido"

    if categoria == "chilometrico":
        km = richiesta.get("km")
        if not km or km <= 0:
            return False, "numero di chilometri non valido"

    if categoria == "alloggio":
        notti = richiesta.get("notti")
        if not notti or notti <= 0:
            return False, "numero di notti non valido"

    return True, ""
