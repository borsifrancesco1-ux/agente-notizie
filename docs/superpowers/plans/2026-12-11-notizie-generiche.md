# Notizie generiche, un messaggio ogni 4 ore: piano di realizzazione

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Il bot manda un solo messaggio con tutte le notizie ogni 4 ore, senza più il contesto del PSP e del portafoglio (il nome WhiteRock resta), e la nuova versione va in produzione su `main`.

**Architecture:** `Giro.notizie()` (agente.py) raccoglie le scelte dell'IA e le passa a una nuova `notifiche.componi_giro()` che le compone in un solo messaggio HTML entro il limite di Telegram. Il resto (fonti, IA, dati, buongiorno, chiusura) non cambia; si tolgono i testi e i dati del portafoglio da config, profilo, prompt e Worker.

**Tech Stack:** Python 3.12, PyYAML, requests, pytest (solo per i test, non in `requirements.txt`), GitHub Actions, Worker Cloudflare.

**Spec:** `docs/superpowers/specs/2026-12-11-notizie-generiche-design.md`

## Global Constraints

- Messaggio unico: al massimo `LUNGHEZZA_MASSIMA` (3800) caratteri visibili; al massimo 8 notizie (`notifiche.max_per_giro: 8`).
- Orari: `ogni_ore: 4`, `prima_notizia: "08:00"`, `ultima_notizia: "22:00"` (fasce 8, 12, 16, 20).
- Vietati in codice, config, profilo, workflow e Worker: `PSP`, `Portfolio Simulation`, `in portafoglio`, `ATTIVITÀ DEL PORTAFOGLIO`. Restano nei file storici `stato/`, `archivio/`, `riepiloghi/`, `docs/`.
- Tolti: la riga «Perché conta…», tabelle «Valori» e «Mercati nell'ultima ora» nelle notizie, voti 👍/👎 e pulsanti nel messaggio unico.
- «Impatto atteso» resta in ogni notizia, generico: solo le voci di `notifiche.attivita_impatto` (mercati e attività generali), una riga `🧭 Bund ↓ · euro ↑`.
- Versione vecchia: ramo `versione-psp` (già creato sul commit `5e30203`); il tag è stato rifiutato dal proxy (403).
- Non pubblicare il Worker: si cambiano solo i testi in `cloudflare/worker.js`.

## Review Focus

- Nessuna notizia scelta: nessun messaggio, ma la fascia risulta fatta (niente ripetizioni all'ora dopo).
- Troppe notizie o riassunti lunghi: un solo messaggio ≤ 3800 caratteri visibili, mai spezzato né rifiutato.
- `&`, `<`, `>` nei titoli o nei riassunti: scritti con `esc`, il messaggio resta HTML valido.
- Un giro in ritardo (es. 12:50) o dopo il giro delle 20: nessun secondo messaggio nella stessa fascia; alle 22 solo la chiusura.
- Iscritti in privato (`/iscrivimi`): ricevono solo le notizie dei loro reparti, in un unico messaggio.

---

### Task 1: Compositore del messaggio unico

**Files:**
- Create: `tests/test_giro.py`
- Modify: `notifiche.py` (nuova funzione dopo `componi`)

**Interfaces:**
- Produces: `componi_giro(voci: list[dict], giorno: datetime, ora: str) -> str`. Ogni voce: `titolo`, `riassunto`, `impatto: str` (può essere vuoto), `icona`, `reparti: list[str]`, `fonti: list[tuple[str, str]]`, `aggiorna_titolo: str` (vuoto se non è un aggiornamento). Restituisce `""` se `voci` è vuoto.

- [ ] **Step 1: Test** in `tests/test_giro.py`: `test_vuoto` (`componi_giro([], ...) == ""`); `test_escape` (titolo `"AT&T <sale>"` compare come `AT&amp;T &lt;sale&gt;`); `test_entra_in_un_messaggio` (8 voci con riassunto di 900 caratteri: `visibile(testo) <= LUNGHEZZA_MASSIMA` e tutti gli 8 titoli presenti); `test_troppe_voci` (40 voci: `visibile(testo) <= LUNGHEZZA_MASSIMA`, la prima voce c'è); `test_impatto` (con `impatto="Bund ↓ · euro ↑"` il messaggio contiene «🧭» e «Bund»); `test_aggiornamento` (la voce con `aggiorna_titolo` contiene «🔄» e quel titolo).
- [ ] **Step 2:** `python -m pytest tests/test_giro.py -v` → FAIL (`componi_giro` non esiste).
- [ ] **Step 3:** Implementare `componi_giro` in `notifiche.py`. Intestazione `🗞 <b>Notizie delle {ora}</b>` e data come in `riepilogo_notte`; per voce: numero, hashtag dei reparti, `titolo_notizia`, riassunto con `breve(riassunto, massimo)`, riga `🧭` con `impatto` (frecce `↑`/`↓` come 🟢⬆️/🔴⬇️, voci sulla stessa riga) e `link_testuali(fonti, massimo=2)`. Riassumere con `massimo` che scende in `(400, 300, 220, 160, 100, 0)` finché `visibile(testo) <= LUNGHEZZA_MASSIMA`; se anche a 0 non basta, togliere le voci in fondo.
- [ ] **Step 4:** Stesso comando → PASS.
- [ ] **Step 5:** `git add notifiche.py tests && git commit -m "Compositore del messaggio unico di notizie"`

### Task 2: Un giro di notizie = un messaggio, ogni 4 ore

**Files:**
- Modify: `agente.py` (`Giro.notizie`, `Giro.invia_iscritti`), `config.yaml` (`orari`, `notifiche`)
- Test: `tests/test_giro.py`

**Interfaces:**
- Consumes: `componi_giro` (Task 1); `Giro.scegli(massimo) -> list[dict] | None` e `Giro.registra(s, id_notifica, messaggio)` esistenti.
- Produces: `Giro.notizie()` invia al canale una sola volta con `self.invia(testo, silenzioso)`; `Giro.invia_iscritti(testo, reparti, silenzioso, tastiera=None)` invariata nella firma.

- [ ] **Step 1: Test** con un `Giro` in modalità prova (config minimale, `scegli` sostituito da una funzione che restituisce 3 scelte finte, `invia` sostituito da un registratore): `test_un_solo_messaggio` (3 scelte → 1 chiamata a `invia`, 3 a `registra`); `test_nessuna_scelta` (`[]` → 0 chiamate, `memoria.giornata["ora_notizie"]` impostato); `test_rimandato_senza_ia` (`None` → 0 chiamate e `ora_notizie` non impostato); `test_fasce` (con `ogni_ore: 4`, `piano_della_giornata` contiene `"notizie"` alle 08:10, 12:05, 16:30, 20:00, non alle 09:00, 13:00, 21:00; alle 22:00 contiene `"chiusura"` e non `"notizie"` se la fascia 20 è fatta); `test_iscritti_per_reparto` (un iscritto «subito» a `Copertura` riceve un messaggio con solo le voci di quel reparto).
- [ ] **Step 2:** `python -m pytest tests/test_giro.py -v` → i nuovi test falliscono.
- [ ] **Step 3:** Riscrivere `Giro.notizie()`: ottenere le scelte, comporre le voci (`icona` da `self.icone`, `impatto` da `s.get("impatto", "")`, `fonti` da `s["gruppo"].fonti()`, `aggiorna_titolo` dal titolo dell'originale se `s.get("aggiorna")`), inviare un solo messaggio senza tastiera, con suono solo se un voto ≥ `con_suono_da`; registrare ogni scelta con lo stesso numero di messaggio; per gli iscritti comporre un messaggio con le sole voci dei loro reparti. Togliere le chiamate a `dati.reazione`/`dati.valori_notizia` e `perche_conta`. In `config.yaml`: `ogni_ore: 4`, `max_per_giro: 8`, commenti aggiornati.
- [ ] **Step 4:** Stesso comando → PASS.
- [ ] **Step 5:** `git add agente.py config.yaml tests && git commit -m "Un solo messaggio di notizie ogni 4 ore"`

### Task 3: Via il contesto PSP e il portafoglio

**Files:**
- Modify: `config.yaml`, `profilo.md`, `ia.py`, `notifiche.py`, `settimana.py`, `dati.py` (`messaggio_dato`), `comandi.py`, `aziende.py`, `cloudflare/worker.js`, `strumenti/anteprima.py`, `agente.py` (etichette)
- Test: `tests/test_generico.py`

**Interfaces:**
- Produces: nessuna nuova interfaccia; `ia.seleziona` continua a produrre `impatto`, ma sulle attività di mercato in `attivita_impatto`, senza nominare il portafoglio; `dati.messaggio_dato` non scrive più la riga «Perché conta».

- [ ] **Step 1: Test** `tests/test_generico.py::test_nessun_riferimento_al_psp`: legge ogni file tracciato `*.py`, `*.yaml`, `*.md` (solo `profilo.md`), `*.js`, `*.yml` fuori da `stato/`, `archivio/`, `riepiloghi/`, `docs/`, `tests/` e asserisce l'assenza di `PSP`, `Portfolio Simulation`, `in portafoglio`, `ATTIVITÀ DEL PORTAFOGLIO`. Secondo test `test_config_senza_titoli`: `titoli` assente o vuoto e `yaml.safe_load` riesce.
- [ ] **Step 2:** `python -m pytest tests/test_generico.py -v` → FAIL con l'elenco dei file.
- [ ] **Step 3:** In `config.yaml` togliere le 23 aziende e Eni (`titoli: []`), `etichetta_perche`, `max_aziende_per_giro`, l'appuntamento «PSP: presentazione finale»; riscrivere i commenti. Riscrivere `profilo.md` generico (il team WhiteRock può restare nominato): interessi (tassi, credito, azioni, cambi, macro e geopolitica, regole), cosa non interessa, formato «un messaggio ogni 4 ore, fino a otto notizie». In `ia.py` togliere dal prompt i paragrafi su aziende e portafoglio; in `perche_conta` e `impatto` parlare di mercati e non del «portafoglio o il progetto»; in `_contesto` rinominare «ATTIVITÀ DEL PORTAFOGLIO» in «MERCATI E ATTIVITÀ (per l'impatto atteso)». In `settimana.py` titoli e prompt senza PSP, via `per_la_presentazione`. In `dati.messaggio_dato` togliere la riga `perche`. Ripulire testi in `comandi.py`, `aziende.py`, `notifiche.py` (notte tranquilla: «nessuna notizia rilevante»), `cloudflare/worker.js` (WhiteRock resta) e `strumenti/anteprima.py`.
- [ ] **Step 4:** `python -m pytest -v` → tutto PASS; `python -c "import agente, yaml; yaml.safe_load(open('config.yaml'))"` senza errori.
- [ ] **Step 5:** `git add -A && git commit -m "Notizie generiche: via PSP, WhiteRock e portafoglio"`

### Task 4: Verifica e messa in produzione

**Files:**
- Modify: `strumenti/anteprima.py` (mostra il messaggio unico)

- [ ] **Step 1:** `python strumenti/anteprima.py` stampa il messaggio unico di esempio: controllare a vista lunghezza, link e assenza di PSP.
- [ ] **Step 2:** Se la rete lo permette, `python agente.py --prova --max 3` (senza chiavi segnala solo i motori mancanti); altrimenti dirlo.
- [ ] **Step 3:** `git pull --rebase origin main` (il bot salva la memoria ogni ora), poi `git push origin main`.
- [ ] **Step 4:** Controllare con `git log origin/main -3` che il commit sia su `main` e che `versione-psp` sia ancora sul commit `5e30203`.
- [ ] **Step 5:** Dire a Francesco: dal giro successivo vale il nuovo comportamento (oppure «Run workflow» su GitHub); per i testi del Worker serve `npx wrangler deploy`; per tornare indietro basta riportare `main` su `versione-psp`.
