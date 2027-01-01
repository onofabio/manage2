# Roadmap di sviluppo — Manage 2.0

Che cosa è già sviluppato e che cosa manca. Il comportamento richiesto è descritto in
[`SPEC.md`](SPEC.md): qui c'è solo lo stato di avanzamento.

**Regola:** quando una specifica è sviluppata (codice e test verdi) si aggiunge qui come **Fatta**,
nella stessa modifica.

## Specifiche sviluppate

### Prima di Spec Kit

| Versione SPEC | Specifica | Requisiti | Stato |
|---|---|---|---|
| v0.6–v0.8 | Base del progetto sul database esistente; login, logout e pagine protette | FR-01, FR-02, FR-03 | Fatta |
| v0.6–v0.8 | Permessi e visibilità per utente | FR-AUTH-01, FR-AUTH-02, FR-AUTH-03 | Fatta |
| v0.6–v0.8 | Link rapidi nella pagina di accesso | FR-04 | Fatta |
| v0.6–v0.8 | Interfaccia in italiano e inglese, date ed euro | FR-110, FR-111 | Fatta |
| v0.6–v0.8 | Elenco aziende con ricerca, filtri e contatori | FR-10, FR-11, FR-12, FR-71 | Fatta |
| v0.9 | Scheda azienda: dati generali, assegnatari, contatto chiave, controllo duplicati | FR-14, FR-17, FR-18, FR-DATA-01, FR-DATA-01b | Fatta |
| v0.10–v0.11 | Contatti nella scheda azienda | FR-14, FR-31 | Fatta |
| v0.12 | Note dell'azienda, con creazione rapida dall'elenco | FR-70, FR-71 | Fatta |
| v0.13 | Promemoria dell'azienda, con chiusura e riapertura | FR-60, FR-61, FR-64 | Fatta |
| v0.14 | Preventivi, ordini e fatture nella scheda azienda | FR-40, FR-41, FR-42 (solo numero fattura), FR-DATA-03 | Fatta |
| v0.15 | PDF del preventivo in italiano e inglese | FR-40, FR-94 | Fatta |
| v0.16 | Utenti assegnati, compresi quelli rimossi | FR-DATA-07 | Fatta |
| v0.17, v0.20, v0.21.1 | Uso da smartphone e tablet, senza scorrimento laterale | NFR-12 | Fatta |
| v0.19 | Pagina Contatti | FR-30, FR-31 | Fatta |
| v0.21 | Eliminazione di azienda e contatto, sempre con conferma | FR-19, FR-31, FR-DATA-06, NFR-16 | Fatta |
| v0.22 | Pagina Utenti | FR-97, FR-DATA-02 | Fatta |
| v0.23 | Cambio della propria password | FR-05 | Fatta |
| v0.24 | Pagina Impostazioni e tabelle di dominio | FR-90–FR-94, FR-96, FR-96b, FR-98, FR-46 | Fatta |

Lo storico delle modifiche (FR-DATA-05) è scritto da tutte le funzioni qui sopra che modificano
dati aziendali.

### Con Spec Kit

| Versione SPEC | Specifica | Requisiti | Stato |
|---|---|---|---|
| v0.25 | [Invio automatico dei promemoria](specs/001-send-reminders/spec.md) | FR-63 | Fatta |
| v0.26 | [Report giornaliero delle attività](specs/002-daily-activity-report/spec.md) | FR-100 | Fatta |
| v0.27 | [Export vCard del contatto](specs/003-contact-vcard-export/spec.md) | FR-32 | Fatta |
| v0.28 | Tabella `settings` usata solo per le impostazioni (regola senza Spec Kit, già rispettata dal codice) | FR-DATA-08 | Fatta |
| v0.29 | [Invito di calendario dei promemoria](specs/004-reminder-calendar-invite/spec.md) | FR-62 | Fatta |
| v0.30 | Menu senza la voce Preventivi e ordini (senza Spec Kit) | FR-96 | Fatta |
| v0.31 | [Allegati dell'azienda](specs/005-company-attachments/spec.md) | FR-80 | Fatta |
| v0.32 | [Export delle aziende in CSV o Excel](specs/006-company-export/spec.md) | FR-21 | Fatta |

"Fatta" riguarda lo sviluppo. Per FR-62, FR-63 e FR-100 restano da provare sul server un invio vero e
l'attivazione dei timer.

## Da sviluppare

| Specifica | Requisiti |
|---|---|
| Upload del PDF della fattura | FR-42 |
| Invio di preventivi e fatture via email e PEC | FR-43, FR-44 |
| Elenco globale dei preventivi (la voce di menu è stata tolta in v0.30) | FR-45 |
| Storico del preventivo e consultazione dello storico | FR-47, FR-101 |
| Note e promemoria su contatti e preventivi | FR-60, FR-70 |
| Export CSV dei contatti, con gestione dell'opt-out | FR-33, FR-35 |

Le voci escluse o rimandate dal product owner sono in `SPEC.md`.
