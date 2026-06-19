"""Parametri normativi vigenti per il calcolo dei rimborsi spese.

Fonte principale: Circolare MEF n. 18/2026, in vigore dal 01/01/2026.
Regime transitorio: le richieste con data di sostenimento fino al 31/12/2025
applicano i parametri della Circolare MEF n. 41/2024 (``MASSIMALI_2025``);
dal 01/01/2026 si applicano i parametri aggiornati (``MASSIMALI_2026``).
La funzione ``parametri_per_data(data)`` seleziona il set corretto.
"""

MASSIMALI_2025 = {
    "giornalieri": {
        "trasferta_italia": 46.48,
        "trasferta_estero": 77.47,
        "pasto": 8.00,
    },
    "km": 0.42,
    "notte": 150.00,
    "plafond": 1200.00,
}

MASSIMALI_2026 = {
    "giornalieri": {
        "trasferta_italia": 50.00,
        "trasferta_estero": 85.00,
        "pasto": 10.00,
        "lavoro_agile": 3.50,
    },
    "km": 0.45,
    "notte": 170.00,
    "plafond": 1400.00,
}

SOGLIA_REGIME_2026 = "2026-01-01"

# Riduzione progressiva delle trasferte estere oltre i 5 giorni (Sez. 4 Circolare MEF 18/2026).
# Ogni scaglione: (giorni_della_fascia, tariffa_giornaliera).
#   - fino a 5 giorni: tariffa piena 85,00 €/g
#   - dal 6º al 10º giorno: ridotta del 10% -> 76,50 €/g
#   - oltre il 10º giorno: ridotta del 20% -> 68,00 €/g (fascia illimitata)
_TARIFFA_ESTERO_2026 = MASSIMALI_2026["giornalieri"]["trasferta_estero"]
FASCE_ESTERO_2026 = (
    (5, round(_TARIFFA_ESTERO_2026, 2)),
    (5, round(_TARIFFA_ESTERO_2026 * 0.90, 2)),
    (None, round(_TARIFFA_ESTERO_2026 * 0.80, 2)),
)


def parametri_per_data(data):
    """Restituisce il set di massimali vigente alla data di sostenimento.

    La data e' una stringa ISO ``AAAA-MM-GG``: prima della soglia 2026
    si applicano i parametri previgenti (41/2024), dalla soglia in poi
    quelli aggiornati (18/2026).
    """
    if data < SOGLIA_REGIME_2026:
        return MASSIMALI_2025
    return MASSIMALI_2026


# Alias delle costanti previgenti, derivati dal set 2025: mantengono
# invariato il comportamento dei chiamanti finche' non migrano (Step 2/3).
MASSIMALI_GIORNALIERI = MASSIMALI_2025["giornalieri"]
MASSIMALE_KM = MASSIMALI_2025["km"]
MASSIMALE_NOTTE = MASSIMALI_2025["notte"]
PLAFOND_MENSILE = MASSIMALI_2025["plafond"]

CATEGORIE = {
    "trasferta_italia": "Trasferta in Italia",
    "trasferta_estero": "Trasferta all'estero",
    "pasto": "Rimborso pasto",
    "chilometrico": "Rimborso chilometrico",
    "alloggio": "Rimborso alloggio",
    "lavoro_agile": "Lavoro agile (home office)",
}

CATEGORIE_A_GIORNATE = ("trasferta_italia", "trasferta_estero", "pasto", "lavoro_agile")

# Numero massimo di giornate di lavoro agile rimborsabili nel mese (Sez. 7 Circolare MEF 18/2026).
CAP_GIORNATE_AGILI_MESE = 12

RIFERIMENTO_NORMATIVO = "Circolare MEF n. 18/2026 (regime transitorio: 41/2024 fino al 31/12/2025)"
