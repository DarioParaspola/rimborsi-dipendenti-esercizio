"""Test del modulo src/incompatibilita.py (Sez. 5 / Caso 6.5 – Circolare MEF 18/2026).

Questi test sono ROSSI finché src/incompatibilita.py non esiste e non implementa
la funzione verifica(richiesta, richieste_esistenti) -> (ok, motivazione).
"""

import pytest

# Il modulo non esiste ancora: l'ImportError è il motivo atteso di rosso.
from src import incompatibilita


# ---------------------------------------------------------------------------
# Helper: costruisce una richiesta minimal con i campi necessari.
# ---------------------------------------------------------------------------

def _richiesta(
    categoria,
    data,
    giorni,
    importo=50.0,
    dipendente="Mario Bianchi",
    stato="valida",
):
    """Richiesta dict minimale per i test di incompatibilità."""
    return {
        "id": 1,
        "dipendente": dipendente,
        "data": data,
        "categoria": categoria,
        "giorni": giorni,
        "importo": importo,
        "km": None,
        "notti": None,
        "stato": stato,
        "quota_esente": importo if stato == "valida" else 0.0,
        "quota_imponibile": 0.0 if stato == "valida" else importo,
        "motivazione": "",
        "data_presentazione": "2026-03-01",
        "dettaglio": None,
    }


# ---------------------------------------------------------------------------
# Casi di non-incompatibilità: verifica deve restituire (True, "").
# ---------------------------------------------------------------------------


def test_nessun_overlap_agile_e_trasferta_italia_ok():
    """lavoro_agile e trasferta_italia su date non sovrapposte → (True, '')."""
    agile = _richiesta("lavoro_agile", data="2026-03-10", giorni=3)
    trasferta = _richiesta("trasferta_italia", data="2026-03-14", giorni=3)
    ok, motivazione = incompatibilita.verifica(agile, [trasferta])
    assert ok is True
    assert motivazione == ""


def test_nessuna_richiesta_esistente_agile_ok():
    """lavoro_agile, lista vuota di richieste esistenti → (True, '')."""
    agile = _richiesta("lavoro_agile", data="2026-03-10", giorni=5)
    ok, motivazione = incompatibilita.verifica(agile, [])
    assert ok is True
    assert motivazione == ""


def test_categoria_pasto_non_soggetta_a_incompatibilita():
    """Categoria pasto non è né agile né trasferta: verifica non si applica → (True, '')."""
    pasto = _richiesta("pasto", data="2026-03-10", giorni=3)
    trasferta = _richiesta("trasferta_italia", data="2026-03-10", giorni=3)
    ok, motivazione = incompatibilita.verifica(pasto, [trasferta])
    assert ok is True
    assert motivazione == ""


def test_trasferta_pre_2026_non_soggetta_a_incompatibilita():
    """trasferta_italia con data < 2026-01-01: regola non si applica → (True, '')."""
    trasferta_2025 = _richiesta("trasferta_italia", data="2025-12-10", giorni=3)
    agile = _richiesta("lavoro_agile", data="2025-12-10", giorni=3)
    ok, motivazione = incompatibilita.verifica(trasferta_2025, [agile])
    assert ok is True
    assert motivazione == ""


def test_richiesta_esistente_respinta_non_produce_incompatibilita():
    """trasferta_italia respinta non blocca un agile sovrapposto → (True, '')."""
    trasferta_respinta = _richiesta(
        "trasferta_italia", data="2026-03-06", giorni=3, stato="respinta"
    )
    agile = _richiesta("lavoro_agile", data="2026-03-06", giorni=3)
    ok, motivazione = incompatibilita.verifica(agile, [trasferta_respinta])
    assert ok is True
    assert motivazione == ""


def test_agile_respinto_non_produce_incompatibilita_per_trasferta_successiva():
    """lavoro_agile respinto non blocca una trasferta_italia sovrapposta → (True, '')."""
    agile_respinto = _richiesta(
        "lavoro_agile", data="2026-03-10", giorni=3, stato="respinta"
    )
    trasferta = _richiesta("trasferta_italia", data="2026-03-10", giorni=3)
    ok, motivazione = incompatibilita.verifica(trasferta, [agile_respinto])
    assert ok is True
    assert motivazione == ""


def test_trasferta_estero_pre_2026_non_soggetta():
    """trasferta_estero con data 2025 non è soggetta alla regola → (True, '')."""
    trasferta_estero_2025 = _richiesta("trasferta_estero", data="2025-11-05", giorni=3)
    agile = _richiesta("lavoro_agile", data="2025-11-05", giorni=3)
    ok, motivazione = incompatibilita.verifica(trasferta_estero_2025, [agile])
    assert ok is True
    assert motivazione == ""


def test_dipendente_diverso_non_produce_incompatibilita():
    """Overlap di date ma dipendenti diversi → non si applica → (True, '')."""
    agile_altro = _richiesta(
        "lavoro_agile", data="2026-03-06", giorni=3, dipendente="Anna Neri"
    )
    trasferta = _richiesta(
        "trasferta_italia", data="2026-03-06", giorni=3, dipendente="Mario Bianchi"
    )
    ok, motivazione = incompatibilita.verifica(trasferta, [agile_altro])
    assert ok is True
    assert motivazione == ""


# ---------------------------------------------------------------------------
# Casi di incompatibilità: verifica deve restituire (False, "incompatibilità lavoro agile / trasferta").
# ---------------------------------------------------------------------------

MOTIVAZIONE_ATTESA = "incompatibilità lavoro agile / trasferta"


def test_caso_6_5_agile_sovrapposto_a_trasferta_italia_respinto():
    """Caso 6.5 – lavoro_agile 06-08/03/2026 vs trasferta_italia valida 02-06/03/2026.

    La giornata 06/03/2026 è coperta da entrambe → incompatibilità.
    """
    trasferta = _richiesta("trasferta_italia", data="2026-03-02", giorni=5)
    agile = _richiesta("lavoro_agile", data="2026-03-06", giorni=3)
    ok, motivazione = incompatibilita.verifica(agile, [trasferta])
    assert ok is False
    assert motivazione == MOTIVAZIONE_ATTESA


def test_trasferta_italia_sovrapposta_ad_agile_valido_respinta():
    """trasferta_italia 2026 sovrapposta a lavoro_agile valido → incompatibilità."""
    agile = _richiesta("lavoro_agile", data="2026-03-10", giorni=5)
    trasferta = _richiesta("trasferta_italia", data="2026-03-12", giorni=3)
    ok, motivazione = incompatibilita.verifica(trasferta, [agile])
    assert ok is False
    assert motivazione == MOTIVAZIONE_ATTESA


def test_trasferta_estero_2026_sovrapposta_ad_agile_respinta():
    """trasferta_estero 2026 sovrapposta a lavoro_agile valido → incompatibilità."""
    agile = _richiesta("lavoro_agile", data="2026-04-01", giorni=5)
    trasferta = _richiesta("trasferta_estero", data="2026-04-03", giorni=3)
    ok, motivazione = incompatibilita.verifica(trasferta, [agile])
    assert ok is False
    assert motivazione == MOTIVAZIONE_ATTESA


def test_overlap_solo_primo_giorno():
    """Overlap esattamente su un giorno solo → incompatibilità (basta >= 1 giorno)."""
    trasferta = _richiesta("trasferta_italia", data="2026-03-01", giorni=3)
    # trasferta copre: 01, 02, 03 marzo
    # agile copre: 03, 04, 05 marzo → overlap: solo 03/03/2026
    agile = _richiesta("lavoro_agile", data="2026-03-03", giorni=3)
    ok, motivazione = incompatibilita.verifica(agile, [trasferta])
    assert ok is False
    assert motivazione == MOTIVAZIONE_ATTESA


def test_motivazione_e_esattamente_la_stringa_attesa():
    """La motivazione deve essere ESATTAMENTE la stringa senza variazioni."""
    trasferta = _richiesta("trasferta_italia", data="2026-03-10", giorni=2)
    agile = _richiesta("lavoro_agile", data="2026-03-10", giorni=2)
    _, motivazione = incompatibilita.verifica(agile, [trasferta])
    assert motivazione == "incompatibilità lavoro agile / trasferta"


def test_overlap_con_trasferta_estero_2026():
    """Caso esplicito: agile sovrapposto a trasferta_estero 2026 → incompatibilità."""
    trasferta_estero = _richiesta("trasferta_estero", data="2026-05-05", giorni=6)
    agile = _richiesta("lavoro_agile", data="2026-05-08", giorni=4)
    ok, motivazione = incompatibilita.verifica(agile, [trasferta_estero])
    assert ok is False
    assert motivazione == MOTIVAZIONE_ATTESA


def test_piu_richieste_esistenti_almeno_una_sovrapposta():
    """Tra più richieste esistenti, basta che una sola sia incompatibile e sovrapposta."""
    trasferta_lontana = _richiesta("trasferta_italia", data="2026-02-01", giorni=3)
    trasferta_sovrapposta = _richiesta("trasferta_italia", data="2026-03-10", giorni=3)
    agile = _richiesta("lavoro_agile", data="2026-03-12", giorni=2)
    ok, motivazione = incompatibilita.verifica(agile, [trasferta_lontana, trasferta_sovrapposta])
    assert ok is False
    assert motivazione == MOTIVAZIONE_ATTESA


def test_lavoro_agile_pre_2026_non_attiva_incompatibilita():
    """L'incompatibilita' vale solo dal 2026: un lavoro_agile con data 2025
    non e' ostativo, anche se una trasferta valida copre lo stesso giorno (Sez. 5/7)."""
    agile = _richiesta("lavoro_agile", "2025-12-02", 3)
    trasferta = _richiesta("trasferta_italia", "2025-12-02", 5)
    assert incompatibilita.verifica(agile, [trasferta]) == (True, "")


def test_richiesta_esistente_non_valida_non_blocca():
    """Solo le richieste valide rilevano: una esistente con stato diverso da
    'valida' (es. annullata) non deve produrre incompatibilita'."""
    agile = _richiesta("lavoro_agile", "2026-03-06", 3)
    trasferta = _richiesta("trasferta_italia", "2026-03-06", 5, stato="annullata")
    assert incompatibilita.verifica(agile, [trasferta]) == (True, "")
