"""/segui deve funzionare anche con la lista dei titoli seguiti vuota."""
import shutil
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

import agente
import comandi
from memoria import Memoria

RADICE = Path(__file__).resolve().parent.parent


def test_segui_con_titoli_vuoti(tmp_path, monkeypatch):
    shutil.copy(RADICE / "config.yaml", tmp_path / "config.yaml")
    config = yaml.safe_load((tmp_path / "config.yaml").read_text("utf-8"))
    assert not config.get("titoli")
    giro = agente.Giro(config, "", Memoria(tmp_path / "memoria.json"), False,
                       datetime(2026, 12, 11, 12, 0, tzinfo=ZoneInfo("Europe/Rome")))
    giro.cartella = tmp_path
    scheda = {"nome": "Mediobanca", "icona": "🏦", "reparti": ["Azionario"], "ticker": "MB.MI", "ticker_usa": "",
              "sinonimi": ["Mediobanca SpA"], "perche": "Banca d'affari italiana"}
    giro.con_motori = lambda lavoro, motori: scheda
    monkeypatch.setattr(comandi, "_ticker_esiste", lambda simbolo: True)

    risposta = comandi.segui(giro, "Mediobanca")

    assert "Ora seguo Mediobanca" in risposta
    salvata = yaml.safe_load((tmp_path / "config.yaml").read_text("utf-8"))
    assert [t["nome"] for t in salvata["titoli"]] == ["Mediobanca"]
    assert salvata["temi"]  # il resto della configurazione è intatto
