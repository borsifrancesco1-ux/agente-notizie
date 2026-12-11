# Notizie generiche, un messaggio ogni 4 ore (design breve)

Data: 2026-12-11 · Approvato da Francesco in chat.

## Perché
Il Portfolio Simulation Project è finito. Il bot resta in uso, ma come agente di notizie finanziarie
e macro generico, senza più il contesto del PSP e del portafoglio (il nome WhiteRock resta).

## Obiettivi
- Nessun riferimento al PSP, alla cliente fittizia, al portafoglio o alle aziende in portafoglio. Il nome WhiteRock resta.
- Un solo messaggio con tutte le notizie scelte, ogni 4 ore (8, 12, 16, 20), al posto di
  molti messaggi ogni 2 ore.
- La versione vecchia resta consultabile; la nuova va in produzione su `main`.

## Non obiettivi
- Non cambiare fonti, motori di IA, dati ufficiali, buongiorno, chiusura, comandi del bot.
- Non pubblicare il Worker di Cloudflare (lo fa Francesco con `wrangler deploy`).

## Da evitare
- Rompere l'invio per un messaggio più lungo del limite di Telegram (4096 caratteri).
- Perdere la memoria del bot (`stato/memoria.json`) o far ripetere notizie già inviate.

## Approcci considerati
1. **Digest unico nello stesso codice (scelto):** `Giro.notizie()` raccoglie le notizie scelte e le
   compone in un solo messaggio; riassunti accorciati per stare nel limite.
2. Digest scritto dall'IA in una richiesta a parte: più fedele nel tono ma una richiesta in più
   e più rischio di fallire con le quote gratuite.
3. Più messaggi raggruppati ogni 4 ore: non soddisfa «un unico messaggio».

## Decisioni
- Versione vecchia: ramo `versione-psp` sul commit `5e30203` di `main` (creato; il tag è stato rifiutato dal proxy con 403).
- Orari: `ogni_ore: 4`, prima notizia 08:00, ultima 22:00 (fasce 8, 12, 16, 20).
- Al massimo 8 notizie per messaggio; riassunto accorciato (`breve`) in base allo spazio.
- Tolti: la riga «Perché conta per il PSP» e le tabelle «Valori» e «Mercati nell'ultima ora» nelle singole notizie.
- «Impatto atteso» resta, ma generico: l'effetto sui mercati e sulle attività in `attivita_impatto`
  (Treasury, Bund, dollaro, petrolio...), senza alcun riferimento al nostro portafoglio.
- Tolti: le 23 aziende in portafoglio e Eni da `titoli` (la lista resta vuota; `/segui` funziona).
- Profilo, riepilogo della domenica, appuntamento «PSP: presentazione finale» e testi dell'IA:
  riscritti senza PSP e portafoglio. Il Worker mantiene il nome WhiteRock. Sei reparti conservati come semplici argomenti/hashtag.
- Voti 👍/👎: tolti dal messaggio unico. Il Worker, a ogni voto, riscrive la tastiera con una sola riga
  di voto e farebbe sparire quelle delle altre notizie; correggerlo richiede un nuovo `wrangler deploy`.
  Senza voti, la proposta di modifica al profilo della domenica non parte più (servono almeno 4 notizie votate).

## Lasciato a chi costruisce
Formato esatto delle righe del messaggio, testi generici dei prompt, nome dei campi interni.
