# Manage 2.0

Riscrittura del CRM di 313 Group. Specifica in [SPEC.md](SPEC.md), regole di sviluppo in [CLAUDE.md](CLAUDE.md).

## Requisiti
- Un server MySQL/MariaDB raggiungibile (in sviluppo: il container Docker già attivo sulla porta 3308)
- Python 3.12+ e [uv](https://docs.astral.sh/uv/)
- Node.js 22+ e npm

## Avvio in sviluppo
```bash
# 1. Database: sul server della porta 3308 servono i database manage2 (dati) e manage2_test (test).
#    In alternativa si può avviare un MariaDB 10.11 dedicato con: docker compose up -d

# 2. Backend (http://localhost:8000, documentazione API su /api/docs)
cd backend
cp .env.example .env            # poi imposta DATABASE_URL e SECRET_KEY
uv sync
uv run alembic upgrade head     # su un database importato dal legacy: uv run alembic stamp 0001
uv run python -m app.cli create-admin admin admin@313group.it
uv run fastapi dev app/main.py

# 3. Frontend (http://localhost:4200, /api è inoltrato al backend)
cd frontend
npm install
npm start
```

## Installazione in produzione (Linux + Apache)
**Step successivo:** per ora l'installazione è rimandata, guida e file sono pronti.

La guida completa, da seguire per ogni nuova installazione, è in **[docs/INSTALLAZIONE.md](docs/INSTALLAZIONE.md)**; i file di configurazione pronti sono in [`deploy/`](deploy).

In breve:
1. Pacchetti, `uv` e utente di sistema `manage2`.
2. Database: MariaDB 10.11, lo stesso del vecchio CRM, con un utente dedicato.
3. Compilare il frontend sul computer di sviluppo e copiare tutto sul server.
4. `.env` di produzione, `alembic stamp 0001` e poi `alembic upgrade head` (mai `upgrade head` senza lo `stamp` su un database con dati).
5. Servizio systemd `manage2-backend`.
6. Sito Apache e certificato HTTPS con certbot.
7. Verifica finale, protezione del login con fail2ban, timer del backup.

**Operazioni pianificate:** backup ed email dei promemoria sono pronti (i promemoria vanno attivati spegnendo il relativo job del vecchio CRM). Il report giornaliero non è ancora sviluppato: il cron del vecchio CRM deve restare attivo ([dettagli](docs/INSTALLAZIONE.md#operazioni-pianificate)).

## Verifiche
```bash
cd backend  && uv run pytest && uv run ruff check . && uv run mypy app
cd frontend && npm test && npm run lint && npm run build
```
I test del backend usano il database `manage2_test` dello stesso server (vedi `backend/tests/conftest.py`): viene svuotato e ricreato a ogni esecuzione.
