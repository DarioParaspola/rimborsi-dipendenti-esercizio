from datetime import date

from src import validator


def richiesta(**campi):
    base = {
        "dipendente": "Maria Rossi",
        "data": "2025-10-06",
        "categoria": "pasto",
        "importo": 10.0,
        "giorni": 1,
        "km": None,
        "notti": None,
    }
    base.update(campi)
    return base


def test_richiesta_valida():
    assert validator.valida(richiesta()) == (True, "")


def test_dipendente_mancante():
    ok, motivazione = validator.valida(richiesta(dipendente=""))
    assert not ok
    assert motivazione == "dipendente mancante"


def test_categoria_non_riconosciuta():
    ok, motivazione = validator.valida(richiesta(categoria="parcheggio"))
    assert not ok
    assert motivazione == "categoria non riconosciuta"


def test_importo_zero():
    ok, motivazione = validator.valida(richiesta(importo=0))
    assert not ok
    assert motivazione == "importo non positivo"


def test_importo_negativo():
    ok, motivazione = validator.valida(richiesta(importo=-5.0))
    assert not ok
    assert motivazione == "importo non positivo"


def test_importo_mancante():
    ok, motivazione = validator.valida(richiesta(importo=None))
    assert not ok
    assert motivazione == "importo non positivo"


def test_data_mancante():
    ok, motivazione = validator.valida(richiesta(data=""))
    assert not ok
    assert motivazione == "data mancante o non valida"


def test_data_non_valida():
    ok, motivazione = validator.valida(richiesta(data="06/10/2025"))
    assert not ok
    assert motivazione == "data mancante o non valida"


def test_giornate_mancanti_per_trasferta():
    ok, motivazione = validator.valida(
        richiesta(categoria="trasferta_italia", giorni=None)
    )
    assert not ok
    assert motivazione == "numero di giornate non valido"


def test_giornate_zero_per_pasto():
    ok, motivazione = validator.valida(richiesta(categoria="pasto", giorni=0))
    assert not ok
    assert motivazione == "numero di giornate non valido"


def test_chilometri_non_validi():
    ok, motivazione = validator.valida(
        richiesta(categoria="chilometrico", km=0)
    )
    assert not ok
    assert motivazione == "numero di chilometri non valido"


def test_notti_non_valide():
    ok, motivazione = validator.valida(
        richiesta(categoria="alloggio", notti=None)
    )
    assert not ok
    assert motivazione == "numero di notti non valido"


def test_chilometrico_valido():
    assert validator.valida(
        richiesta(categoria="chilometrico", km=120, giorni=None)
    ) == (True, "")


def test_alloggio_valido():
    assert validator.valida(
        richiesta(categoria="alloggio", notti=3, giorni=None)
    ) == (True, "")


# ---------------------------------------------------------------------------
# Step 4 – data di sostenimento non futura
# Questi test sono ROSSI finché valida() non accetta il parametro oggi=
# ---------------------------------------------------------------------------


def test_data_futura_respinta():
    """Data successiva a oggi → respinta con motivazione esatta."""
    ok, motivazione = validator.valida(richiesta(data="2026-06-20"), oggi=date(2026, 6, 19))
    assert not ok
    assert motivazione == "data di sostenimento futura"


def test_data_odierna_valida():
    """Data uguale a oggi → valida (il giorno stesso è ammesso)."""
    ok, motivazione = validator.valida(richiesta(data="2026-06-19"), oggi=date(2026, 6, 19))
    assert ok
    assert motivazione == ""


def test_data_passata_valida():
    """Data nel passato → valida."""
    ok, motivazione = validator.valida(richiesta(data="2026-06-01"), oggi=date(2026, 6, 19))
    assert ok
    assert motivazione == ""


def test_data_malformata_resta_data_non_valida():
    """Data malformata: il controllo formato precede quello data-futura."""
    ok, motivazione = validator.valida(richiesta(data="20/06/2026"), oggi=date(2026, 6, 19))
    assert not ok
    assert motivazione == "data mancante o non valida"


# ---------------------------------------------------------------------------
# Step 6 – categoria lavoro_agile / home office (Sez. 7 Circolare MEF 18/2026)
# Questi test sono ROSSI finché:
#   - "lavoro_agile" non è in rules.CATEGORIE
#   - valida() non rifiuta lavoro_agile con data < 2026-01-01
# ---------------------------------------------------------------------------


def test_lavoro_agile_2026_valido():
    """lavoro_agile con data 2026 e giorni > 0 → valida."""
    ok, motivazione = validator.valida(
        richiesta(categoria="lavoro_agile", data="2026-03-10", giorni=5),
        oggi=date(2026, 6, 19),
    )
    assert ok
    assert motivazione == ""


def test_lavoro_agile_2025_respinta_categoria_non_riconosciuta():
    """lavoro_agile con data 2025 non è ammessa (Sez. 7): categoria non riconosciuta."""
    ok, motivazione = validator.valida(
        richiesta(categoria="lavoro_agile", data="2025-12-10", giorni=5),
        oggi=date(2026, 6, 19),
    )
    assert not ok
    assert motivazione == "categoria non riconosciuta"


def test_lavoro_agile_giorni_zero_non_valido():
    """lavoro_agile con giorni=0 → numero di giornate non valido."""
    ok, motivazione = validator.valida(
        richiesta(categoria="lavoro_agile", data="2026-03-10", giorni=0),
        oggi=date(2026, 6, 19),
    )
    assert not ok
    assert motivazione == "numero di giornate non valido"
