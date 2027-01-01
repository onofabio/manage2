# Contratto API: export aziende

`POST /api/v1/companies/export`

Richiede sessione (401) e permesso EXPORT_CSV (403).

```json
{
  "format": "csv",
  "fields": ["company", "city"],
  "sort": "company",
  "direction": "asc",
  "search": "rossi",
  "active": true
}
```

Oltre a `format` (`csv` | `xlsx`) e `fields`, accetta gli stessi parametri di
`GET /api/v1/companies`; i filtri non usati si omettono; `page` e `page_size` sono ignorati.
422 per formato, campi o filtri non validi.

200: il file, con `Content-Disposition: attachment; filename="aziende-AAAA-MM-GG.csv"` (o `.xlsx`;
`companies-…` in inglese), `Cache-Control: no-store`, `X-Content-Type-Options: nosniff`.
`Content-Type`: `text/csv; charset=utf-8` o
`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.

## Interfaccia

- Pulsante "Esporta" nell'intestazione dell'elenco, solo con EXPORT_CSV.
- Finestra: quante aziende, formato (Excel predefinito), campi a gruppi con caselle, "Seleziona
  tutti", "Predefiniti", "Annulla", "Scarica". "Scarica" è disabilitato senza campi e durante
  l'attesa; l'errore resta nella finestra.
