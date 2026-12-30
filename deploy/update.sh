#!/bin/bash
# Aggiornamento di Manage 2.0, da lanciare sul computer di sviluppo.
# Compila il frontend, carica i file sul server e lì esegue update-server.sh.
#
#   deploy/update.sh            aggiorna (chiede conferma prima di toccare il server)
#   deploy/update.sh --check    solo controlli: non ferma e non modifica l'installazione
#   deploy/update.sh --yes      aggiorna senza chiedere conferma
#
# Server diverso: SERVER=root@altro.server deploy/update.sh
set -euo pipefail

SERVER="${SERVER:-root@www.officeontop.it}"
UPLOAD_DIR="${UPLOAD_DIR:-/root/manage2-upload}"

args=""
for arg in "$@"; do
    case "$arg" in
        --check | --yes) args="$args $arg" ;;
        *) echo "Opzione sconosciuta: $arg (ammesse: --check, --yes)" >&2; exit 2 ;;
    esac
done

cd "$(dirname "$0")/.."

version="$(git rev-parse --short HEAD)"
if [ -n "$(git status --porcelain -- backend frontend deploy)" ]; then
    version="$version+modifiche"
    echo "ATTENZIONE: ci sono modifiche non salvate in git, verranno caricate anche quelle."
fi

echo "== Compilo il frontend ($version)"
(cd frontend && npm ci && npm run build)
[ -f frontend/dist/frontend/browser/index.html ] || { echo "Build del frontend non trovata" >&2; exit 1; }

# Una sola connessione SSH: la password viene chiesta una volta sola
ssh_dir="$(mktemp -d /tmp/m2ssh.XXXXXX)"
ssh_opts=(-o ControlMaster=auto -o "ControlPath=$ssh_dir/s" -o ControlPersist=300)
trap 'ssh "${ssh_opts[@]}" -O exit "$SERVER" >/dev/null 2>&1 || true; rm -rf "$ssh_dir"' EXIT
rsync_ssh="ssh -o ControlMaster=auto -o ControlPath=$ssh_dir/s -o ControlPersist=300"

echo "== Carico i file su $SERVER:$UPLOAD_DIR"
ssh "${ssh_opts[@]}" "$SERVER" "umask 077; mkdir -p '$UPLOAD_DIR/backend' '$UPLOAD_DIR/frontend' '$UPLOAD_DIR/deploy'"
rsync -rtz --delete -e "$rsync_ssh" \
    --exclude .env --exclude .venv --exclude storage --exclude tests \
    --exclude __pycache__ --exclude '.*_cache' --exclude .DS_Store \
    backend/ "$SERVER:$UPLOAD_DIR/backend/"
rsync -rtz --delete -e "$rsync_ssh" --exclude .DS_Store \
    frontend/dist/frontend/browser/ "$SERVER:$UPLOAD_DIR/frontend/"
rsync -rtz --delete -e "$rsync_ssh" --exclude .DS_Store deploy/ "$SERVER:$UPLOAD_DIR/deploy/"

echo "== Eseguo l'aggiornamento sul server"
# -t serve per poter rispondere alla richiesta di conferma
ssh -t "${ssh_opts[@]}" "$SERVER" \
    "VERSION='$version' UPLOAD_DIR='$UPLOAD_DIR' bash '$UPLOAD_DIR/deploy/update-server.sh'$args"
