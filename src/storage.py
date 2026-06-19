"""Persistenza delle richieste su file JSON."""

import json
from datetime import date, timedelta
from pathlib import Path

from src import rules

PERCORSO_DATI = Path(__file__).resolve().parent.parent / "data" / "richieste.json"


def carica():
    if not PERCORSO_DATI.exists():
        return []
    with open(PERCORSO_DATI, encoding="utf-8") as f:
        return json.load(f)


def salva(richieste):
    PERCORSO_DATI.parent.mkdir(parents=True, exist_ok=True)
    with open(PERCORSO_DATI, "w", encoding="utf-8") as f:
        json.dump(richieste, f, ensure_ascii=False, indent=2)


def prossimo_id(richieste):
    return max((r["id"] for r in richieste), default=0) + 1


def mese(richiesta):
    """Mese di riferimento di una richiesta, nel formato AAAA-MM."""
    return richiesta["data"][:7]


def esente_riconosciuta_nel_mese(richieste, dipendente, mese_riferimento):
    """Somma delle quote esenti delle richieste valide del dipendente nel mese."""
    totale = sum(
        r["quota_esente"]
        for r in richieste
        if r["dipendente"] == dipendente
        and r["stato"] == "valida"
        and mese(r) == mese_riferimento
    )
    return round(totale, 2)


def giornate_coperte(richiesta):
    """Insieme delle date ISO coperte da una richiesta.

    Per le categorie a giornate restituisce l'intervallo continuo di
    ``giorni`` date a partire da ``data``; per tutte le altre categorie
    restituisce un insieme con la sola data della richiesta.
    """
    data_inizio = date.fromisoformat(richiesta["data"])
    if richiesta["categoria"] in rules.CATEGORIE_A_GIORNATE:
        giorni = richiesta["giorni"]
        return {(data_inizio + timedelta(days=i)).isoformat() for i in range(giorni)}
    return {richiesta["data"]}


def giornate_agili_nel_mese(richieste, dipendente, mese_riferimento):
    """Somma dei giorni delle richieste valide di lavoro_agile del dipendente nel mese."""
    return sum(
        r["giorni"]
        for r in richieste
        if r["dipendente"] == dipendente
        and r["stato"] == "valida"
        and r["categoria"] == "lavoro_agile"
        and mese(r) == mese_riferimento
    )
