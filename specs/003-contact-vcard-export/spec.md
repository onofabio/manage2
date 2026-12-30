# Feature Specification: Export vCard del contatto

**Feature Branch**: `003-contact-vcard-export`

**Created**: 2026-12-30

**Status**: Draft

**Input**: User description: "Export vCard del contatto"

Riferimenti in `SPEC.md`: FR-32, FR-31, FR-AUTH-01, FR-14, NFR-05, NFR-12, sez. 4.2. Gli ID
`FR-001…` qui sotto valgono per questa feature; quelli di `SPEC.md` sono sempre scritti come
"SPEC FR-xx".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Salvare un contatto in rubrica (Priority: P1)

Dalla pagina Contatti, un utente scarica la scheda vCard di un contatto e la apre nella rubrica
del telefono o del computer.

**Why this priority**: è lo scopo della feature.

**Independent Test**: si scarica la vCard di un contatto compilato e la si importa in una rubrica.

**Acceptance Scenarios**:

1. **Given** un contatto con nome, azienda, ruolo, email e telefoni, **When** l'utente scarica la
   vCard e la importa, **Then** la rubrica mostra quei dati nei campi corrispondenti.
2. **Given** un contatto che l'utente vede ma non può modificare, **When** apre l'elenco,
   **Then** può comunque scaricare la vCard.
3. **Given** un contatto che l'utente non vede, **When** ne richiede la vCard, **Then** non la
   ottiene e non viene a sapere se il contatto esiste.
4. **Given** un utente non autenticato, **When** richiede una vCard, **Then** viene rifiutato.

---

### User Story 2 - Scaricarla dalla scheda dell'azienda (Priority: P2)

La stessa azione è disponibile nella scheda *Contatti* dell'azienda.

**Why this priority**: è l'altro punto in cui si consultano i contatti.

**Independent Test**: si scarica la vCard dalla scheda di un'azienda.

**Acceptance Scenarios**:

1. **Given** la scheda Contatti di un'azienda, **When** l'utente scarica la vCard di un contatto,
   **Then** ottiene lo stesso file della pagina Contatti.
2. **Given** uno schermo largo 320 px, **When** si apre l'elenco, **Then** l'azione è
   raggiungibile senza scorrimento laterale.

### Edge Cases

- Campo vuoto o con il solo "-" (usato dal vecchio CRM): non compare nella vCard.
- Contatto senza nome né cognome: il nome mostrato è l'azienda o, in mancanza, l'email.
- Contatto senza azienda, o con azienda non più esistente: la vCard non riporta l'azienda.
- Accenti, virgole, punti e virgola e ritorni a capo: arrivano in rubrica come scritti e non
  possono aggiungere campi.
- Nome del file con caratteri non ammessi: vengono sostituiti.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Chi vede un contatto MUST poterne scaricare la vCard (SPEC FR-AUTH-01), senza
  altri permessi.
- **FR-002**: La vCard MUST riportare, se compilati: titolo, nome, cognome, azienda collegata,
  ruolo, le due email, telefono, cellulare, i due telefoni d'ufficio, sito web e nota.
- **FR-003**: La vCard MUST NOT riportare i campi nascosti (SPEC sez. 4.2) né dati interni.
- **FR-004**: Il file MUST essere in formato vCard 3.0, come oggi, con estensione `.vcf` e nome
  ricavato dal nome del contatto.
- **FR-005**: Il file MUST essere generato a ogni richiesta e consegnato solo a chi è
  autorizzato; non deve restare sul server (SPEC NFR-05).
- **FR-006**: L'azione MUST essere disponibile nella pagina Contatti e nella scheda Contatti
  dell'azienda, con testi in italiano e inglese.
- **FR-007**: Lo scaricamento MUST NOT modificare dati.

### Key Entities

- **Contatto**: la persona esportata.
- **Azienda**: ne fornisce il nome, se collegata.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un utente salva un contatto in rubrica in meno di 30 secondi e senza ricopiare
  dati.
- **SC-002**: Il 100% dei campi compilati tra quelli previsti arriva in rubrica, accenti
  compresi.
- **SC-003**: Nessun utente ottiene la vCard di un contatto che non può vedere.
- **SC-004**: La vCard si importa senza errori in Contatti di Apple e in Google Contatti.

## Assumptions

- Basta la visibilità del contatto: il permesso EXPORT_CSV riguarda gli export di massa.
- L'opt-out non impedisce di scaricare il singolo contatto: riguarda gli export marketing (SPEC
  FR-35).
- La nota è inclusa, come nel vecchio CRM, anche se può contenere appunti interni.
- Rispetto al vecchio CRM: l'azienda è quella collegata e non il campo di testo nascosto;
  l'indirizzo, anch'esso nascosto, non si esporta; si aggiungono titolo e ruolo.
- Lo scaricamento non scrive nello storico, che registra creazioni, modifiche ed eliminazioni.
- Prima del codice si precisa SPEC FR-32 in `SPEC.md`. A sviluppo finito la voce passa in
  `ROADMAP.md` tra le Fatte.
- Fuori perimetro: export di più contatti insieme, export CSV (SPEC FR-33), import di vCard.
