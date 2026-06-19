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


# ---------------------------------------------------------------------------
# Step 8 – giornate_coperte
# ---------------------------------------------------------------------------


def test_giornate_coperte_trasferta_intervallo():
    """Trasferta_italia di 5 giorni → insieme delle 5 date consecutive."""
    richiesta = {"categoria": "trasferta_italia", "data": "2026-03-02", "giorni": 5}
    risultato = storage.giornate_coperte(richiesta)
    assert risultato == {"2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-06"}


def test_giornate_coperte_lavoro_agile():
    """Lavoro_agile di 3 giorni → insieme delle 3 date consecutive dalla data di inizio."""
    richiesta = {"categoria": "lavoro_agile", "data": "2026-03-06", "giorni": 3}
    risultato = storage.giornate_coperte(richiesta)
    assert risultato == {"2026-03-06", "2026-03-07", "2026-03-08"}


def test_giornate_coperte_singolo_giorno():
    """Trasferta con giorni=1 → insieme con la sola data di inizio."""
    richiesta = {"categoria": "trasferta_italia", "data": "2026-03-02", "giorni": 1}
    risultato = storage.giornate_coperte(richiesta)
    assert risultato == {"2026-03-02"}


def test_giornate_coperte_attraverso_fine_mese():
    """Trasferta che attraversa fine febbraio 2026 (anno non bisestile) → date corrette."""
    richiesta = {"categoria": "trasferta_italia", "data": "2026-02-27", "giorni": 3}
    risultato = storage.giornate_coperte(richiesta)
    assert risultato == {"2026-02-27", "2026-02-28", "2026-03-01"}


def test_giornate_coperte_categoria_non_a_giornate():
    """Alloggio (categoria non a giornate) → insieme con la sola data."""
    richiesta = {"categoria": "alloggio", "data": "2026-03-10", "notti": 3}
    risultato = storage.giornate_coperte(richiesta)
    assert risultato == {"2026-03-10"}


def test_giornate_coperte_overlap_caso_6_5():
    """L'intersezione tra trasferta_italia 02-06/03 e lavoro_agile 06-08/03 è {"2026-03-06"}.

    Preludio al Caso 6.5: la sovrapposizione del 6 marzo è la giornata che
    rende le due richieste incompatibili.
    """
    trasferta = {"categoria": "trasferta_italia", "data": "2026-03-02", "giorni": 5}
    agile = {"categoria": "lavoro_agile", "data": "2026-03-06", "giorni": 3}
    giorni_trasferta = storage.giornate_coperte(trasferta)
    giorni_agile = storage.giornate_coperte(agile)
    assert giorni_trasferta & giorni_agile == {"2026-03-06"}
