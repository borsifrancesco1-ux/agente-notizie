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
