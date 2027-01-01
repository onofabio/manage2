# Quickstart: prova dell'export

## Automatica

```bash
cd backend && uv run pytest tests/acceptance/test_fr21_company_export.py
cd frontend && npm test
```

## A mano

1. Come amministratore, filtra l'elenco con più di una pagina di risultati ed esporta in Excel:
   le righe sono quante il conteggio a video.
2. Aggiungi "email contatto": compare anche la colonna opt-out.
3. Ripeti in CSV e apri con Excel in italiano: colonne separate, accenti corretti.
4. Con un utente senza EXPORT_CSV il pulsante non c'è.
5. A 320 px la finestra non scorre di lato.
6. Controlla nel report (`--dry-run`) la voce "Exported companies".
