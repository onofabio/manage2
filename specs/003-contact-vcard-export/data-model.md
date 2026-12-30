# Data model: Export vCard del contatto

Nessuna modifica allo schema e nessuna scrittura.

| Dato | Proprietà vCard |
|---|---|
| `contacts.lastName`, `firstName`, `title` | `N:cognome;nome;;titolo;` |
| titolo, nome, cognome | `FN` |
| `customer.company` dell'azienda collegata | `ORG` |
| `contacts.role` | `TITLE` |
| `contacts.email` | `EMAIL;TYPE=INTERNET,PREF` |
| `contacts.email2` | `EMAIL;TYPE=INTERNET` |
| `contacts.phone` | `TEL;TYPE=VOICE,PREF` |
| `contacts.mobile` | `TEL;TYPE=CELL,VOICE` |
| `contacts.officePhone`, `officePhone2` | `TEL;TYPE=WORK,VOICE` |
| `contacts.website` | `URL` |
| `contacts.note` | `NOTE` |

Regole:

- Un valore vuoto, di soli spazi o uguale a `-` si omette. `N` e `FN` ci sono sempre.
- `FN` senza titolo, nome e cognome: azienda, poi email, poi `Contatto`.
- Nei testi si fa l'escape di `\`, `;`, `,` e dei ritorni a capo; i caratteri di controllo si
  tolgono.
- I campi nascosti (indirizzo, VIP, testo libero `company`) non si leggono.
