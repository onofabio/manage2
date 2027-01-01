# Research: export delle aziende

## Richiesta

- **Decision**: `POST /api/v1/companies/export` con filtri, ordinamento, campi e formato in JSON;
  il frontend salva la risposta come file.
- **Rationale**: scrive nello storico, quindi non è una GET; l'elenco dei campi è lungo; gli
  errori si mostrano nella finestra invece di aprire una pagina.
- **Alternatives**: link GET (filtri e ricerca nell'URL e nei log, errori poco leggibili).

## Stessi filtri dell'elenco

- **Decision**: lo schema della richiesta estende `CompanyListParams` (pagina ignorata) e la
  repository usa le stesse condizioni, visibilità e ordinamento.
- **Rationale**: il numero di righe non può divergere dal conteggio a video (SC-001).

## Libreria Excel

- **Decision**: `openpyxl` in modalità di sola scrittura.
- **Rationale**: solo Python, nessun pacchetto di sistema; permette di dichiarare il tipo di ogni
  cella.
- **Alternatives**: `XlsxWriter` (equivalente, ma non rilegge i file nei test); HTML rinominato
  `.xls` (Excel avvisa che il formato non corrisponde).

## Formule e caratteri

- **XLSX**: ogni testo è una cella di tipo stringa, anche se inizia con `=`; si tolgono i
  caratteri di controllo non ammessi e si tronca a 32.767 caratteri.
- **CSV**: UTF-8 con BOM, `;`, fine riga CRLF, virgolette dove servono. Ai testi che iniziano con
  `=`, `+`, `-`, `@`, tabulazione o ritorno a capo si antepone un apostrofo. **Conseguenza**: nel
  CSV un telefono `+39…` appare come `'+39…`. È il prezzo per non far eseguire formule; il file
  Excel non ha apostrofi. Nel CSV gli zeri iniziali possono essere tolti da Excel all'apertura.

## Dati del contatto chiave

- **Decision**: i campi sono quelli mostrati nella scheda azienda (`customer.contact*`); l'opt-out
  viene dal contatto con `keyContact = 1`, letto in una sola query. Senza contatto, cella vuota.

## Lingua

- **Decision**: quella della sessione; intestazioni ed etichette stanno nel backend, copiate dai
  testi del frontend.

## Storico

- **Decision**: "Exported companies: <n> (csv|xlsx)", `entityType = CUSTOMER`, `idEntity = 0`,
  come le voci delle impostazioni. Nel report giornaliero appare con "on CUSTOMER 0".

## Scelta ricordata

- **Decision**: `localStorage` per utente (formato e campi); le chiavi non più valide si ignorano.
