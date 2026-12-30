# Research: Report giornaliero delle attività

## 1. Ricordare che il report di oggi è partito

- **Decision**: non si ricorda (scelta del product owner). Il job non scrive nel database.
- **Rationale**: basta che sia avviato una volta al giorno.
- **Alternatives**: riga in `settings` (rifiutata); nuova colonna o tabella (vietata,
  costituzione II).

## 2. Quando gira

- **Decision**: timer systemd una volta al giorno, `OnCalendar=*-*-* 19:00:00 Europe/Rome`, senza
  `Persistent`.
- **Rationale**: un recupero al riavvio, anche il mattino dopo, manderebbe il report parziale di
  un altro giorno.
- **Alternatives**: `Persistent=true`; avvii ripetuti (senza stato produrrebbero doppioni).

## 3. Un messaggio o uno per destinatario

- **Decision**: un messaggio per destinatario, sulla stessa connessione.
- **Rationale**: come i promemoria; un indirizzo rifiutato non ferma gli altri e i destinatari
  non vedono gli indirizzi altrui.
- **Alternatives**: un solo messaggio con tutti in `To`, come il vecchio.

## 4. Raggruppamento per utente

- **Decision**: per il nome scritto in `history.user`, senza distinzione maiuscole/minuscole, in
  ordine alfabetico.
- **Rationale**: include gli utenti poi eliminati. Il vecchio CRM parte dalla tabella `users`.

## 5. Posta e mittente

- **Decision**: stesse variabili dei promemoria (`SMTP_*`, `REMINDER_FROM_*`), più
  `DAILY_REPORT_ENABLED` (default `false`). Solo testo, come oggi.
- **Alternatives**: variabili di mittente separate (nessuna necessità nota).

## Da verificare in produzione

Il vecchio CRM data lo storico con `NOW()` del database, il nuovo con l'ora di Roma. Se il
database non è in ora di Roma, le attività vicine alla mezzanotte finiscono nel giorno sbagliato.
Il controllo è in `quickstart.md`.
