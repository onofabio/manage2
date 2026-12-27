# Quickstart: verifica dell'invio dei promemoria

## Test automatici (nessuna email reale)

```bash
cd backend
uv run pytest tests/jobs tests/acceptance/test_fr63_reminder_notifications.py tests/test_legacy_schema.py
```

Devono coprire gli scenari di spec.md, le regole di data-model.md e i codici di uscita.

## Prova in sviluppo (non invia)

1. Database importato dal legacy: `uv run alembic stamp 0001` (solo se non già fatto), poi
   `uv run alembic upgrade head`.
2. Crea un promemoria con scadenza fra 5 minuti e preavviso "alla scadenza".
3. Dopo la scadenza: `uv run python -m app.jobs.reminders --dry-run`.
4. Atteso: compaiono promemoria e destinatari; `notifiedAt` resta vuoto.

Non usare l'invio reale sul database di sviluppo: contiene indirizzi veri.

## Attivazione in produzione

1. Prova su una copia del database: migrazione, poi creazione e modifica di un promemoria dal
   vecchio CRM.
2. Backup.
3. `uv run alembic current` deve dare `0001`; poi `uv run alembic upgrade head`.
4. Aggiorna il backend e le variabili nel `.env`.
5. `--dry-run` e controllo dell'elenco.
6. Spegni il job del legacy (research.md, punto 7).
7. Attiva `manage2-reminders.timer`.
8. Crea un promemoria assegnato solo a te, a pochi minuti: **una** email entro 2 minuti.

Per tornare indietro: disattiva il timer e ripristina il file del legacy. La colonna può
restare, il legacy la ignora.
