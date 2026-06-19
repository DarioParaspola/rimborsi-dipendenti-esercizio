"""Calcolo della quota esente e della quota imponibile di una richiesta."""

from src import rules


def massimale_teorico(richiesta, giornate_agili_gia=0):
    """Massimale di esenzione applicabile alla richiesta, in base alla categoria.

    `giornate_agili_gia` e' il numero di giornate di lavoro agile gia' rimborsate
    al dipendente nel mese, usato solo per la categoria ``lavoro_agile`` (cap mensile).
    """
    categoria = richiesta["categoria"]
    params = rules.parametri_per_data(richiesta["data"])
    if categoria == "lavoro_agile":
        tariffa = params["giornalieri"]["lavoro_agile"]
        ammesse = min(
            richiesta["giorni"],
            max(rules.CAP_GIORNATE_AGILI_MESE - giornate_agili_gia, 0),
        )
        return round(tariffa * ammesse, 2)
    if categoria in rules.CATEGORIE_A_GIORNATE:
        return round(params["giornalieri"][categoria] * richiesta["giorni"], 2)
    if categoria == "chilometrico":
        return round(params["km"] * richiesta["km"], 2)
    if categoria == "alloggio":
        return round(params["notte"] * richiesta["notti"], 2)
    raise ValueError(f"categoria non gestita: {categoria}")


def calcola(richiesta, esente_gia_riconosciuta, giornate_agili_gia=0):
    """Restituisce (quota_esente, quota_imponibile, dettaglio).

    `esente_gia_riconosciuta` è la quota esente già riconosciuta al dipendente
    nel mese della richiesta, ai fini del plafond mensile.
    `giornate_agili_gia` è il numero di giornate di lavoro agile già rimborsate
    nel mese, ai fini del cap mensile delle giornate agili.
    """
    importo = richiesta["importo"]
    teorico = massimale_teorico(richiesta, giornate_agili_gia)
    esente_teorica = min(importo, teorico)
    plafond = rules.parametri_per_data(richiesta["data"])["plafond"]
    capienza = max(plafond - esente_gia_riconosciuta, 0.0)
    esente = round(min(esente_teorica, capienza), 2)
    imponibile = round(importo - esente, 2)
    dettaglio = {
        "massimale_teorico": teorico,
        "esente_teorica": round(esente_teorica, 2),
        "capienza_plafond": round(capienza, 2),
    }
    return esente, imponibile, dettaglio
