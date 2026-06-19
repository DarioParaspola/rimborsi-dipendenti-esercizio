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


# ---------------------------------------------------------------------------
# Step 9 – incompatibilità lavoro agile / trasferta (Sez. 5 / Caso 6.5 Circolare MEF 18/2026)
# Questi test sono ROSSI finché:
#   - src/incompatibilita.py non esiste
#   - app._registra() non invoca incompatibilita.verifica() e non risponde
#     con stato="respinta" / motivazione="incompatibilità lavoro agile / trasferta"
# ---------------------------------------------------------------------------


def nuova_richiesta_trasferta_italia(client, **campi):
    """Helper per POST /nuova con trasferta_italia 2026."""
    dati = {
        "dipendente": "Marco Verdi",
        "data": "2026-03-02",
        "categoria": "trasferta_italia",
        "importo": "250.00",
        "giorni": "5",
    }
    dati.update(campi)
    return client.post("/nuova", data=dati)


def nuova_richiesta_agile(client, **campi):
    """Helper per POST /nuova con lavoro_agile 2026."""
    dati = {
        "dipendente": "Marco Verdi",
        "data": "2026-03-06",
        "categoria": "lavoro_agile",
        "importo": "10.50",
        "giorni": "3",
    }
    dati.update(campi)
    return client.post("/nuova", data=dati)


def test_caso_6_5_seconda_richiesta_agile_respinta_per_incompatibilita(client):
    """Caso 6.5: trasferta_italia 02-06/03/2026 (5 gg) poi agile 06-08/03/2026 (3 gg).

    Il 06/03/2026 è coperto da entrambe → la seconda richiesta (agile) deve essere
    respinta con motivazione esatta, quota_esente=0, quota_imponibile=0.
    La prima richiesta deve restare valida.
    """
    # Prima richiesta: trasferta_italia 02/03/2026, 5 giorni → copre 02,03,04,05,06/03
    nuova_richiesta_trasferta_italia(client)
    # Seconda richiesta: lavoro_agile 06/03/2026, 3 giorni → copre 06,07,08/03 → overlap 06/03
    risposta = nuova_richiesta_agile(client)
    testo = risposta.get_data(as_text=True)
    assert "respinta" in testo
    assert "incompatibilità lavoro agile / trasferta" in testo

    richieste = storage.carica()
    assert len(richieste) == 2
    # Prima richiesta: valida
    assert richieste[0]["stato"] == "valida"
    # Seconda richiesta: respinta per incompatibilità
    assert richieste[1]["stato"] == "respinta"
    assert richieste[1]["motivazione"] == "incompatibilità lavoro agile / trasferta"
    assert richieste[1]["quota_esente"] == 0.0
    assert richieste[1]["quota_imponibile"] == 0.0


def test_caso_6_5_prima_trasferta_rimane_valida_dopo_respinta_agile(client):
    """Caso 6.5: la rispinta per incompatibilità non altera lo stato della trasferta preesistente."""
    nuova_richiesta_trasferta_italia(client)
    nuova_richiesta_agile(client)

    richieste = storage.carica()
    trasferta = richieste[0]
    assert trasferta["stato"] == "valida"
    assert trasferta["quota_esente"] > 0.0


def test_trasferta_respinta_non_blocca_agile_sovrapposto(client):
    """Una trasferta RESPINTA non deve produrre incompatibilità per un agile successivo.

    Se la prima trasferta è respinta (es. importo negativo), un agile con le stesse
    date NON deve essere respinto per incompatibilità.
    """
    # Trasferta con importo negativo → respinta da validator, non per incompatibilità
    nuova_richiesta_trasferta_italia(client, importo="-1.00")
    # Agile sulle stesse date
    risposta = nuova_richiesta_agile(client)
    testo = risposta.get_data(as_text=True)

    richieste = storage.carica()
    assert richieste[0]["stato"] == "respinta"
    # Il secondo record NON deve essere respinto per incompatibilità
    assert richieste[1]["stato"] == "valida"
    assert richieste[1]["quota_esente"] > 0.0
    assert richieste[1]["motivazione"] != "incompatibilità lavoro agile / trasferta"


def test_agile_senza_trasferte_nello_stesso_periodo_accettato(client):
    """lavoro_agile 2026 senza trasferte sovrapposte: deve essere accettato normalmente."""
    risposta = nuova_richiesta_agile(
        client, data="2026-04-01", giorni="5", importo="17.50"
    )
    testo = risposta.get_data(as_text=True)
    assert "registrata" in testo

    richieste = storage.carica()
    assert richieste[0]["stato"] == "valida"
    assert richieste[0]["quota_esente"] > 0.0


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


# ---------------------------------------------------------------------------
# Step 10 – pagina /normativa mostra entrambi i regimi e riferimento aggiornato
# Questo test è ROSSO finché:
#   - rules.RIFERIMENTO_NORMATIVO non contiene "18/2026"
#   - il template normativa.html non espone i massimali 2026
#     (trasferta italia 50.00, estero 85.00, pasto 10.00, agile 3.50 €/g cap 12 gg,
#      km 0.45, notte 170.00, plafond 1400.00)
# I valori 2025 devono restare visibili (regime previgente).
# ---------------------------------------------------------------------------


def test_normativa_mostra_entrambi_i_regimi_e_riferimento_18_2026(client):
    """Step 10 (rosso): GET /normativa deve esporre il riferimento 18/2026
    e i massimali di entrambi i regimi (2025 previgente + 2026 vigente).

    Valori oracolo letti da src/rules.py:
      MASSIMALI_2026: trasferta_italia=50.00, trasferta_estero=85.00,
                      pasto=10.00, lavoro_agile=3.50,
                      km=0.45, notte=170.00, plafond=1400.00
      CAP_GIORNATE_AGILI_MESE=12
      MASSIMALI_2025: trasferta_italia=46.48, trasferta_estero=77.47,
                      pasto=8.00, km=0.42, notte=150.00, plafond=1200.00
    """
    testo = client.get("/normativa").get_data(as_text=True)

    assert client.get("/normativa").status_code == 200

    # Riferimento normativo aggiornato
    assert "18/2026" in testo

    # Massimali regime 2026 (vigente)
    assert "50.00" in testo   # trasferta_italia 2026
    assert "85.00" in testo   # trasferta_estero 2026
    assert "10.00" in testo   # pasto 2026
    assert "3.50" in testo    # lavoro_agile 2026 (€/giorno)
    assert "12" in testo      # CAP_GIORNATE_AGILI_MESE
    assert "0.45" in testo    # km 2026
    assert "170.00" in testo  # notte 2026
    assert "1400.00" in testo  # plafond mensile 2026

    # Massimali regime 2025 (previgente — entrambi i regimi devono comparire)
    assert "46.48" in testo   # trasferta_italia 2025
    assert "77.47" in testo   # trasferta_estero 2025
    assert "8.00" in testo    # pasto 2025
    assert "0.42" in testo    # km 2025
    assert "150.00" in testo  # notte 2025
    assert "1200.00" in testo  # plafond mensile 2025
