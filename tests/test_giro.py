"""Messaggio unico di notizie: composizione, invio e orari."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

import notifiche

GIORNO = datetime(2026, 12, 11, 12, 5, tzinfo=ZoneInfo("Europe/Rome"))


def voce(n: int = 1, riassunto: str = "Frase uno. Frase due.", **extra) -> dict:
    base = {"titolo": f"Titolo {n}", "riassunto": riassunto, "impatto": "", "icona": "📰",
            "reparti": ["Macroeconomia"], "fonti": [("Reuters", f"https://example.com/{n}")],
            "aggiorna_titolo": ""}
    return {**base, **extra}


def test_vuoto():
    assert notifiche.componi_giro([], GIORNO, "12:00") == ""


def test_escape():
    testo = notifiche.componi_giro([voce(titolo="AT&T <sale>")], GIORNO, "12:00")
    assert "AT&amp;T &lt;sale&gt;" in testo
    assert "AT&T <sale>" not in testo


def test_entra_in_un_messaggio():
    lungo = "Una frase piuttosto lunga sul mercato dei titoli di Stato. " * 15  # circa 900 caratteri
    voci = [voce(n, lungo) for n in range(1, 9)]
    testo = notifiche.componi_giro(voci, GIORNO, "12:00")
    assert notifiche.visibile(testo) <= notifiche.LUNGHEZZA_MASSIMA
    assert all(f"Titolo {n}" in testo for n in range(1, 9))


def test_troppe_voci():
    lungo = "Una frase piuttosto lunga sul mercato dei titoli di Stato. " * 15
    voci = [voce(n, lungo, impatto="Bund ↓ · euro ↑") for n in range(1, 41)]
    testo = notifiche.componi_giro(voci, GIORNO, "12:00")
    assert notifiche.visibile(testo) <= notifiche.LUNGHEZZA_MASSIMA
    assert "Titolo 1" in testo


def test_impatto():
    testo = notifiche.componi_giro([voce(impatto="Bund ↓ · euro ↑")], GIORNO, "12:00")
    assert "🧭" in testo and "Bund" in testo and "euro" in testo
    assert "↑" not in testo and "↓" not in testo  # frecce sostituite da 🟢⬆️ e 🔴⬇️


def test_aggiornamento():
    testo = notifiche.componi_giro([voce(aggiorna_titolo="Vecchio titolo")], GIORNO, "12:00")
    assert "🔄" in testo and "Vecchio titolo" in testo


def test_intestazione():
    testo = notifiche.componi_giro([voce()], GIORNO, "12:00")
    assert "Notizie delle 12:00" in testo and "11 dicembre" in testo


# ---------- un giro di notizie = un messaggio ----------
from types import SimpleNamespace

import agente
from memoria import Memoria

CONFIG = {
    "notifiche": {"max_per_giro": 8, "con_suono_da": 9},
    "orari": {"fuso_orario": "Europe/Rome", "apertura": "07:30", "prima_notizia": "08:00",
              "ultima_notizia": "22:00", "ogni_ore": 4},
    "temi": [{"nome": "BCE", "icona": "🇪🇺", "reparti": ["Macroeconomia"]}],
    "reparti": [{"nome": "Macroeconomia"}, {"nome": "Copertura"}],
}


def scelta(n: int, reparti: list[str], voto: int = 7, aggiorna: dict | None = None) -> dict:
    link = f"https://example.com/{n}"
    gruppo = SimpleNamespace(principale=SimpleNamespace(link=link), impronta=frozenset({f"parola{n}"}),
                             fonti=lambda: [("Reuters", link)])
    return {"gruppo": gruppo, "voto": voto, "tema": "BCE", "reparti": reparti, "titolo": f"Titolo {n}",
            "riassunto": "Una frase.", "perche_conta": "", "impatto": "Bund ↓", "aggiorna": aggiorna, "nota": ""}


@pytest.fixture
def giro(tmp_path):
    g = agente.Giro(CONFIG, "", Memoria(tmp_path / "memoria.json"), True, GIORNO)
    g.inviati = []

    def invia(testo, silenzioso=False, tastiera=None, privato=False, rispondi_a=None, chat=None):
        g.inviati.append({"testo": testo, "silenzioso": silenzioso, "tastiera": tastiera, "chat": chat})
        return 4242
    g.invia = invia
    return g


def test_un_solo_messaggio(giro):
    giro.scegli = lambda massimo: [scelta(1, ["Macroeconomia"]), scelta(2, ["Copertura"]), scelta(3, ["Macroeconomia"])]
    giro.notizie()
    assert len(giro.inviati) == 1
    assert all(f"Titolo {n}" in giro.inviati[0]["testo"] for n in (1, 2, 3))
    assert not giro.inviati[0]["tastiera"]  # niente pulsanti né voti nel messaggio unico
    assert [i["messaggio"] for i in giro.memoria.inviate] == [4242, 4242, 4242]


def test_nessuna_scelta(giro):
    giro.scegli = lambda massimo: []
    giro.notizie()
    assert giro.inviati == []
    assert giro.memoria.giornata["ora_notizie"] == agente.fascia_notizie(GIORNO, CONFIG["orari"])


def test_rimandato_senza_ia(giro):
    giro.scegli = lambda massimo: None
    giro.notizie()
    assert giro.inviati == []
    assert "ora_notizie" not in giro.memoria.giornata


def test_suono_solo_se_importante(giro):
    giro.scegli = lambda massimo: [scelta(1, ["Macroeconomia"], voto=7)]
    giro.notizie()
    assert giro.inviati[0]["silenzioso"] is True
    giro.inviati.clear()
    giro.scegli = lambda massimo: [scelta(2, ["Macroeconomia"], voto=9)]
    giro.notizie()
    assert giro.inviati[0]["silenzioso"] is False


def test_aggiornamento_nel_messaggio(giro):
    originale = {"titolo": "Vecchio titolo", "messaggio": 77}
    giro.scegli = lambda massimo: [scelta(1, ["Macroeconomia"], aggiorna=originale)]
    giro.notizie()
    assert "🔄" in giro.inviati[0]["testo"] and "Vecchio titolo" in giro.inviati[0]["testo"]


def test_iscritti_per_reparto(giro):
    giro.iscrizioni = {"u1": {"chat": 99, "reparti": ["Copertura"], "modo": "subito"}}
    giro.scegli = lambda massimo: [scelta(1, ["Macroeconomia"]), scelta(2, ["Copertura"]), scelta(3, ["Copertura"])]
    giro.notizie()
    privati = [i for i in giro.inviati if i["chat"] == 99]
    assert len(privati) == 1
    assert "Titolo 2" in privati[0]["testo"] and "Titolo 3" in privati[0]["testo"]
    assert "Titolo 1" not in privati[0]["testo"]


# ---------- orari: ogni 4 ore ----------

def ora(h: int, m: int = 0) -> datetime:
    return datetime(2026, 12, 11, h, m, tzinfo=ZoneInfo("Europe/Rome"))


def azioni(adesso: datetime, fatta: datetime | None, tmp_path) -> list[str]:
    memoria = Memoria(tmp_path / "m.json")
    if fatta:
        memoria.giornata["ora_notizie"] = agente.fascia_notizie(fatta, CONFIG["orari"])
    memoria.giornata["apertura"] = adesso.date().isoformat()
    return agente.piano_della_giornata(adesso, CONFIG["orari"], memoria)


@pytest.mark.parametrize("h, m, fatta_h", [(8, 10, None), (12, 5, 8), (16, 30, 12), (20, 0, 16), (12, 50, 8)])
def test_notizie_alle_fasce(tmp_path, h, m, fatta_h):
    fatta = ora(fatta_h) if fatta_h else None
    assert "notizie" in azioni(ora(h, m), fatta, tmp_path)


@pytest.mark.parametrize("h, fatta_h", [(9, 8), (11, 8), (13, 12), (15, 12), (19, 16), (21, 20)])
def test_niente_notizie_tra_le_fasce(tmp_path, h, fatta_h):
    assert "notizie" not in azioni(ora(h), ora(fatta_h), tmp_path)


def test_alle_22_solo_chiusura(tmp_path):
    piano = azioni(ora(22), ora(20), tmp_path)
    assert "chiusura" in piano and "notizie" not in piano
