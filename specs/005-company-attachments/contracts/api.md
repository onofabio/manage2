# Contratto API: allegati

Base: `/api/v1/companies/{company_id}/attachments`. Tutti richiedono la sessione (401). Azienda
inesistente o non visibile: 404 `company_not_found`. Allegato di un'altra azienda o inesistente:
404 `attachment_not_found`.

| Metodo | Percorso | Permesso | Risposta |
|---|---|---|---|
| GET | `` | vede l'azienda | 200, lista di `AttachmentItem` |
| POST | `` | modifica l'azienda (403) | 201, `AttachmentItem` |
| GET | `/{id}/file` | vede l'azienda | 200, il file; 404 `file_not_available` |
| DELETE | `/{id}` | può eliminare (403) | 204 |

`AttachmentItem`: `id`, `name`, `size` (byte, `null` se il file manca), `available`,
`uploaded_by`, `insert_datetime`.

POST: `multipart/form-data` con un campo `file`. 422 `{"code": ...}`: `empty_file`,
`file_too_big`, `type_not_allowed`. Un 413 del server web vale come `file_too_big`.

Download: `Content-Type: application/octet-stream`, `Content-Disposition: attachment` con
`filename` ASCII e `filename*` UTF-8, `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`.

## Interfaccia

- Pulsante "Carica file" (scelta multipla) solo con `can_edit`.
- Elenco `table-cards`: nome, dimensione, data, autore, azioni (scarica; cestino con
  `can_delete`).
- Riga senza file: badge "File non disponibile" al posto del download.
- Gli errori di caricamento mostrano nome del file e motivo.
- Il contatore della scheda segue caricamenti ed eliminazioni.
