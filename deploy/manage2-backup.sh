#!/bin/bash
# Backup giornaliero di database e file di Manage 2.0 (NFR-15).
# Le credenziali del database sono in /etc/manage2/backup.cnf, leggibile solo da root.
set -euo pipefail
umask 077

DB_NAME="${DB_NAME:-manage2}"
STORAGE_DIR="${STORAGE_DIR:-/var/lib/manage2/storage}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/manage2}"
KEEP_DAYS="${KEEP_DAYS:-30}"
CNF="${CNF:-/etc/manage2/backup.cnf}"

stamp="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"

# Il nome definitivo arriva solo a copia riuscita: un file .part è un backup interrotto
mariadb-dump --defaults-extra-file="$CNF" --single-transaction --quick "$DB_NAME" \
    | gzip > "$BACKUP_DIR/db-$stamp.sql.gz.part"
mv "$BACKUP_DIR/db-$stamp.sql.gz.part" "$BACKUP_DIR/db-$stamp.sql.gz"

tar -C "$STORAGE_DIR" -czf "$BACKUP_DIR/files-$stamp.tar.gz.part" .
mv "$BACKUP_DIR/files-$stamp.tar.gz.part" "$BACKUP_DIR/files-$stamp.tar.gz"

find "$BACKUP_DIR" -maxdepth 1 -type f \
    \( -name 'db-*.sql.gz*' -o -name 'files-*.tar.gz*' \) -mtime +"$KEEP_DAYS" -delete

echo "Backup completato: $BACKUP_DIR/*-$stamp.*"
