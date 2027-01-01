# Feature Specification: Export delle aziende in CSV o Excel

**Feature Branch**: `006-company-export`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "Voglio consentire l'export delle aziende in formato csv o excel.
Esporta i dati secondo i filtri definite nella pagina di elenco aziende. Il file esportato non deve
tenere in cosiderazione la paginazione"

Riferimenti in `SPEC.md`: FR-21, FR-10, FR-11, FR-12, FR-35, FR-AUTH-01, FR-DATA-05, NFR-07,
NFR-12, sez. 3.2 (EXPORT_CSV) e 4.2. Gli ID `FR-001…` qui sotto valgono per questa feature;
quelli di `SPEC.md` sono sempre scritti come "SPEC FR-xx".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Esportare ciò che si sta guardando (Priority: P1)

Nell'elenco aziende un utente imposta ricerca e filtri, sceglie CSV o Excel e scarica un file con
tutte le aziende che corrispondono, non solo quelle della pagina a video.

**Why this priority**: è lo scopo della feature.

**Independent Test**: con più risultati di una pagina si esporta e si contano le righe.

**Acceptance Scenarios**:

1. **Given** 250 aziende filtrate e 100 righe per pagina, **When** l'utente esporta dalla seconda
   pagina, **Then** il file contiene tutte le 250.
2. **Given** ricerca e filtri impostati, **When** esporta, **Then** il file contiene esattamente le
   aziende che l'elenco conta, nello stesso ordinamento.
3. **Given** nessun filtro, **When** esporta, **Then** ottiene tutte le aziende che può vedere.
4. **Given** un utente senza visibilità su tutte le aziende, **When** esporta, **Then** il file
   contiene solo quelle che vede.

---

### User Story 2 - Scegliere i campi (Priority: P2)

Prima di scaricare, l'utente sceglie quali campi mettere nel file. Sono già selezionati quelli che
vede nell'elenco.

**Why this priority**: evita di portare fuori dati che non servono e di ripulire il file a mano.

**Independent Test**: si esporta con la scelta predefinita e poi con una scelta diversa, e si
confrontano le colonne.

**Acceptance Scenarios**:

1. **Given** un utente che non ha mai scelto, **When** apre l'esportazione, **Then** sono
   selezionati i soli campi dell'elenco.
2. **Given** alcuni campi aggiunti e altri tolti, **When** esporta, **Then** il file ha solo le
   colonne selezionate.
3. **Given** una scelta fatta in precedenza, **When** riapre l'esportazione, **Then** la ritrova, e
   può tornare a quella predefinita con un comando.
4. **Given** nessun campo selezionato, **When** prova a esportare, **Then** non può.
5. **Given** l'email o il cellulare del contatto chiave tra i campi, **When** esporta, **Then** il
   file ha anche la colonna opt-out.

---

### User Story 3 - Usare il file (Priority: P2)

Il file si apre in Excel o in un altro foglio di calcolo con le colonne separate, le intestazioni
leggibili e i dati integri.

**Why this priority**: un file da sistemare a mano vale poco.

**Independent Test**: si aprono i due formati con Excel in italiano.

**Acceptance Scenarios**:

1. **Given** dati con accenti, punti e virgola, virgolette e ritorni a capo, **When** si apre il
   file, **Then** ogni valore sta nella sua cella, come scritto.
2. **Given** CAP, P.IVA e telefoni che iniziano per zero, **When** si apre il file Excel,
   **Then** lo zero resta.
3. **Given** un testo che inizia con `=`, `+`, `-` o `@`, **When** si apre il file, **Then** è
   mostrato come testo e non viene calcolato.

---

### User Story 4 - Solo chi è autorizzato (Priority: P1)

L'esportazione è riservata a chi ha il permesso di esportare.

**Why this priority**: porta fuori dall'applicazione dati di clienti e persone.

**Independent Test**: un utente senza permesso non vede i comandi e non ottiene il file.

**Acceptance Scenarios**:

1. **Given** un utente senza il permesso di esportazione, **When** apre l'elenco, **Then** non vede
   il comando, e una richiesta diretta è rifiutata.
2. **Given** un utente non autenticato, **When** richiede il file, **Then** è rifiutato.
3. **Given** un'esportazione riuscita, **When** si consulta lo storico, **Then** risulta chi l'ha
   fatta, quando, in che formato e quante aziende conteneva.

### Edge Cases

- Nessuna azienda corrisponde: il file contiene solo le intestazioni.
- Campo vuoto o con il solo "-" (usato dal vecchio CRM): cella vuota.
- Utente assegnato o referrer non più esistenti: si riporta il valore registrato, o la cella resta
  vuota se del referrer manca il nome.
- Testo più lungo del limite di una cella Excel: viene troncato senza far fallire l'export.
- Aziende modificate durante l'export: il file fotografa il momento della richiesta.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: L'elenco aziende MUST offrire l'esportazione in CSV e in Excel (`.xlsx`).
- **FR-002**: L'esportazione MUST richiedere il permesso EXPORT_CSV, per entrambi i formati; gli
  amministratori lo hanno.
- **FR-003**: Il file MUST contenere le aziende che soddisfano ricerca e filtri in uso
  nell'elenco, nello stesso ordinamento, **senza paginazione**.
- **FR-004**: MUST rispettare la visibilità dell'utente (SPEC FR-AUTH-01).
- **FR-005**: L'utente MUST poter scegliere i campi da esportare, almeno uno, tra: ragione
  sociale, contatto (nome e cognome), forma giuridica, tipo, attiva, status, priorità, utenti
  assegnati, referrer, P.IVA, codice fiscale, dipendenti, fatturato, indirizzo, CAP, città, provincia, nazione (legale e
  operativa), telefono, fax, email, PEC, sito (e i corrispondenti operativi), contatto chiave
  (titolo, nome, cognome, ruolo, email, cellulare, opt-out), note, data di inserimento, ultima
  modifica, numero di preventivi, note e promemoria aperti.
- **FR-005b**: La scelta predefinita MUST essere quella dei campi dell'elenco: ragione sociale,
  contatto, città, provincia, nazione, status, utenti assegnati, data di inserimento, numero di
  preventivi, note e promemoria aperti.
- **FR-005c**: La scelta MUST essere ricordata per utente sul suo dispositivo, con un comando per
  tornare a quella predefinita. Le colonne seguono l'ordine dell'elenco di FR-005.
- **FR-005d**: Se si esporta l'email o il cellulare del contatto chiave, il file MUST contenere
  anche la colonna opt-out.
- **FR-006**: I campi nascosti nell'applicazione (SPEC sez. 4.2) MUST NOT essere esportati.
- **FR-007**: Intestazioni, valori sì/no ed etichette di tipo, status e priorità MUST essere nella
  lingua dell'utente (italiano o inglese), come a video.
- **FR-008**: Il CSV MUST aprirsi correttamente in Excel in italiano: separatore `;`, accenti
  leggibili, valori con separatori o ritorni a capo protetti.
- **FR-009**: In entrambi i formati i testi MUST NOT essere interpretati come formule; in Excel
  codici e telefoni restano testo, date e numeri sono tali.
- **FR-010**: Il file MUST essere generato a ogni richiesta, non restare sul server e avere un
  nome con la data (`aziende-AAAA-MM-GG`).
- **FR-011**: Ogni esportazione MUST essere registrata nello storico.
- **FR-012**: Comando e scelta dei campi MUST funzionare da 320 px.

### Key Entities

- **Azienda**: una riga del file, con il suo contatto chiave.
- **Utente**: ne determina permesso, visibilità e lingua.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Le righe del file sono quante le aziende contate dall'elenco, nel 100% dei casi.
- **SC-002**: 5.000 aziende si esportano in meno di 10 secondi.
- **SC-003**: I due formati si aprono in Excel senza correzioni a mano.
- **SC-004**: Nessun utente ottiene aziende che non vede, o un file senza il permesso.

## Assumptions

- Rispetto al wizard di SPEC FR-21 restano il download e la scelta dei campi; al posto dei filtri
  propri si usano quelli dell'elenco e non c'è l'anteprima. Prima del codice si aggiorna SPEC
  FR-21.
- Un solo foglio, una riga per azienda: gli altri contatti, i preventivi e le note di ciascuna non
  si esportano.
- Il contatto chiave in opt-out è esportato; la colonna che lo segnala accompagna email e
  cellulare. Chi usa il file per comunicazioni commerciali deve escluderlo (SPEC FR-35).
- La registrazione nello storico serve a sapere chi ha portato fuori dati (SPEC NFR-07); comparirà
  nel report giornaliero.
- Fuori perimetro: export dei contatti (SPEC FR-33), import, filtri salvati, export pianificato.
