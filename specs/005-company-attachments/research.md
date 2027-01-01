# Research: Allegati dell'azienda

## Dove stanno i file

- **Decision**: `storage_dir/attachments/<32 caratteri casuali>.<estensione>`; la colonna `path`
  contiene solo questo nome, `fileName` il nome originale ripulito (max 100 caratteri).
- **Rationale**: il nome scelto dall'utente non tocca il disco (niente percorsi o collisioni); la
  cartella è già scrivibile dal servizio (`ReadWritePaths`) e già salvata da `manage2-backup.sh`.
- **Alternatives**: file nel database (backup pesanti); cartella per azienda (inutile a questa
  scala).

## Righe nate nel vecchio CRM

- **Decision**: di `path` si usa solo il nome del file, cercato in `storage_dir/attachments`. Se
  manca, l'elenco dice `available: false` e non offre il download.
- **Rationale**: nel dump c'è una riga sola; nessuno script di migrazione per un file (MIG-05).

## Dimensione

- **Decision**: si legge dal file, non si aggiunge una colonna.
- **Rationale**: nessuna migrazione; poche righe per azienda.

## Caricamento

- **Decision**: un file per richiesta `multipart/form-data`; il frontend invia i file scelti uno
  dopo l'altro. Il backend copia a blocchi in un file temporaneo nella stessa cartella, si ferma
  oltre 20 MB, rinomina, poi scrive riga e storico. Se il commit fallisce il file viene tolto.
- **Rationale**: ogni file riesce o fallisce per conto suo (FR-003); niente file a metà.
- **Limite a monte**: il corpo della richiesta viene ricevuto prima dei controlli
  dell'applicativo, anche quello di chi non ha una sessione. In Apache si aggiunge
  `LimitRequestBody 22020096` (21 MB) su `/api`. `update.sh` non sovrascrive la configurazione di
  Apache: va applicato a mano. Da verificare sul server che il limite agisca sul proxy.

## Tipo di file

- **Decision**: lista di estensioni ammesse (FR-005); il contenuto non si ispeziona. Il download
  è sempre `application/octet-stream`, `Content-Disposition: attachment`, `nosniff`.
- **Rationale**: il file non viene mai interpretato dall'applicazione. Un file rinominato resta
  possibile: è il limite di un controllo senza antivirus, accettato nella spec.

## Eliminazione

- **Decision**: prima la riga (commit), poi il file. Un file che non si riesce a togliere finisce
  nel log senza nomi. Un file usato da un'altra riga non si tocca. Per l'azienda si raccolgono i
  nomi prima di cancellare le righe.
- **Rationale**: meglio un file orfano segnalato che una riga senza file dopo un errore.

## Storico

- **Decision**: "Added attachment" e "Deleted attachment" (messaggi del legacy) con l'id
  dell'**azienda** ed `entityType = CUSTOMER`.
- **Rationale**: il report giornaliero ricava il nome dell'azienda senza modifiche.
