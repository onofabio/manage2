# Quickstart: prova degli allegati

## Automatica

```bash
cd backend && uv run pytest tests/acceptance/test_fr80_attachments.py
cd frontend && npm test
```

## A mano

1. Avvia backend e frontend, apri un'azienda, scheda *Allegati*.
2. Carica insieme un PDF e un file di oltre 20 MB: il PDF compare, per l'altro si legge il motivo.
3. Scarica il PDF e confronta: `cmp originale.pdf ~/Downloads/originale.pdf` non stampa nulla.
4. Premi il cestino, annulla (resta), poi conferma (sparisce anche da `storage/attachments`).
5. Con un utente senza modifica: si scarica, non si carica.
6. A 320 px di larghezza nessuno scorrimento laterale.

## Sul server, dopo l'aggiornamento

1. Aggiungi `LimitRequestBody` alla configurazione Apache (vedi `docs/INSTALLAZIONE.md`),
   `apachectl configtest`, ricarica.
2. Carica un file di 25 MB: deve essere rifiutato.
3. Dopo il backup notturno controlla che `files-*.tar.gz` contenga `attachments/`.
