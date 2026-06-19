"""Test per le funzioni di aggregazione in storage.py.

Step 5 – giornate_agili_nel_mese: somma dei giorni delle richieste
valide di categoria 'lavoro_agile' di un dipendente in un mese.
La funzione non è ancora implementata → i test devono essere ROSSI
(AttributeError) finché l'implementazione non viene aggiunta.
"""

from src import storage


# ---------------------------------------------------------------------------
# Fixtures / costruttori locali
# ---------------------------------------------------------------------------


def richiesta_agile(dipendente="Mario Bianchi", data="2026-03-10", giorni=4, stato="valida"):
    """Restituisce un dict-richiesta minimale di categoria lavoro_agile."""
    return {
        "dipendente": dipendente,
        "data": data,
        "categoria": "lavoro_agile",
        "giorni": giorni,
        "stato": stato,
        "quota_esente": 0.0,
        "quota_imponibile": 0.0,
    }


def richiesta_pasto(dipendente="Mario Bianchi", data="2026-03-15", giorni=2, stato="valida"):
    """Restituisce un dict-richiesta minimale di categoria pasto."""
    return {
        "dipendente": dipendente,
        "data": data,
        "categoria": "pasto",
        "giorni": giorni,
        "stato": stato,
        "quota_esente": 0.0,
        "quota_imponibile": 0.0,
    }


# ---------------------------------------------------------------------------
# Step 5 – giornate_agili_nel_mese
# ---------------------------------------------------------------------------


def test_somma_giornate_agili_valide_nel_mese():
    """Due richieste lavoro_agile valide dello stesso dipendente nello stesso mese → somma i giorni."""
    richieste = [
        richiesta_agile(giorni=8, data="2026-03-05"),
        richiesta_agile(giorni=4, data="2026-03-20"),
    ]
    risultato = storage.giornate_agili_nel_mese(richieste, "Mario Bianchi", "2026-03")
    assert risultato == 12


def test_esclude_richieste_respinte():
    """Una richiesta lavoro_agile con stato='respinta' non contribuisce alla somma."""
    richieste = [
        richiesta_agile(giorni=8, data="2026-03-05", stato="valida"),
        richiesta_agile(giorni=4, data="2026-03-12", stato="respinta"),
    ]
    risultato = storage.giornate_agili_nel_mese(richieste, "Mario Bianchi", "2026-03")
    assert risultato == 8


def test_esclude_altre_categorie():
    """Una richiesta di categoria 'pasto' valida non viene contata, anche se ha 'giorni'."""
    richieste = [
        richiesta_agile(giorni=6, data="2026-03-10"),
        richiesta_pasto(giorni=3, data="2026-03-11"),
    ]
    risultato = storage.giornate_agili_nel_mese(richieste, "Mario Bianchi", "2026-03")
    assert risultato == 6


def test_esclude_altro_dipendente():
    """Le giornate di un altro dipendente non vengono conteggiate."""
    richieste = [
        richiesta_agile(dipendente="Mario Bianchi", giorni=5, data="2026-03-08"),
        richiesta_agile(dipendente="Laura Verdi", giorni=10, data="2026-03-09"),
    ]
    risultato = storage.giornate_agili_nel_mese(richieste, "Mario Bianchi", "2026-03")
    assert risultato == 5


def test_esclude_altro_mese():
    """Una richiesta agile dello stesso dipendente ma in un mese diverso non viene contata."""
    richieste = [
        richiesta_agile(giorni=6, data="2026-03-10"),   # mese target: 2026-03
        richiesta_agile(giorni=8, data="2026-02-20"),   # mese precedente: 2026-02
    ]
    risultato = storage.giornate_agili_nel_mese(richieste, "Mario Bianchi", "2026-03")
    assert risultato == 6


def test_zero_se_nessuna_richiesta_agile():
    """Lista senza alcuna richiesta lavoro_agile → restituisce 0."""
    richieste = [
        richiesta_pasto(giorni=5, data="2026-03-14"),
    ]
    risultato = storage.giornate_agili_nel_mese(richieste, "Mario Bianchi", "2026-03")
    assert risultato == 0
