# Data model: Allegati dell'azienda

Nessuna migrazione. Tabella `attachments` (modello `Attachment`).

| Campo | Colonna | Uso |
|---|---|---|
| `Attachment.id` | `id` | chiave |
| `Attachment.user` | `user`, 50 | username di chi ha caricato |
| `Attachment.id_entity` | `idEntity` | id dell'azienda |
| `Attachment.entity_type` | `entityType`, 10 | `CUSTOMER` |
| `Attachment.file_name` | `fileName`, 100 | nome mostrato e proposto al download |
| `Attachment.path` | `path`, 100 | nome del file in `storage_dir/attachments` |
| `Attachment.insert_datetime` | `insertDateTime` | caricamento, ora di Roma |
| `Attachment.last_update_datetime` | `lastUpdateDateTime` | uguale al caricamento |

## Regole

- `file_name`: solo l'ultima parte del nome ricevuto, senza caratteri di controllo né `\ / : * ? "
  < > |`; solo caratteri che la colonna accetta; vuoto → `allegato`; oltre 100 caratteri si
  accorcia il nome conservando l'estensione.
- Estensione (senza distinzione di maiuscole) nella lista di spec FR-005.
- Dimensione tra 1 byte e 20.971.520 byte.
- Ordine in elenco: `insert_datetime` decrescente, poi `id` decrescente.

## Ciclo di vita

Caricato → eliminato (da solo o con l'azienda). Non si modifica.
