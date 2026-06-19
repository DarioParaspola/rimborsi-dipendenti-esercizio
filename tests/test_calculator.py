import pytest

from src import calculator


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


class TestMassimaleTeorico:
    def test_trasferta_italia(self):
        r = richiesta(categoria="trasferta_italia", giorni=4)
        assert calculator.massimale_teorico(r) == 185.92

    def test_trasferta_estero(self):
        r = richiesta(categoria="trasferta_estero", giorni=3)
        assert calculator.massimale_teorico(r) == 232.41

    def test_pasto(self):
        r = richiesta(categoria="pasto", giorni=5)
        assert calculator.massimale_teorico(r) == 40.0

    def test_chilometrico(self):
        r = richiesta(categoria="chilometrico", km=250)
        assert calculator.massimale_teorico(r) == 105.0

    def test_alloggio(self):
        r = richiesta(categoria="alloggio", notti=2)
        assert calculator.massimale_teorico(r) == 300.0


class TestCalcola:
    def test_importo_sotto_massimale_tutto_esente(self):
        r = richiesta(categoria="pasto", giorni=5, importo=35.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=0.0)
        assert esente == 35.0
        assert imponibile == 0.0

    def test_importo_sopra_massimale_eccedenza_imponibile(self):
        r = richiesta(categoria="trasferta_italia", giorni=2, importo=120.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=0.0)
        assert esente == 92.96
        assert imponibile == 27.04

    def test_plafond_incapiente_limita_la_quota_esente(self):
        r = richiesta(categoria="alloggio", notti=2, importo=300.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=1100.0)
        assert esente == 100.0
        assert imponibile == 200.0

    def test_plafond_esaurito_tutto_imponibile(self):
        r = richiesta(categoria="pasto", giorni=1, importo=8.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=1200.0)
        assert esente == 0.0
        assert imponibile == 8.0

    def test_dettaglio_del_calcolo(self):
        r = richiesta(categoria="trasferta_estero", giorni=2, importo=200.0)
        _, _, dettaglio = calculator.calcola(r, esente_gia_riconosciuta=1100.0)
        assert dettaglio == {
            "massimale_teorico": 154.94,
            "esente_teorica": 154.94,
            "capienza_plafond": 100.0,
        }


# ---------------------------------------------------------------------------
# Step 2 – calcolo per data: massimali e plafond dipendono da parametri_per_data
# Questi test sono ROSSI finché calculator non chiama parametri_per_data(richiesta["data"])
# ---------------------------------------------------------------------------


class TestMassimaleTeorico2026:
    """Casi con data >= 2026-01-01: devono usare i massimali Circolare MEF 18/2026."""

    def test_trasferta_italia_2026_usa_tariffa_50_euro_al_giorno(self):
        # 50,00 × 2 gg = 100,00; con tariffa 2025 (46,48) darebbe 92,96 → ROSSO
        r = richiesta(categoria="trasferta_italia", data="2026-03-10", giorni=2)
        assert calculator.massimale_teorico(r) == 100.00

    def test_chilometrico_2026_usa_tariffa_0_45_per_km(self):
        # 0,45 × 100 km = 45,00; con tariffa 2025 (0,42) darebbe 42,00 → ROSSO
        r = richiesta(categoria="chilometrico", data="2026-03-10", km=100)
        assert calculator.massimale_teorico(r) == 45.00

    def test_alloggio_2026_usa_massimale_170_per_notte(self):
        # 170,00 × 3 notti = 510,00; con tariffa 2025 (150,00) darebbe 450,00 → ROSSO
        r = richiesta(categoria="alloggio", data="2026-03-10", notti=3)
        assert calculator.massimale_teorico(r) == 510.00


class TestCalcola2026:
    """Plafond 2026 = 1400,00; con data 2026 il calcola deve usare MASSIMALI_2026."""

    def test_plafond_2026_capienza_residua_limita_esente(self):
        # plafond 2026 = 1400; esente_gia=1390 → capienza=10
        # pasto 3 gg, tariffa 10,00 → massimale 30,00; importo 50,00 → esente_teorica=30,00
        # quota_esente = min(30,00; 10,00) = 10,00; imponibile = 50,00-10,00 = 40,00
        r = richiesta(categoria="pasto", data="2026-03-10", giorni=3, importo=50.0)
        esente, imponibile, dettaglio = calculator.calcola(r, esente_gia_riconosciuta=1390.0)
        assert esente == 10.00
        assert imponibile == 40.00
        assert dettaglio["capienza_plafond"] == 10.00

    def test_plafond_2026_non_confuso_con_plafond_2025(self):
        # Con plafond 2025 (1200) e esente_gia=1390 la capienza sarebbe 0 (già saturata).
        # Con plafond 2026 (1400) la capienza è 10: verificare che non sia 0.
        r = richiesta(categoria="pasto", data="2026-03-10", giorni=3, importo=50.0)
        esente, _, _ = calculator.calcola(r, esente_gia_riconosciuta=1390.0)
        assert esente > 0.00

    def test_dettaglio_capienza_plafond_2026_con_esente_gia_1390(self):
        r = richiesta(categoria="pasto", data="2026-03-10", giorni=3, importo=50.0)
        _, _, dettaglio = calculator.calcola(r, esente_gia_riconosciuta=1390.0)
        assert dettaglio["capienza_plafond"] == 10.00


# ---------------------------------------------------------------------------
# Step 6 – categoria lavoro_agile / home office
# Questi test sono ROSSI finché:
#   - rules.py non include "lavoro_agile" in CATEGORIE e CATEGORIE_A_GIORNATE
#   - calculator.massimale_teorico non accetta giornate_agili_gia=
#   - calculator.calcola non accetta giornate_agili_gia=
# ---------------------------------------------------------------------------


class TestLavoroAgile:
    """Casi Sez. 6.4 e Sez. 3 della Circolare MEF 18/2026 – lavoro agile."""

    def test_massimale_15_giorni_senza_precedenti_e_42(self):
        """Caso 6.4 – min(15, 12-0=12)=12 × 3,50 = 42,00."""
        r = richiesta(categoria="lavoro_agile", data="2026-03-10", giorni=15)
        assert calculator.massimale_teorico(r, giornate_agili_gia=0) == 42.00

    def test_massimale_6_giorni_con_8_precedenti_e_14(self):
        """Sez. 3 – min(6, 12-8=4)=4 × 3,50 = 14,00."""
        r = richiesta(categoria="lavoro_agile", data="2026-03-10", giorni=6)
        assert calculator.massimale_teorico(r, giornate_agili_gia=8) == 14.00

    def test_massimale_cap_esaurito_e_zero(self):
        """Cap 12 già consumato: massimale = 0,00."""
        r = richiesta(categoria="lavoro_agile", data="2026-03-10", giorni=3)
        assert calculator.massimale_teorico(r, giornate_agili_gia=12) == 0.00

    def test_caso_6_4_calcola_esente_42_imponibile_10_50(self):
        """Caso 6.4: 15 g, importo 52,50, 0 precedenti → esente 42,00, imponibile 10,50."""
        r = richiesta(categoria="lavoro_agile", data="2026-03-10", giorni=15, importo=52.50)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=0.0, giornate_agili_gia=0)
        assert esente == 42.00
        assert imponibile == 10.50

    def test_sezione_3_calcola_esente_14_imponibile_7(self):
        """Sez. 3: 6 g, importo 21,00, 8 precedenti → esente 14,00, imponibile 7,00."""
        r = richiesta(categoria="lavoro_agile", data="2026-03-10", giorni=6, importo=21.00)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=0.0, giornate_agili_gia=8)
        assert esente == 14.00
        assert imponibile == 7.00


class TestRegimeTransitorio2025:
    """Caso 6.6 – pasto con data 2025: deve usare i parametri previgenti (41/2024)."""

    def test_caso_6_6_pasto_3_giorni_data_dicembre_2025_massimale_24(self):
        # 8,00 × 3 gg = 24,00 (tariffa 2025); con tariffa 2026 (10,00) darebbe 30,00
        r = richiesta(categoria="pasto", data="2025-12-18", giorni=3, importo=30.0)
        assert calculator.massimale_teorico(r) == 24.00

    def test_caso_6_6_pasto_data_2025_esente_24_imponibile_6(self):
        # importo=30,00; massimale=24,00; esente_gia=0 → capienza=1200 → esente=24,00; imponibile=6,00
        r = richiesta(categoria="pasto", data="2025-12-18", giorni=3, importo=30.0)
        esente, imponibile, _ = calculator.calcola(r, esente_gia_riconosciuta=0.0)
        assert esente == 24.00
        assert imponibile == 6.00

    def test_caso_6_6_plafond_2025_capienza_10_non_210(self):
        # plafond 2025 = 1200; esente_gia=1190 → capienza=10,00
        # Con plafond 2026 (1400) la capienza sarebbe 210: verifichiamo che sia 10
        r = richiesta(categoria="pasto", data="2025-12-18", giorni=3, importo=30.0)
        esente, imponibile, dettaglio = calculator.calcola(r, esente_gia_riconosciuta=1190.0)
        assert dettaglio["capienza_plafond"] == 10.00
        assert esente == 10.00
        assert imponibile == 20.00


# ---------------------------------------------------------------------------
# Step 7 – riduzione progressiva trasferte estere oltre 5 giorni (Sez. 4 Circolare MEF 18/2026)
# Formula per trasferta_estero con data >= 2026-01-01 e durata G giorni:
#   G1 = min(G, 5)           → tariffa piena 85,00 €/g
#   G2 = min(max(G-5, 0), 5) → tariffa ridotta 10%: 76,50 €/g
#   G3 = max(G-10, 0)        → tariffa ridotta 20%: 68,00 €/g
#   massimale_teorico = G1×85,00 + G2×76,50 + G3×68,00
# La riduzione NON si applica per data <= 2025 (lineare 77,47/g) né per trasferta_italia.
# I test 1, 6 e 7 sono oracoli di non-regressione (atteso == comportamento corrente).
# I test 2, 3, 4 e 5 sono ROSSI finché massimale_teorico non implementa la riduzione.
# ---------------------------------------------------------------------------


class TestRiduzioneEstero:
    """Sez. 4 Circolare MEF 18/2026 – riduzione progressiva trasferte estere 2026."""

    def test_caso_6_3_cinque_giorni_nessuna_riduzione(self):
        """Caso 6.3 – 5 g esatti: G1=5, G2=0, G3=0 → 5×85,00 = 425,00.

        Oracolo di non-regressione: 5 giorni non attraversano la soglia di riduzione,
        quindi il risultato atteso coincide con quello della formula lineare corrente.
        """
        r = richiesta(categoria="trasferta_estero", data="2026-03-10", giorni=5)
        assert calculator.massimale_teorico(r) == 425.00

    def test_caso_6_2_sei_giorni_primo_giorno_ridotto(self):
        """Caso 6.2 – 6 g: G1=5, G2=1, G3=0 → 5×85,00 + 1×76,50 = 501,50.

        ROSSO ora: il codice lineare produce 6×85,00 = 510,00.
        """
        r = richiesta(categoria="trasferta_estero", data="2026-03-10", giorni=6)
        assert calculator.massimale_teorico(r) == 501.50

    def test_sezione_4_dodici_giorni_riduzione_su_due_fasce(self):
        """Sez. 4 – 12 g: G1=5, G2=5, G3=2 → 5×85,00 + 5×76,50 + 2×68,00 = 943,50.

        ROSSO ora: il codice lineare produce 12×85,00 = 1020,00.
        """
        r = richiesta(categoria="trasferta_estero", data="2026-03-10", giorni=12)
        assert calculator.massimale_teorico(r) == 943.50

    def test_caso_6_2_calcola_esente_500_imponibile_0(self):
        """Caso 6.2 – calcola: importo 500,00 ≤ massimale 501,50 → tutto esente.

        ROSSO ora: massimale lineare 510,00 non cambia esente/imponibile in questo caso,
        ma il massimale nel dettaglio risulterebbe 510,00 anziché 501,50.
        """
        r = richiesta(
            categoria="trasferta_estero",
            data="2026-03-10",
            giorni=6,
            importo=500.00,
        )
        esente, imponibile, dettaglio = calculator.calcola(r, esente_gia_riconosciuta=0.0)
        assert esente == 500.00
        assert imponibile == 0.00
        assert dettaglio["massimale_teorico"] == 501.50

    def test_sezione_4_calcola_esente_943_50_imponibile_156_50(self):
        """Sez. 4 – calcola: importo 1100,00, massimale 943,50 → esente 943,50, imponibile 156,50.

        ROSSO ora: il codice lineare produce massimale 1020,00 → esente 1020,00, imponibile 80,00.
        """
        r = richiesta(
            categoria="trasferta_estero",
            data="2026-03-10",
            giorni=12,
            importo=1100.00,
        )
        esente, imponibile, dettaglio = calculator.calcola(r, esente_gia_riconosciuta=0.0)
        assert esente == 943.50
        assert imponibile == 156.50
        assert dettaglio["massimale_teorico"] == 943.50

    def test_caso_6_7_regime_previgente_2025_lineare_77_47(self):
        """Caso 6.7 – estero con data 2025: tariffa 77,47/g lineare, nessuna riduzione.

        Oracolo di non-regressione: il regime previgente non applica scaglioni.
        12 × 77,47 = 929,64.
        """
        r = richiesta(categoria="trasferta_estero", data="2025-12-10", giorni=12)
        assert calculator.massimale_teorico(r) == round(77.47 * 12, 2)

    def test_trasferta_nazionale_lunga_nessuna_riduzione(self):
        """Trasferta_italia 12 g 2026: lineare 50,00/g, nessuna riduzione progressiva.

        Oracolo di non-regressione: la riduzione si applica SOLO a trasferta_estero.
        12 × 50,00 = 600,00.
        """
        r = richiesta(categoria="trasferta_italia", data="2026-03-10", giorni=12)
        assert calculator.massimale_teorico(r) == 600.00


def test_lavoro_agile_data_2025_solleva_valueerror():
    """lavoro_agile e' ammesso solo dal 2026: massimale_teorico su data 2025
    deve fallire esplicitamente con ValueError, non con KeyError (Sez. 7)."""
    r = richiesta(categoria="lavoro_agile", data="2025-12-10", giorni=5)
    with pytest.raises(ValueError):
        calculator.massimale_teorico(r)
