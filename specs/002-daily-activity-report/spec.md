# Feature Specification: Report giornaliero delle attività

**Feature Branch**: `002-daily-activity-report`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: vuota. Ricavata dalla conversazione: portare in Manage 2.0 l'invio
quotidiano delle attività, oggi fatto dal vecchio CRM.

Riferimenti in `SPEC.md`: FR-100, FR-96b, FR-DATA-05, sez. 7 (processi schedulati), MIG-04,
AC-100. Gli ID `FR-001…` qui sotto valgono per questa feature; quelli di `SPEC.md` sono sempre
scritti come "SPEC FR-xx".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ricevere il riepilogo della giornata (Priority: P1)

Alle 19:00 i destinatari ricevono un'email con, per ogni utente, le azioni fatte nella giornata,
con nomi leggibili di aziende, contatti e preventivi.

**Why this priority**: è lo scopo della feature.

**Independent Test**: si fanno alcune attività con due utenti, si esegue il report e si
controlla il contenuto dell'email.

**Acceptance Scenarios**:

1. **Given** l'utente "mario" ha aggiornato un'azienda e aggiunto una nota, **When** arrivano le
   19:00, **Then** l'email ha la sezione "User: mario" con due righe che riportano il nome
   dell'azienda.
2. **Given** nessuna attività nella giornata, **When** arrivano le 19:00, **Then** l'email parte
   con il testo "NO ACTIVITIES TODAY".
3. **Given** un utente senza attività, **When** arriva il report, **Then** non ha una sezione.
4. **Given** un promemoria aggiunto a un'azienda, **When** arriva il report, **Then** la riga
   riporta l'azienda di quel promemoria.
5. **Given** un'attività su un record poi eliminato, **When** arriva il report, **Then** la riga
   compare comunque e il report parte.

---

### User Story 2 - Scegliere chi lo riceve (Priority: P2)

L'amministratore gestisce i destinatari nella pagina Impostazioni.

**Why this priority**: il campo esiste già ma oggi non ha effetto.

**Independent Test**: si cambiano i destinatari e si controlla chi riceve il report successivo.

**Acceptance Scenarios**:

1. **Given** due indirizzi salvati, **When** parte il report, **Then** entrambi lo ricevono.
2. **Given** nessun destinatario, **When** arriva l'ora del report, **Then** non parte nulla e il
   log ne dice il motivo.

---

### User Story 3 - Passare dal vecchio al nuovo senza doppioni (Priority: P3)

Chi gestisce il server prova il report senza inviarlo, spegne quello del vecchio CRM e attiva il
nuovo.

**Why this priority**: serve per la messa in produzione (MIG-04).

**Independent Test**: si esegue la prova senza invio e si verifica che non parta nessuna email.

**Acceptance Scenarios**:

1. **Given** il report non ancora abilitato, **When** scatta l'orario, **Then** non parte nulla.
2. **Given** una prova senza invio, **When** viene eseguita, **Then** si vedono destinatari e
   testo e non parte nulla.
3. **Given** il report attivo, **When** passa una giornata, **Then** viene avviato una sola volta,
   alle 19:00.

### Edge Cases

- Server di posta irraggiungibile: l'errore è nel log e non ci sono nuovi tentativi automatici.
- Alcuni destinatari rifiutati: gli altri ricevono; il log dice quanti sono falliti.
- Server spento alle 19:00: il report di quel giorno non parte e non viene recuperato.
- Avvio a mano: invia ogni volta, anche se il report del giorno è già partito.
- Attività di un utente poi eliminato: non va persa dal report.
- Messaggio di storico di tipo non previsto: compare con tipo e numero del record.
- Testi con ritorni a capo o caratteri speciali: non alterano intestazioni né struttura.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Il sistema MUST inviare ogni giorno alle 19:00 (ora di Roma) un report delle
  attività, anche nei giorni festivi.
- **FR-002**: Il report MUST contenere le attività dalle 00:00 all'ora di invio, raggruppate per
  utente e in ordine cronologico, comprese quelle fatte dal vecchio CRM.
- **FR-003**: Il formato MUST restare quello di oggi: oggetto "Activities daily report", testo in
  inglese, sezioni "User: <nome>", righe "<azione> on <tipo> <riferimento>".
- **FR-004**: Il riferimento MUST essere leggibile: nome dell'azienda; nome del contatto e
  azienda; numero del preventivo e azienda. Note e promemoria MUST riportare il record a cui
  appartengono.
- **FR-005**: Un record eliminato o non riconoscibile MUST NOT bloccare il report.
- **FR-006**: Senza attività il testo MUST essere "NO ACTIVITIES TODAY".
- **FR-007**: I destinatari MUST essere quelli salvati nelle Impostazioni (SPEC FR-96b), senza
  indirizzi fissi nel programma.
- **FR-008**: L'invio MUST essere avviato una sola volta al giorno dalla pianificazione. Il sistema
  MUST NOT registrare l'avvenuto invio, né nelle impostazioni né altrove nel database.
- **FR-009**: L'invio MUST essere abilitato in modo esplicito e MUST offrire una prova che non
  spedisce e non lascia tracce.
- **FR-010**: Il report MUST usare lo stesso server di posta e mittente delle email dei
  promemoria.
- **FR-011**: Il log MUST riportare esito e conteggi, senza password, indirizzi né testo del
  report.
- **FR-012**: La documentazione di installazione MUST spiegare come attivarlo, come spegnere il
  solo report del vecchio CRM e come tornare indietro.

### Key Entities

- **Evento di storico**: chi, quando, che azione, su quale record. Letto, mai modificato.
- **Utente**: intestazione di ogni sezione.
- **Destinatari del report**: elenco di email nelle Impostazioni (al massimo 20).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In condizioni normali il report arriva entro le 19:05.
- **SC-002**: Il 100% delle attività registrate nella giornata fino all'invio compare nel report.
- **SC-003**: Con la sola pianificazione, ogni destinatario riceve al massimo un report al giorno.
- **SC-004**: Le righe su note e promemoria indicano l'azienda o il contatto giusto nel 100% dei
  casi in cui il record esiste.
- **SC-005**: L'amministratore cambia i destinatari in meno di 1 minuto, senza interventi sul
  server.

## Assumptions

- Come oggi, le attività fatte dopo l'invio non entrano in nessun report. Coprire le 24 ore
  precedenti sarebbe una modifica a SPEC FR-100.
- Rispetto al vecchio CRM si correggono i riferimenti sbagliati sui promemoria.
- Il job non scrive nel database (scelta del product owner): niente doppioni, recuperi o nuovi
  tentativi gestiti dal programma.
- Il report del vecchio CRM va spento quando si attiva il nuovo (SPEC MIG-04).
- L'invio con Gmail dipende da credenziali valide: nell'ultima prova sono state rifiutate.
- Prima del codice vanno aggiornati in `SPEC.md`: sez. 5.10, sez. 7 e la nota di SPEC FR-96b.
- Nessuna eliminazione di dati, quindi nessuna nuova conferma (NFR-16).
- Fuori perimetro: consultazione dello storico (SPEC FR-101), dashboard, scelta dell'orario
  dall'interfaccia.
