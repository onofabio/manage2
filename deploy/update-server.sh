#!/bin/bash
# Parte server dell'aggiornamento di Manage 2.0 (la lancia deploy/update.sh, come root).
#
# Ordine: controlli -> conferma -> fermo dei servizi -> backup di database, backend e frontend
# -> nuovo backend e dipendenze -> migrazioni Alembic -> riavvio e verifica -> nuovo frontend.
# Se qualcosa fallisce rimette il codice precedente e riavvia. Il database NON viene mai
# ripristinato in automatico: il dump fatto prima dell'aggiornamento resta nella cartella di backup.
#
# Le migrazioni richiedono un utente che possa modificare le tabelle. Con MariaDB sullo stesso
# server si usa root tramite socket, senza password. Negli altri casi creare
# /etc/manage2/migrate.env (chmod 600) con:  MIGRATE_DATABASE_URL='mysql+pymysql://...'
set -Eeuo pipefail
umask 022

UPLOAD_DIR="${UPLOAD_DIR:-/root/manage2-upload}"
BACKEND_DIR="${BACKEND_DIR:-/opt/manage2/backend}"
FRONTEND_DIR="${FRONTEND_DIR:-/var/www/manage2/html}"
PYTHON_DIR="${PYTHON_DIR:-/opt/manage2/python}"
BACKUP_ROOT="${BACKUP_ROOT:-/var/backups/manage2}"
SERVICE="${SERVICE:-manage2-backend}"
MIGRATE_ENV="${MIGRATE_ENV:-/etc/manage2/migrate.env}"
BACKUP_CNF="${BACKUP_CNF:-/etc/manage2/backup.cnf}"
VERSION="${VERSION:-sconosciuta}"

CHECK_ONLY=false
ASSUME_YES=false
for arg in "$@"; do
    case "$arg" in
        --check) CHECK_ONLY=true ;;
        --yes) ASSUME_YES=true ;;
        *) echo "Opzione sconosciuta: $arg" >&2; exit 2 ;;
    esac
done

step() { printf '\n== %s\n' "$*"; }
die() { echo "ERRORE: $*" >&2; exit 1; }

# ---------------------------------------------------------------- controlli (non modificano nulla)
step "Controlli"
[ "$(id -u)" -eq 0 ] || die "lo script va eseguito come root"
for cmd in rsync curl gzip systemctl flock; do
    command -v "$cmd" >/dev/null || die "manca il comando $cmd (apt install $cmd)"
done
UV="$(command -v uv || true)"
[ -n "$UV" ] || { [ -x /usr/local/bin/uv ] && UV=/usr/local/bin/uv; } || die "uv non trovato"
DUMP="$(command -v mariadb-dump || command -v mysqldump || true)"
[ -n "$DUMP" ] || die "manca mariadb-dump (apt install mariadb-client)"

exec 9>/run/lock/manage2-update.lock
flock -n 9 || die "c'è già un aggiornamento in corso"

[ -f "$UPLOAD_DIR/backend/alembic.ini" ] || die "file nuovi del backend non trovati in $UPLOAD_DIR"
[ -f "$UPLOAD_DIR/frontend/index.html" ] || die "file nuovi del frontend non trovati in $UPLOAD_DIR"
[ -f "$BACKEND_DIR/.env" ] || die "$BACKEND_DIR/.env non esiste: serve un'installazione già funzionante"
[ -x "$BACKEND_DIR/.venv/bin/alembic" ] || die "ambiente Python non trovato in $BACKEND_DIR/.venv"
# La cartella del frontend viene riallineata (con cancellazioni): deve essere davvero la nostra
[ -f "$FRONTEND_DIR/index.html" ] || die "in $FRONTEND_DIR non c'è index.html: cartella sbagliata?"
systemctl cat "$SERVICE" >/dev/null 2>&1 || die "il servizio $SERVICE non esiste"

SERVICE_GROUP="$(systemctl show -p Group --value "$SERVICE")"
[ -n "$SERVICE_GROUP" ] || SERVICE_GROUP="$(systemctl show -p User --value "$SERVICE")"
[ -n "$SERVICE_GROUP" ] || SERVICE_GROUP=root
PORT="$(systemctl cat "$SERVICE" | sed -n 's/.*--port[ =]\([0-9]\{1,\}\).*/\1/p' | tail -n 1)"
PORT="${PORT:-8000}"

# Nome e server del database dalla configurazione dell'applicativo (la password non viene stampata)
db_info="$(cd "$BACKEND_DIR" && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -c '
from sqlalchemy.engine import make_url
from app.core.config import get_settings
url = make_url(get_settings().database_url)
print(url.database)
print(url.host or "localhost")
')" || die "non riesco a leggere DATABASE_URL da $BACKEND_DIR/.env"
DB_NAME="$(sed -n 1p <<<"$db_info")"
DB_HOST="$(sed -n 2p <<<"$db_info")"

MIGRATE_DATABASE_URL=""
if [ -f "$MIGRATE_ENV" ]; then
    # shellcheck disable=SC1090
    . "$MIGRATE_ENV"
fi

case "$DB_HOST" in
    localhost | 127.0.0.1 | ::1) DB_LOCAL=true ;;
    *) DB_LOCAL=false ;;
esac

DUMP_ARGS=()
SOCKET=""
if $DB_LOCAL; then
    SOCKET="$(mariadb --protocol=socket -N -B -e 'SELECT @@socket' 2>/dev/null || true)"
fi
if [ -z "$SOCKET" ]; then
    [ -f "$BACKUP_CNF" ] || die "database non raggiungibile come root: per il backup serve $BACKUP_CNF"
    [ -n "$MIGRATE_DATABASE_URL" ] || die "database non raggiungibile come root: serve $MIGRATE_ENV"
    DUMP_ARGS=(--defaults-extra-file="$BACKUP_CNF")
elif [ -z "$MIGRATE_DATABASE_URL" ]; then
    MIGRATE_DATABASE_URL="mysql+pymysql://root@localhost/$DB_NAME?unix_socket=$SOCKET&charset=utf8mb4"
fi

alembic_run() { # <cartella del backend> <argomenti di alembic>
    local dir="$1"
    shift
    (cd "$dir" && DATABASE_URL="$MIGRATE_DATABASE_URL" PYTHONDONTWRITEBYTECODE=1 \
        "$BACKEND_DIR/.venv/bin/alembic" "$@")
}

current="$(alembic_run "$BACKEND_DIR" current)" || die "Alembic non riesce a leggere il database"
current="$(awk 'NF {print $1; exit}' <<<"$current")"
# Senza la tabella alembic_version un 'upgrade head' proverebbe a ricreare le tabelle esistenti
[ -n "$current" ] || die "il database non ha la versione dello schema. Una sola volta, dopo un backup:
  cd $BACKEND_DIR && DATABASE_URL='<url con utente amministratore>' .venv/bin/alembic stamp 0001
(vedi docs/INSTALLAZIONE.md, 'Segnare la versione dello schema')"

# Le migrazioni nuove, lette dai file caricati (senza collegarsi al database)
new_revisions="$(sed -n 's/^revision: str = "\([^"]*\)".*/\1/p' "$UPLOAD_DIR"/backend/alembic/versions/*.py)"
grep -qx "$current" <<<"$new_revisions" \
    || die "il database è alla versione $current, sconosciuta al codice da installare (codice vecchio?)"
old_revisions="$(sed -n 's/^revision: str = "\([^"]*\)".*/\1/p' "$BACKEND_DIR"/alembic/versions/*.py)"
added="$(comm -13 <(sort <<<"$old_revisions") <(sort <<<"$new_revisions") | tr '\n' ' ')"

echo "Versione da installare:    $VERSION"
echo "Backend:                   $BACKEND_DIR (servizio $SERVICE, porta $PORT)"
echo "Frontend:                  $FRONTEND_DIR"
echo "Database:                  $DB_NAME su $DB_HOST, schema alla versione $current"
echo "Migrazioni nuove nel pacchetto: ${added:-nessuna}"

if $CHECK_ONLY; then
    echo
    echo "Controlli superati. Non ho modificato nulla."
    exit 0
fi

if ! $ASSUME_YES; then
    echo
    echo "Il CRM resterà fermo per qualche istante. Prima viene fatto il backup."
    read -r -p "Procedo con l'aggiornamento? [s/N] " answer
    [[ "$answer" == [sS] ]] || { echo "Annullato: non ho modificato nulla."; exit 0; }
fi

# ---------------------------------------------------------------- aggiornamento
BACKUP_DIR="$BACKUP_ROOT/update-$(date +%Y%m%d-%H%M%S)"
STOPPED=false
CODE_CHANGED=false
FRONTEND_CHANGED=false
TIMER_WAS_ACTIVE=false
REPORT_TIMER_WAS_ACTIVE=false

sync_backend() { # <origine> <destinazione>: non tocca configurazione, ambiente Python e file caricati
    rsync -rlt --delete --exclude /.env --exclude /.venv --exclude /storage \
        --exclude __pycache__ "$1/" "$2/"
}

fix_permissions() {
    find "$BACKEND_DIR" -path "$BACKEND_DIR/storage" -prune -o ! -type l \
        -exec chown "root:$SERVICE_GROUP" {} + -exec chmod u=rwX,g=rX,o= {} +
    if [ -d "$PYTHON_DIR" ]; then
        chown -R "root:$SERVICE_GROUP" "$PYTHON_DIR"
        chmod -R u=rwX,g=rX,o= "$PYTHON_DIR"
    fi
}

restart_services() {
    systemctl start "$SERVICE"
    if $TIMER_WAS_ACTIVE; then systemctl start manage2-reminders.timer; fi
    if $REPORT_TIMER_WAS_ACTIVE; then systemctl start manage2-daily-report.timer; fi
}

on_exit() {
    local status=$?
    trap - EXIT
    if [ "$status" -ne 0 ] && $STOPPED; then
        set +e
        echo
        echo "ERRORE: aggiornamento non riuscito, rimetto la versione precedente."
        systemctl stop "$SERVICE"
        if $CODE_CHANGED; then
            # /storage non è nel backup: senza l'esclusione --delete lo cancellerebbe
            rsync -a --delete --exclude /storage "$BACKUP_DIR/backend/" "$BACKEND_DIR/"
        fi
        if $FRONTEND_CHANGED; then
            rsync -a --delete "$BACKUP_DIR/frontend/" "$FRONTEND_DIR/"
        fi
        restart_services
        echo "Il database non è stato ripristinato. Dump precedente: $BACKUP_DIR/db.sql.gz"
        echo "Controllare: systemctl status $SERVICE ; journalctl -u $SERVICE -n 50"
    fi
    exit "$status"
}
trap on_exit EXIT
trap 'exit 130' INT TERM HUP

step "Fermo i servizi"
STOPPED=true
if systemctl is-active --quiet manage2-reminders.timer; then
    TIMER_WAS_ACTIVE=true
    systemctl stop manage2-reminders.timer
    # Un invio di email in corso va lasciato finire, altrimenti si rischiano doppioni
    for _ in $(seq 60); do
        state="$(systemctl show -p ActiveState --value manage2-reminders.service)"
        [ "$state" = activating ] || break
        sleep 2
    done
fi
if systemctl is-active --quiet manage2-daily-report.timer; then
    REPORT_TIMER_WAS_ACTIVE=true
    systemctl stop manage2-daily-report.timer
    # Come sopra: un report in corso va lasciato finire
    for _ in $(seq 60); do
        state="$(systemctl show -p ActiveState --value manage2-daily-report.service)"
        [ "$state" = activating ] || break
        sleep 2
    done
fi
systemctl stop "$SERVICE"

step "Backup in $BACKUP_DIR"
(
    umask 077
    mkdir -p "$BACKUP_DIR/backend" "$BACKUP_DIR/frontend"
    "$DUMP" ${DUMP_ARGS[@]+"${DUMP_ARGS[@]}"} --single-transaction --quick --triggers "$DB_NAME" \
        | gzip >"$BACKUP_DIR/db.sql.gz"
)
gzip -t "$BACKUP_DIR/db.sql.gz"
rsync -a --exclude /storage --exclude __pycache__ "$BACKEND_DIR/" "$BACKUP_DIR/backend/"
rsync -a "$FRONTEND_DIR/" "$BACKUP_DIR/frontend/"

step "Installo il nuovo backend"
CODE_CHANGED=true
sync_backend "$UPLOAD_DIR/backend" "$BACKEND_DIR"
echo "$VERSION" >"$BACKEND_DIR/VERSION"
(cd "$BACKEND_DIR" && UV_PYTHON_INSTALL_DIR="$PYTHON_DIR" \
    "$UV" sync --frozen --no-dev --compile-bytecode)
fix_permissions

step "Migrazioni del database"
alembic_run "$BACKEND_DIR" upgrade head
after="$(alembic_run "$BACKEND_DIR" current)"
grep -q '(head)' <<<"$after" || die "dopo la migrazione lo schema non è all'ultima versione"
echo "Schema: $current -> $(awk 'NF {print $1; exit}' <<<"$after")"

step "Riavvio e verifico il backend"
systemctl start "$SERVICE"
healthy=false
for _ in $(seq 30); do
    if curl -fsS --max-time 2 "http://127.0.0.1:$PORT/api/v1/health" >/dev/null 2>&1; then
        healthy=true
        break
    fi
    sleep 1
done
$healthy || die "il backend non risponde sulla porta $PORT"
# health non interroga il database: lo si prova con la configurazione dell'applicativo
(cd "$BACKEND_DIR" && PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -c '
from sqlalchemy import create_engine, text
from app.core.config import get_settings
with create_engine(get_settings().database_url).connect() as connection:
    connection.execute(text("SELECT 1 FROM users LIMIT 1"))
') || die "il backend non riesce a leggere il database"

step "Pubblico il nuovo frontend"
FRONTEND_CHANGED=true
rsync -rlt --delete-after --exclude /.well-known --exclude /.htaccess \
    "$UPLOAD_DIR/frontend/" "$FRONTEND_DIR/"
chmod -R u=rwX,go=rX "$FRONTEND_DIR"

if $TIMER_WAS_ACTIVE; then systemctl start manage2-reminders.timer; fi
if $REPORT_TIMER_WAS_ACTIVE; then systemctl start manage2-daily-report.timer; fi
STOPPED=false

step "Aggiornamento completato: versione $VERSION"
echo "Backup della versione precedente: $BACKUP_DIR"
echo "I backup non vengono cancellati in automatico. Chi ha il CRM aperto deve ricaricare la pagina."

# Servizi e Apache non vengono sovrascritti (sul server possono essere stati adattati)
for unit in "$UPLOAD_DIR"/deploy/manage2-*.{service,timer}; do
    installed="/etc/systemd/system/$(basename "$unit")"
    if [ -f "$installed" ] && ! cmp -s "$unit" "$installed"; then
        echo "NOTA: $installed è diverso da quello in deploy/, controllare se va aggiornato."
    fi
done
