"""Test dei parametri normativi datati (regime transitorio 18/2026)."""

from src import rules


def test_parametri_per_data_2025():
    parametri = rules.parametri_per_data("2025-12-31")
    assert parametri is rules.MASSIMALI_2025
    assert parametri["giornalieri"]["trasferta_italia"] == 46.48
    assert parametri["giornalieri"]["trasferta_estero"] == 77.47
    assert parametri["giornalieri"]["pasto"] == 8.00
    assert parametri["km"] == 0.42
    assert parametri["notte"] == 150.00
    assert parametri["plafond"] == 1200.00


def test_parametri_per_data_2026():
    parametri = rules.parametri_per_data("2026-01-01")
    assert parametri is rules.MASSIMALI_2026
    assert parametri["giornalieri"]["trasferta_italia"] == 50.00
    assert parametri["giornalieri"]["trasferta_estero"] == 85.00
    assert parametri["giornalieri"]["pasto"] == 10.00
    assert parametri["km"] == 0.45
    assert parametri["notte"] == 170.00
    assert parametri["plafond"] == 1400.00


def test_plafond_diverso_tra_regimi():
    assert rules.parametri_per_data("2025-06-19")["plafond"] == 1200.00
    assert rules.parametri_per_data("2026-06-19")["plafond"] == 1400.00


def test_alias_previgenti_invariati():
    assert rules.MASSIMALI_GIORNALIERI is rules.MASSIMALI_2025["giornalieri"]
    assert rules.MASSIMALE_KM == 0.42
    assert rules.MASSIMALE_NOTTE == 150.00
    assert rules.PLAFOND_MENSILE == 1200.00
