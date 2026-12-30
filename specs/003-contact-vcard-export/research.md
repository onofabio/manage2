# Research: Export vCard del contatto

## 1. Come si genera il file

- **Decision**: funzione propria in Python, senza librerie nuove.
- **Rationale**: servono una dozzina di proprietà di vCard 3.0, con le regole di escape e di
  ritorno a capo delle righe (RFC 2426 e 2425).
- **Alternatives**: libreria `vobject` (una dipendenza per poche righe); generazione nel browser
  (il permesso va deciso dal backend).

## 2. Come si scarica

- **Decision**: `GET /api/v1/contacts/{id}/vcard`, risposta `attachment`, usata da un normale
  collegamento in entrambe le schermate.
- **Rationale**: come il PDF del preventivo; il cookie di sessione viaggia da solo e la
  visibilità è la stessa di modifica ed eliminazione.
- **Alternatives**: un endpoint anche sotto l'azienda (la visibilità del contatto segue già
  l'azienda); file salvato e poi reindirizzato, come il vecchio CRM (resta pubblico).

## 3. Codifica e compatibilità

- **Decision**: UTF-8, righe CRLF piegate a 75 byte senza spezzare i caratteri.
- **Alternatives**: vCard 4.0 (la specifica chiede 3.0, come oggi).

La compatibilità con Contatti di Apple e Google Contatti (SC-004) si verifica a mano.
