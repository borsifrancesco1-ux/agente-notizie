"""Il bot non deve più contenere il contesto del PSP né del portafoglio (il nome WhiteRock può restare)."""
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import yaml

import dati
import ia
import settimana

RADICE = Path(__file__).resolve().parent.parent
VIETATI = re.compile(r"\bPSP\b|Portfolio Simulation|portafogli|cliente fittizia|dirigente ENI", re.IGNORECASE)
ESCLUSI = ("stato/", "archivio/", "riepiloghi/", "docs/", "tests/", ".superpowers/")
ESTENSIONI = (".py", ".yaml", ".yml", ".md", ".js", ".toml", ".txt")


def file_tracciati() -> list[Path]:
    elenco = subprocess.run(["git", "ls-files"], cwd=RADICE, capture_output=True, text=True, check=True).stdout.split()
    return [RADICE / f for f in elenco if f.endswith(ESTENSIONI) and not f.startswith(ESCLUSI)]


def test_nessun_riferimento_al_psp_o_al_portafoglio():
    trovati = []
    for percorso in file_tracciati():
        for numero, riga in enumerate(percorso.read_text("utf-8").splitlines(), 1):
            if VIETATI.search(riga):
                trovati.append(f"{percorso.relative_to(RADICE)}:{numero}: {riga.strip()[:80]}")
    assert not trovati, "\n".join(trovati)


def test_config_senza_titoli_in_portafoglio():
    config = yaml.safe_load((RADICE / "config.yaml").read_text("utf-8"))
    assert not config.get("titoli")
    assert "etichetta_perche" not in config["notifiche"]
    assert config["notifiche"]["attivita_impatto"]  # l'impatto atteso resta, sulle attività di mercato


def test_riepilogo_settimanale_senza_presentazione():
    schema, esempio = settimana.schema_riepilogo(["Macroeconomia"])
    assert "per_la_presentazione" not in schema["properties"]
    assert "per_la_presentazione" not in schema["required"] and "per_la_presentazione" not in esempio


def test_dato_ufficiale_senza_riga_perche_conta():
    config = yaml.safe_load((RADICE / "config.yaml").read_text("utf-8"))
    ind = {**config["indicatori"][0], "perche": "Spiega l'inflazione dell'area euro"}
    nuovo = {"indicatore": ind, "ultima": SimpleNamespace(valore=2.1, periodo="2026-11"), "precedente": None}
    assert "Perché conta" not in dati.messaggio_dato(nuovo, "2,0%")


def test_prompt_dell_ia_su_mercati_non_su_portafoglio():
    config = {"titoli": [], "temi": [], "reparti": [], "notifiche": {"attivita_impatto": ["Bund", "euro"]}}
    contesto = ia._contesto("", config)
    assert "MERCATI E ATTIVITÀ" in contesto and "Bund, euro" in contesto
    assert "PORTAFOGLIO" not in contesto.upper()
    assert "impatto" in ia.ISTRUZIONI
