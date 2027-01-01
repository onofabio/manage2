# Feature Specification: Allegati dell'azienda

**Feature Branch**: `005-company-attachments`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "Implementa la possibilità aggiungere allegati alle aziende. Devono poi
essere scaricabili dal tab dedicato nella pagina di modifica azienda."

Riferimenti in `SPEC.md`: FR-80, FR-14, FR-19, FR-AUTH-01, FR-AUTH-02, FR-AUTH-03, FR-DATA-05,
FR-DATA-06, NFR-05, NFR-12, NFR-16, MIG-05. Gli ID `FR-001…` qui sotto valgono per questa feature;
quelli di `SPEC.md` sono sempre scritti come "SPEC FR-xx".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Caricare un allegato e riscaricarlo (Priority: P1)

Nella scheda *Allegati* dell'azienda un utente carica uno o più file, li vede in elenco e li
scarica quando servono.

**Why this priority**: è lo scopo della feature.

**Independent Test**: si carica un file su un'azienda, si riapre la scheda e si scarica: il file è
identico all'originale.

**Acceptance Scenarios**:

1. **Given** un utente che può modificare l'azienda, **When** carica un PDF, **Then** l'elenco lo
   mostra con nome, dimensione, data e autore, e il contatore della scheda aumenta di uno.
2. **Given** un allegato in elenco, **When** l'utente lo scarica, **Then** riceve un file identico
   a quello caricato, con il suo nome.
3. **Given** più file scelti insieme, di cui uno troppo grande, **When** li carica, **Then** gli
   altri vengono caricati e per quello rifiutato si legge il nome e il motivo.
4. **Given** un utente che vede l'azienda ma non può modificarla, **When** apre la scheda,
   **Then** può scaricare ma non caricare.
5. **Given** un utente che non vede l'azienda, **When** richiede l'elenco o un file, **Then** non
   ottiene nulla e non viene a sapere se esistono.
6. **Given** un utente non autenticato, **When** richiede un file, **Then** viene rifiutato.

---

### User Story 2 - Eliminare un allegato (Priority: P2)

Chi può eliminare toglie un allegato caricato per errore o superato.

**Why this priority**: senza, un file sbagliato resta per sempre.

**Independent Test**: si elimina un allegato confermando, e non è più in elenco né scaricabile.

**Acceptance Scenarios**:

1. **Given** un allegato, **When** l'utente preme il cestino, **Then** una conferma indica il nome
   del file e che sarà eliminato definitivamente.
2. **Given** la conferma aperta, **When** l'utente annulla, **Then** nulla cambia.
3. **Given** la conferma, **When** l'utente conferma, **Then** l'allegato sparisce dall'elenco e
   il file non è più conservato.
4. **Given** l'eliminazione riservata agli amministratori, **When** un utente non amministratore
   apre la scheda, **Then** non vede il cestino e non può eliminare in altro modo.

---

### User Story 3 - Gli allegati seguono l'azienda (Priority: P3)

Eliminando un'azienda spariscono anche i file dei suoi allegati, dopo che la conferma lo ha detto.

**Why this priority**: evita file orfani, non più raggiungibili.

**Independent Test**: si elimina un'azienda con allegati e i relativi file non restano.

**Acceptance Scenarios**:

1. **Given** un'azienda con due allegati, **When** si apre la conferma di eliminazione, **Then**
   li conta tra ciò che sparisce.
2. **Given** la conferma, **When** si elimina l'azienda, **Then** non restano né le voci né i file.

### Edge Cases

- File vuoto, troppo grande o di tipo non ammesso: rifiutato con il motivo; non resta nulla.
- Due file con lo stesso nome: restano entrambi, distinti da data e autore.
- Nome molto lungo o con caratteri particolari: il file si carica comunque; il nome mostrato viene
  ripulito e, se serve, accorciato conservando l'estensione.
- Nome che contiene un percorso (`../`): non influisce su dove il file viene salvato.
- File non più presente sul server: lo scaricamento avvisa che non è disponibile; la voce si può
  eliminare.
- Caricamento interrotto o fallito: non compare alcuna voce e non resta un file a metà.
- Allegato caricato da un utente poi rimosso: l'autore resta indicato.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chi vede un'azienda MUST poterne vedere l'elenco degli allegati e scaricarli.
- **FR-002**: Caricare MUST richiedere il diritto di modifica sull'azienda (SPEC FR-AUTH-02).
- **FR-003**: L'utente MUST poter scegliere uno o più file; ognuno è accettato o rifiutato per
  conto proprio.
- **FR-004**: Ogni file MUST avere al massimo 20 MB e non essere vuoto.
- **FR-005**: MUST essere ammessi solo documenti, fogli di calcolo, presentazioni, testi,
  immagini, email, archivi zip e file firmati (pdf, doc, docx, xls, xlsx, ppt, pptx, odt, ods,
  odp, txt, csv, rtf, xml, jpg, jpeg, png, gif, webp, heic, eml, msg, zip, p7m).
- **FR-006**: L'elenco MUST mostrare nome, dimensione, data e ora di caricamento e autore, dal
  più recente.
- **FR-007**: Il file scaricato MUST essere identico a quello caricato e arrivare come download,
  senza essere eseguito o interpretato dall'applicazione.
- **FR-008**: I file MUST NOT essere raggiungibili con un indirizzo pubblico: si ottengono solo
  dopo il controllo di accesso e visibilità (SPEC NFR-05).
- **FR-009**: Eliminare MUST richiedere il diritto di eliminazione (SPEC FR-AUTH-03) e una
  conferma esplicita (SPEC NFR-16); rimuove la voce e il file.
- **FR-010**: Eliminare l'azienda MUST eliminare anche i file dei suoi allegati.
- **FR-011**: Caricamento ed eliminazione MUST scrivere nello storico (SPEC FR-DATA-05). Lo
  scaricamento non scrive.
- **FR-012**: La scheda MUST avere testi in italiano e inglese e funzionare da 320 px.
- **FR-013**: Gli allegati già registrati nel database MUST restare visibili, senza modifiche ai
  dati esistenti.
- **FR-014**: I file caricati MUST essere compresi nei salvataggi (backup) dell'installazione e
  MUST NOT essere persi con un aggiornamento.

### Key Entities

- **Allegato**: un file legato a un'azienda, con nome, autore e date di caricamento.
- **Azienda**: ne determina chi lo vede, chi lo carica e quando sparisce.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un utente carica un file e lo ritrova in elenco in meno di 30 secondi.
- **SC-002**: Il 100% dei file scaricati coincide con l'originale.
- **SC-003**: Nessun utente ottiene un allegato di un'azienda che non può vedere.
- **SC-004**: Dopo l'eliminazione di un allegato o di un'azienda non restano file orfani.

## Assumptions

- "Pagina di modifica azienda" è la scheda azienda (SPEC FR-14); la scheda *Allegati* esiste già,
  oggi senza contenuto.
- Il limite di 20 MB per file e l'elenco dei tipi ammessi sono scelte per difetto; non c'è un
  limite allo spazio totale.
- Gli allegati sono solo dell'azienda (SPEC FR-80): non di contatti o preventivi.
- Nessuna anteprima, rinomina, descrizione o sostituzione di un file.
- Nessun antivirus sui file caricati.
- Nel vecchio CRM la funzione non era finita: nel dump c'è una sola voce. Il suo file, se serve,
  va copiato a mano nel nuovo archivio (SPEC MIG-05).
- Prima del codice si precisano SPEC FR-80 e FR-DATA-06, e il testo di FR-19 che oggi lascia i
  file al vecchio CRM. A sviluppo finito la voce passa in `ROADMAP.md` tra le Fatte.
