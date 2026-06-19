"""Calcolo della quota esente e della quota imponibile di una richiesta."""

from src import rules


def _massimale_estero_a_scaglioni(giorni):
    """Massimale estero 2026 con riduzione progressiva per fasce (Sez. 4 Circolare MEF 18/2026).

    Ripartisce i `giorni` sulle fasce definite in `rules.FASCE_ESTERO_2026`,
    applicando a ciascuna la tariffa via via ridotta. L'ultima fascia (limite ``None``)
    assorbe tutti i giorni residui.
    """
    residui = giorni
    totale = 0.0
    for limite, tariffa in rules.FASCE_ESTERO_2026:
        if residui <= 0:
            break
        nella_fascia = residui if limite is None else min(residui, limite)
        totale += nella_fascia * tariffa
        residui -= nella_fascia
    return round(totale, 2)


def massimale_teorico(richiesta, giornate_agili_gia=0):
    """Massimale di esenzione applicabile alla richiesta, in base alla categoria.

    `giornate_agili_gia` e' il numero di giornate di lavoro agile gia' rimborsate
    al dipendente nel mese, usato solo per la categoria ``lavoro_agile`` (cap mensile).
    """
    categoria = richiesta["categoria"]
    params = rules.parametri_per_data(richiesta["data"])
    if categoria == "lavoro_agile":
        if richiesta["data"] < rules.SOGLIA_REGIME_2026:
            raise ValueError("lavoro_agile non ammesso prima del 2026")
        tariffa = params["giornalieri"]["lavoro_agile"]
        ammesse = min(
            richiesta["giorni"],
            max(rules.CAP_GIORNATE_AGILI_MESE - giornate_agili_gia, 0),
        )
        return round(tariffa * ammesse, 2)
    if (
        categoria == "trasferta_estero"
        and richiesta["data"] >= rules.SOGLIA_REGIME_2026
        and richiesta["giorni"] > 5
    ):
        return _massimale_estero_a_scaglioni(richiesta["giorni"])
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
