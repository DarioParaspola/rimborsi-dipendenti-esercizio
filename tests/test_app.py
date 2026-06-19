import pytest
from datetime import date

from src import storage
from src.app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "PERCORSO_DATI", tmp_path / "richieste.json")
    app.config["TESTING"] = True
    return app.test_client()


def nuova_richiesta_pasto(client, **campi):
    dati = {
        "dipendente": "Maria Rossi",
        "data": "2025-10-06",
        "categoria": "pasto",
        "importo": "24.00",
        "giorni": "3",
    }
    dati.update(campi)
    return client.post("/nuova", data=dati)


def test_home_reindirizza_a_elenco(client):
    risposta = client.get("/")
    assert risposta.status_code == 302
    assert "/richieste" in risposta.headers["Location"]


def test_pagine_principali_raggiungibili(client):
    for percorso in ("/richieste", "/nuova", "/riepilogo", "/normativa"):
        assert client.get(percorso).status_code == 200


def test_registrazione_richiesta_valida(client):
    risposta = nuova_richiesta_pasto(client)
    assert risposta.status_code == 200
    assert "registrata" in risposta.get_data(as_text=True)

    richieste = storage.carica()
    assert len(richieste) == 1
    assert richieste[0]["stato"] == "valida"
    assert richieste[0]["quota_esente"] == 24.0
    assert richieste[0]["quota_imponibile"] == 0.0


def test_registrazione_richiesta_respinta(client):
    risposta = nuova_richiesta_pasto(client, importo="-10")
    assert "respinta" in risposta.get_data(as_text=True)
    assert "importo non positivo" in risposta.get_data(as_text=True)

    richieste = storage.carica()
    assert richieste[0]["stato"] == "respinta"
    assert richieste[0]["quota_esente"] == 0.0


def test_eccedenza_oltre_massimale_diventa_imponibile(client):
    nuova_richiesta_pasto(client, importo="30.00", giorni="3")
    richieste = storage.carica()
    assert richieste[0]["quota_esente"] == 24.0
    assert richieste[0]["quota_imponibile"] == 6.0


def test_plafond_mensile_condiviso_tra_richieste(client):
    nuova_richiesta_pasto(
        client, categoria="alloggio", notti="8", importo="1150.00", giorni=""
    )
    nuova_richiesta_pasto(client, importo="80.00", giorni="10")
    richieste = storage.carica()
    assert richieste[0]["quota_esente"] == 1150.0
    # Capienza residua: 1200 - 1150 = 50, quindi del pasto sono esenti solo 50.
    assert richieste[1]["quota_esente"] == 50.0
    assert richieste[1]["quota_imponibile"] == 30.0


def test_elenco_filtra_per_dipendente(client):
    nuova_richiesta_pasto(client, dipendente="Maria Rossi")
    nuova_richiesta_pasto(client, dipendente="Luca Bianchi")
    testo = client.get("/richieste?dipendente=Luca+Bianchi").get_data(as_text=True)
    assert "Luca Bianchi" in testo
    assert "Maria Rossi" not in testo.split("</thead>")[1].split("Clicca")[0]


def test_riepilogo_mostra_totali(client):
    nuova_richiesta_pasto(client)
    nuova_richiesta_pasto(client, importo="16.00", giorni="2")
    testo = client.get("/riepilogo").get_data(as_text=True)
    assert "Maria Rossi" in testo
    assert "40.00" in testo


def test_normativa_mostra_massimali_vigenti(client):
    testo = client.get("/normativa").get_data(as_text=True)
    assert "46.48" in testo
    assert "77.47" in testo
    assert "1200.00" in testo


# ---------------------------------------------------------------------------
# Step 3 – percentuale plafond nel riepilogo calcolata sul plafond del mese
# I test sono ROSSI finché la route /riepilogo non chiama
# parametri_per_data(mese + "-01")["plafond"] invece di rules.PLAFOND_MENSILE.
# ---------------------------------------------------------------------------


def test_riepilogo_percentuale_plafond_2026_usa_plafond_1400(client):
    """Riga 2026: esente=700, plafond=1400 → percentuale attesa 50%.

    Con il codice attuale (PLAFOND_MENSILE=1200 fisso) la route restituisce
    58% invece di 50%, rendendo questo test ROSSO.
    """
    # alloggio 2026: massimale 170×5=850, importo 700 < 850 → esente=700
    nuova_richiesta_pasto(
        client,
        dipendente="Marco Verdi",
        data="2026-03-10",
        categoria="alloggio",
        notti="5",
        importo="700.00",
        giorni="",
    )
    testo = client.get("/riepilogo").get_data(as_text=True)
    assert "50%" in testo


def test_riepilogo_percentuale_plafond_2025_usa_plafond_1200(client):
    """Riga 2025: esente=700, plafond=1200 → percentuale attesa 58%.

    Questo test verifica che la logica per le righe 2025 non regredisca
    quando Step 3 introduce il plafond per-data: 58% deve restare 58%.
    """
    # alloggio 2025: massimale 150×5=750, importo 700 < 750 → esente=700
    nuova_richiesta_pasto(
        client,
        dipendente="Anna Neri",
        data="2025-03-10",
        categoria="alloggio",
        notti="5",
        importo="700.00",
        giorni="",
    )
    testo = client.get("/riepilogo").get_data(as_text=True)
    assert "58%" in testo


# ---------------------------------------------------------------------------
# Step 4 – data di sostenimento non futura + campo data_presentazione
# Questi test sono ROSSI finché _registra() non implementa i controlli.
# ---------------------------------------------------------------------------


def test_richiesta_data_futura_respinta(client):
    """Richiesta con data futura: stato respinta, motivazione esatta, esente=0."""
    risposta = nuova_richiesta_pasto(client, data="2099-01-01")
    testo = risposta.get_data(as_text=True)
    assert "respinta" in testo
    assert "data di sostenimento futura" in testo

    richieste = storage.carica()
    assert richieste[0]["stato"] == "respinta"
    assert richieste[0]["quota_esente"] == 0.0


def test_data_presentazione_registrata(client):
    """Richiesta valida: il record salvato contiene data_presentazione = oggi."""
    nuova_richiesta_pasto(client)  # data="2025-10-06", passata
    richieste = storage.carica()
    assert richieste[0]["data_presentazione"] == date.today().isoformat()


# ---------------------------------------------------------------------------
# Step 6 – categoria lavoro_agile / home office (Circolare MEF 18/2026)
# Questi test sono ROSSI finché:
#   - "lavoro_agile" non è in rules.CATEGORIE
#   - calculator.calcola non accetta giornate_agili_gia=
#   - _registra() non propaga giornate_agili_gia a calculator.calcola
#   - storage.giornate_agili_nel_mese() non è chiamata da _registra()
# ---------------------------------------------------------------------------


def test_lavoro_agile_2026_registrata(client):
    """Caso 6.4: lavoro_agile 2026-03-10, 15 gg, 52,50 → esente 42,00, imponibile 10,50."""
    risposta = nuova_richiesta_pasto(
        client,
        categoria="lavoro_agile",
        data="2026-03-10",
        giorni="15",
        importo="52.50",
    )
    assert "registrata" in risposta.get_data(as_text=True)

    richieste = storage.carica()
    assert richieste[0]["stato"] == "valida"
    assert richieste[0]["quota_esente"] == 42.00
    assert richieste[0]["quota_imponibile"] == 10.50


def test_lavoro_agile_2025_respinta_categoria_non_riconosciuta(client):
    """lavoro_agile con data 2025 → respinta con motivazione 'categoria non riconosciuta'."""
    risposta = nuova_richiesta_pasto(
        client,
        categoria="lavoro_agile",
        data="2025-12-10",
        giorni="5",
        importo="17.50",
    )
    testo = risposta.get_data(as_text=True)
    assert "respinta" in testo
    assert "categoria non riconosciuta" in testo

    richieste = storage.carica()
    assert richieste[0]["stato"] == "respinta"
    assert richieste[0]["quota_esente"] == 0.0


def test_cap_12_giornate_condiviso_nel_mese(client):
    """Due richieste lavoro_agile nello stesso mese: il cap 12 è condiviso.

    Prima: 8 gg, importo 28,00 → esente 28,00 (8 × 3,50 = 28,00).
    Seconda: 6 gg, importo 21,00 → cap residuo 12-8=4 → massimale 14,00 →
    esente 14,00, imponibile 7,00.
    """
    nuova_richiesta_pasto(
        client,
        categoria="lavoro_agile",
        data="2026-03-10",
        giorni="8",
        importo="28.00",
    )
    nuova_richiesta_pasto(
        client,
        categoria="lavoro_agile",
        data="2026-03-15",
        giorni="6",
        importo="21.00",
    )
    richieste = storage.carica()
    assert richieste[0]["quota_esente"] == 28.00
    assert richieste[0]["quota_imponibile"] == 0.00
    assert richieste[1]["quota_esente"] == 14.00
    assert richieste[1]["quota_imponibile"] == 7.00
