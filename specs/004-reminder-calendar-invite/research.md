# Research

| Decisione | Motivo | Scartato |
|---|---|---|
| Invito `METHOD:REQUEST` / `CANCEL` via mail | i client mostrano il riquadro dell'evento e sanno aggiornarlo e annullarlo | solo allegato `PUBLISH`: non si annulla |
| Download `METHOD:PUBLISH` | è un evento da importare, senza partecipanti | — |
| Invio con `BackgroundTasks` di FastAPI | il salvataggio non aspetta la posta; nessuna migrazione | job con coda: serve una tabella; da fare se servono nuovi tentativi |
| Testo iCalendar scritto in casa | poche proprietà; riusa escape e piegatura della vCard | dipendenza nuova |
| `SEQUENCE` = secondi UTC dal 2026-01-01 | cresce a ogni invio senza colonne nuove | contatore nel database |
| `UID` = `reminder-<id>@manage2` | stabile tra invito, aggiornamento, annullamento e download | — |
| `VTIMEZONE` Europe/Rome | richiesto da `TZID` | orari in UTC |
