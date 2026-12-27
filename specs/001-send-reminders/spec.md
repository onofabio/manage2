# Feature Specification: Invio automatico dei promemoria

**Feature Branch**: `001-send-reminders`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "Voglio creare uno script che invia i promemoria secondo i tempo indicati nella tabella reminder"

Riferimenti in `SPEC.md`: FR-63, FR-DATA-07, FR-61, sez. 7 (processi schedulati), NFR-10,
NFR-14, MIG-04, AC-62/63 (solo la parte di notifica). Gli ID `FR-001…` qui sotto valgono per
questa feature; quelli di `SPEC.md` sono sempre scritti come "SPEC FR-xx".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ricevere il promemoria al momento giusto (Priority: P1)

Chi è assegnato a un promemoria riceve un'email al momento indicato: la scadenza meno il
preavviso.

**Why this priority**: è lo scopo della feature.

**Independent Test**: si crea un promemoria con scadenza tra pochi minuti e si controlla che
ogni assegnato riceva una sola email all'orario previsto.

**Acceptance Scenarios**:

1. **Given** un promemoria aperto con scadenza 10:00, preavviso 30 minuti e due assegnati,
   **When** arrivano le 9:30, **Then** entro le 9:32 ciascuno riceve una sola email.
2. **Given** un promemoria con preavviso "alla scadenza", **When** arriva la scadenza, **Then**
   gli assegnati ricevono l'email.
3. **Given** un promemoria chiuso, o con "nessun avviso", **When** arriva la scadenza, **Then**
   non parte nessuna email.
4. **Given** una notifica già inviata, **When** l'invio automatico viene eseguito di nuovo,
   **Then** non parte una seconda email.
5. **Given** un promemoria già notificato, **When** si sposta la scadenza in avanti, **Then**
   arriva una nuova notifica al nuovo orario.

---

### User Story 2 - Non perdere notifiche dopo un guasto (Priority: P2)

Se il server di posta o l'invio automatico si fermano, le notifiche dovute partono alla
ripresa, senza doppioni e senza rovesciare sugli utenti lo storico degli anni passati.

**Why this priority**: un promemoria perso in silenzio è il danno peggiore per chi ci conta.

**Independent Test**: si rende irraggiungibile la posta, si fa maturare un promemoria, la si
ripristina e si controlla che arrivi una sola email.

**Acceptance Scenarios**:

1. **Given** la posta non raggiungibile al momento previsto, **When** torna disponibile entro
   24 ore, **Then** l'email parte.
2. **Given** due assegnati e l'invio fallito a entrambi, **When** si ritenta entro 24 ore,
   **Then** ciascuno riceve una sola email.
3. **Given** la prima attivazione su un database con promemoria passati, **When** l'invio
   automatico parte, **Then** non invia nulla di ciò che era dovuto prima dell'attivazione.

---

### User Story 3 - Provare senza scrivere a nessuno (Priority: P3)

Chi gestisce il sistema può eseguire l'invio in prova e vedere quali email partirebbero.

**Why this priority**: il database di sviluppo contiene utenti e promemoria veri; serve a
controllare le regole prima di attivare l'invio.

**Independent Test**: si esegue la prova con un promemoria dovuto: compare nell'elenco, non
parte nulla e l'esecuzione reale successiva lo invia.

**Acceptance Scenarios**:

1. **Given** un promemoria dovuto, **When** si esegue la prova, **Then** si vedono promemoria e
   destinatari, nessuna email parte e nulla risulta inviato.

### Edge Cases

- Assegnato rimosso (non più in `users`) o senza email valida: viene saltato e registrato nel
  log; gli altri ricevono. Se non resta nessuno, il problema è registrato nel log.
- Azienda, contatto o preventivo collegato non più esistente: nessuna email, registrato nel log.
- Promemoria salvato quando il momento di notifica è già passato ma la scadenza è futura:
  parte alla prima esecuzione utile. Se anche la scadenza è passata, non parte.
- Invio riuscito solo ad alcuni assegnati: il promemoria risulta notificato; i falliti non si
  ritentano e sono registrati nel log.
- Interruzione del programma durante un invio: il promemoria risulta notificato e non si
  ritenta.
- Scadenza anticipata dopo la notifica: non parte una seconda email.
- Promemoria chiuso, eliminato o spostato prima dell'invio: vale lo stato al momento
  dell'invio.
- Due esecuzioni sovrapposte: nessun doppione.
- Cambio dell'ora legale: nessuna notifica persa o ripetuta.
- Errore su un singolo promemoria: gli altri partono comunque.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Il sistema MUST controllare i promemoria da notificare ogni minuto, senza
  intervento manuale.
- **FR-002**: Il momento di notifica MUST essere scadenza meno preavviso, in ora locale
  Europe/Rome (SPEC FR-63).
- **FR-003**: MUST NOT essere notificati i promemoria chiusi né quelli con "nessun avviso".
- **FR-004**: Sono compresi i promemoria di aziende, contatti e preventivi, creati dal nuovo
  applicativo o dal legacy.
- **FR-005**: Ogni assegnato esistente e con email MUST ricevere un messaggio proprio.
- **FR-006**: L'email MUST essere in italiano e riportare: entità collegata (azienda, contatto
  con la sua azienda, o numero di preventivo con l'azienda), testo, tipo e scadenza
  (`DD/MM/YYYY HH:mm`).
- **FR-007**: Il sistema MUST ricordare sul promemoria stesso, in un nuovo campo "notificato
  il", quando è stato notificato. Il promemoria è da notificare se il campo è vuoto o precede
  il momento di notifica (così una scadenza spostata in avanti genera una nuova email, anche se
  modificata dal legacy).
- **FR-008**: Se l'invio fallisce per tutti i destinatari, MUST essere ritentato fino a 24 ore
  dal momento di notifica (o dall'ultima modifica, se successiva), poi abbandonato; l'abbandono
  si registra nel log se il job è attivo in quel momento. Se riesce almeno per uno, non
  si ritenta.
- **FR-009**: MUST NOT essere inviate notifiche il cui momento precede l'attivazione.
- **FR-010**: MUST esistere una modalità di prova che elenca le email senza inviarle e senza
  segnarle come inviate.
- **FR-011**: Ogni esecuzione MUST lasciare un log con inviate, saltate (con il motivo) e
  fallite, senza password.
- **FR-012**: Server di posta, credenziali e mittente MUST essere configurati con variabili
  d'ambiente. Non si usa la tabella `settings`, né per la configurazione né per lo stato.
- **FR-013**: La procedura di attivazione MUST dire come spegnere l'invio dei promemoria del
  legacy lasciando attivo il suo report giornaliero (SPEC MIG-04).
- **FR-014**: Il nuovo campo MUST essere aggiunto con una modifica solo additiva e facoltativa
  (vuoto ammesso), compatibile con il legacy, senza riscrivere i dati esistenti (SPEC MIG-06).

### Key Entities

- **Promemoria**: scadenza, preavviso, stato (aperto o chiuso), tipo, testo, assegnati, entità
  collegata. Questa feature aggiunge un solo campo, "notificato il" (`notifiedAt`, data e ora,
  vuoto ammesso) nella tabella `reminders`.
- **Utente**: destinatario, identificato dallo username; l'email è facoltativa.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Con posta funzionante, ogni notifica parte entro 2 minuti dal momento previsto.
- **SC-002**: Zero email doppie, anche dopo riavvii, ritentativi ed esecuzioni sovrapposte.
- **SC-003**: Zero notifiche perse quando la posta è irraggiungibile per meno di 24 ore
  (esclusi gli invii riusciti solo in parte e le interruzioni durante un invio).
- **SC-004**: Alla prima attivazione non parte nessuna email relativa al passato.

## Assumptions

- "Script" significa un programma eseguito in automatico sul server, parte di Manage 2.0, che
  sostituisce il job dei promemoria del legacy. Non ha schermate.
- I promemoria chiusi e quelli con "nessun avviso" non si notificano. **Cambia rispetto al
  legacy**, che non controlla lo stato e, con "nessun avviso", scrive comunque circa alla
  scadenza.
- La posta si configura dall'ambiente: la pagina Impostazioni (SPEC FR-90) non ha effetto su
  questo invio.
- La data di attivazione (FR-009) è anch'essa una variabile d'ambiente.
- L'invito calendario (SPEC FR-62) è fuori da questa feature.
- L'invio non scrive nello storico e non deve comparire nel report giornaliero. Del promemoria
  modifica solo "notificato il", senza cambiare la data di ultimo aggiornamento.
- Le finestre di 24 ore sono un valore scelto ora, non presente in `SPEC.md`.
- Prima del codice, `SPEC.md` va aggiornata con le regole nuove (FR-003, FR-007…FR-010,
  FR-012, FR-014; sez. 7 e MIG-06).
- Il nuovo campo è una deroga alla regola "nessuna migrazione nella prima versione"
  (costituzione, principio II; SPEC v0.6): vanno aggiornate entrambe.
