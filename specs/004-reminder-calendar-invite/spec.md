# Feature Specification: Invito di calendario dei promemoria

**Feature Branch**: `004-reminder-calendar-invite` | **Created**: 2026-12-31 | **Status**: Approved
**Input**: inviare agli assegnati, al salvataggio di un promemoria, una mail in formato calendario con
il preavviso del promemoria; in più, scaricare un file `.ics`. Requisito: `SPEC.md` FR-62.

## User Scenarios & Testing

### User Story 1 - Ricevere l'appuntamento (P1)

Chi è assegnato riceve l'invito e lo aggiunge al proprio calendario dalla mail.

1. **Given** un promemoria con scadenza futura 10:00, preavviso 30 minuti, due assegnati, **When** si
   salva, **Then** ciascuno riceve un invito 10:00–10:30 Europe/Rome con avviso 30 minuti prima.
2. **Given** un promemoria già inviato, **When** cambiano scadenza, preavviso, tipo o testo,
   **Then** gli assegnati ricevono l'invito aggiornato dello stesso evento; un assegnato aggiunto
   riceve l'invito, e se cambiano solo gli assegnati gli altri non ricevono nulla.
3. **Given** un salvataggio senza modifiche, una chiusura o una riapertura, **Then** non parte nulla.

### User Story 2 - Annullamento (P1)

1. **Given** un promemoria con scadenza futura, **When** si elimina (da solo o con la sua azienda),
   **Then** gli assegnati ricevono l'annullamento dello stesso evento.
2. **When** un assegnato viene rimosso, **Then** solo lui riceve l'annullamento.
3. **When** si annulla la conferma di eliminazione, **Then** non parte e non si elimina nulla.

### User Story 3 - Scaricare il file (P2)

Chi vede l'azienda scarica dalla scheda *Promemoria* il file `.ics` di un promemoria, anche se la
posta non è configurata.

### Edge Cases

- Scadenza passata: nessuna mail, né invito né annullamento; il file si scarica comunque.
- Nuova scadenza nel passato per un promemoria futuro: nessuna mail, l'evento già in calendario resta.
- Modifica di un promemoria chiuso: nessun invito. Eliminazione di un chiuso con scadenza futura:
  annullamento.
- Assegnato senza indirizzo valido o non più utente: saltato e scritto nel log.
- Posta non configurata o irraggiungibile: il salvataggio riesce; l'errore va nel log, senza nuovi
  tentativi.

## Requirements

- **FR-001**: invito a ogni assegnato con indirizzo valido, alla creazione e alle modifiche rilevanti.
- **FR-002**: evento di 30 minuti dalla scadenza, fuso Europe/Rome, con avviso pari al preavviso
  (nessun avviso se il promemoria non ne ha).
- **FR-003**: stesso identificativo per aggiornamenti e annullamenti.
- **FR-004**: annullamento su eliminazione e rimozione di un assegnato; niente su chiusura.
- **FR-005**: la posta non blocca mai il salvataggio né l'eliminazione.
- **FR-006**: download `.ics` con la visibilità dell'azienda.
- **FR-007**: la conferma di eliminazione dice che parte l'annullamento (NFR-16).

## Success Criteria

- **SC-001**: l'evento si aggiunge al calendario dalla mail, senza ricopiare i dati.
- **SC-002**: un aggiornamento non crea un secondo evento.

## Assumptions

- Si riusa la configurazione di posta dei promemoria; l'invio si abilita a parte.
- Le risposte all'invito non sono registrate nel CRM.
- Solo promemoria delle aziende: quelli su contatti e preventivi non sono ancora gestiti (FR-60).
