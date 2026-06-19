"""Parametri normativi vigenti per il calcolo dei rimborsi spese.

Fonte: Circolare MEF n. 41/2024, in vigore per l'anno 2025.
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

RIFERIMENTO_NORMATIVO = "Circolare MEF n. 41/2024"
