"""Anteprima del messaggio di notizie: lo stampa (con --prova) oppure lo invia in privato.

Serve a controllare impaginazione, lunghezza e link del messaggio unico senza aspettare un giro vero.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

CARTELLA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CARTELLA))

import notifiche  # noqa: E402


def voci_di_esempio() -> list[dict]:
    return [
        {"titolo": "ECB holds rates steady, signals patience as inflation nears target",
         "riassunto": "La BCE ha lasciato invariato al 2% il tasso sui depositi, come atteso. Lagarde ha detto che "
                      "l'inflazione è vicina all'obiettivo e che il Consiglio non ha fretta di muoversi. I rendimenti "
                      "del Bund sono scesi di 5 punti base e l'euro si è rafforzato sul dollaro.",
         "impatto": "Bund ↑ · BTP ↑ · euro ↑ · dollaro ↓", "icona": "🇪🇺",
         "reparti": ["Obbligazionario", "Macroeconomia", "Copertura"], "aggiorna_titolo": "",
         "fonti": [("Reuters", "https://www.reuters.com/markets/"), ("Il Sole 24 Ore", "https://www.ilsole24ore.com/")]},
        {"titolo": "US payrolls rise by 150,000 in November, unemployment steady at 4.2%",
         "riassunto": "L'economia americana ha creato 150.000 posti di lavoro a novembre, sopra le attese. "
                      "La disoccupazione è rimasta al 4,2% e i salari orari sono cresciuti dello 0,3% sul mese.",
         "impatto": "Treasury ↓ · dollaro ↑", "icona": "🏭", "reparti": ["Macroeconomia"],
         "aggiorna_titolo": "", "fonti": [("Bloomberg Economics", "https://www.bloomberg.com/economics")]},
        {"titolo": "Brent climbs as OPEC+ extends output cuts into next quarter",
         "riassunto": "Il Brent sale sopra gli 80 dollari dopo la proroga dei tagli alla produzione dell'OPEC+.",
         "impatto": "petrolio ↑", "icona": "⚡", "reparti": ["Geopolitica", "Macroeconomia"],
         "aggiorna_titolo": "Oil edges higher before OPEC+ meeting",
         "fonti": [("CNBC", "https://www.cnbc.com/world/")]},
    ]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv(CARTELLA / ".env")
    adesso = datetime.now(ZoneInfo("Europe/Rome"))
    testo = notifiche.componi_giro(voci_di_esempio(), adesso, f"{adesso:%H}:00")
    if "--prova" in sys.argv:
        print(testo)
        print(f"\n[{notifiche.visibile(testo)} caratteri visibili su {notifiche.LUNGHEZZA_MASSIMA}]")
        return
    numero = notifiche.invia(testo, os.environ["TELEGRAM_TOKEN"], os.environ["TELEGRAM_CHAT_ID"])
    print("Inviata" if numero else "Non inviata")


if __name__ == "__main__":
    main()
