"""Verifica dell'incompatibilità tra lavoro agile e trasferta (Sez. 5 / Caso 6.5 Circolare MEF 18/2026).

Modulo puro: usa solo ``storage`` per espandere le giornate coperte e la stdlib.
Una giornata di lavoro agile e una di trasferta non possono coesistere per lo
stesso dipendente: se le date si sovrappongono su almeno una giornata la nuova
richiesta è incompatibile con quella già registrata.
"""

from src import rules, storage

_TRASFERTE = ("trasferta_italia", "trasferta_estero")
MOTIVAZIONE_INCOMPATIBILITA = "incompatibilità lavoro agile / trasferta"


def verifica(richiesta, richieste_esistenti):
    """Verifica l'incompatibilità lavoro agile / trasferta per una richiesta 2026.

    La regola si applica solo se la richiesta in esame è ``lavoro_agile`` oppure
    una trasferta con data dal 2026-01-01 in poi. Confronta le giornate coperte
    con quelle delle richieste valide dello stesso dipendente nella categoria
    incompatibile: se c'è sovrapposizione su almeno una giornata restituisce
    ``(False, motivazione)``, altrimenti ``(True, "")``.
    """
    categoria = richiesta["categoria"]
    if categoria == "lavoro_agile":
        incompatibili = _TRASFERTE
    elif categoria in _TRASFERTE:
        if richiesta["data"] < rules.SOGLIA_REGIME_2026:
            return (True, "")
        incompatibili = ("lavoro_agile",)
    else:
        return (True, "")

    giornate_richiesta = storage.giornate_coperte(richiesta)
    for esistente in richieste_esistenti:
        if esistente["dipendente"] != richiesta["dipendente"]:
            continue
        if esistente["categoria"] not in incompatibili:
            continue
        if esistente["stato"] == "respinta":
            continue
        if giornate_richiesta & storage.giornate_coperte(esistente):
            return (False, MOTIVAZIONE_INCOMPATIBILITA)
    return (True, "")
