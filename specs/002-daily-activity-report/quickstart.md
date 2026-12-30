# Quickstart: verificare il report giornaliero

Contratto: [contracts/daily-report-job.md](contracts/daily-report-job.md).

## Test automatici

Da `backend/`: `uv run pytest tests/jobs tests/acceptance -k fr100`, poi i controlli completi
(`uv run pytest`, `ruff check`, `ruff format --check`, `mypy app`).

## Prova sul server, senza inviare

1. Controlla l'ora del database: `SELECT NOW();` deve dare l'ora di Roma.
2. In Impostazioni, verifica i destinatari (compresi quelli oggi scritti nel vecchio CRM).
3. `sudo -u manage2 .venv/bin/python -m app.jobs.daily_report --dry-run`
4. Confronta il testo con le attività della giornata.

## Attivazione

1. `DAILY_REPORT_ENABLED=true` in `.env`, con la posta già funzionante.
2. Spegni nel vecchio CRM il solo `cron/dailyReport.inc.php` (SPEC MIG-04).
3. Attiva `manage2-daily-report.timer`: il primo invio è alle 19:00 successive.

Atteso: una sola email per destinatario entro le 19:05.

**Se un invio fallisce** non ci sono nuovi tentativi. In giornata si può rilanciare a mano, senza
`--dry-run`; chi l'aveva già ricevuto lo riceve di nuovo.

**Ritorno indietro**: disabilita il timer e ripristina il file del vecchio CRM.
