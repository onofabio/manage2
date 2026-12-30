# Installazione su server Linux con Apache

> **Stato (21/12/2026):** installazione rimandata a uno step successivo. La guida e i file in `deploy/` sono pronti: si riparte da qui.

Guida per mettere online Manage 2.0. Il server di 313 Group usa **Debian**: i comandi sono per Debian 12 e 13 e valgono anche per Ubuntu 22.04+. Per Rocky, Alma e RHEL vedi le [differenze](#differenze-su-rocky-alma-e-rhel).

```
browser ──HTTPS──> Apache ──┬── /        file statici di Angular   /var/www/manage2
                            └── /api ──> backend (uvicorn)         127.0.0.1:8000 ──> MariaDB
```

I file di configurazione pronti sono in [`deploy/`](../deploy). L'indirizzo usato qui è quello scelto per ora, `manage2.313group.it`: in un'altra installazione, o se cambia, va sostituito ovunque. Sostituisci sempre anche:

| Segnaposto | Significato |
|---|---|
| `utente@server` | il tuo accesso SSH (va bene anche `root`) |
| `<...>` | password e valori da scegliere |

## Prima di iniziare: convivenza con il vecchio CRM

Il nuovo applicativo usa le stesse tabelle del vecchio, quindi i due possono lavorare insieme sullo stesso database. **Per ora è la configurazione consigliata**: alcune funzioni esistono solo nel vecchio (allegati, invio di preventivi e fatture, report giornaliero). Le email dei promemoria le può spedire uno solo dei due (vedi [Operazioni pianificate](#operazioni-pianificate)).

| Situazione | Cosa fare con il database |
|---|---|
| Stesso server del vecchio CRM | usare il database esistente: [passo 2](#2-database), caso A |
| Server nuovo, vecchio CRM ancora in uso | collegarsi al database esistente via rete privata o VPN: caso B. Non lavorare su una copia, perché i dati dei due CRM si separerebbero |
| Server nuovo, vecchio CRM spento | importare una copia aggiornata: caso C. In questo caso **nessuno spedisce il report** finché non è sviluppato; per i promemoria va attivato il job di Manage 2.0 |

Prima di toccare il server di produzione fai un backup del database.

### Il caso di 313 Group: Debian 12.4, stesso server del vecchio CRM

È il caso A. Il vecchio CRM resta online com'è: il nuovo ha un indirizzo, cartelle e un servizio suoi.

- **Indirizzo:** `manage2.313group.it`, separato da quello del vecchio CRM. Nel DNS di `313group.it` va creato un record `A` verso l'IP di questo server (e `AAAA` solo se il server usa IPv6). Il file del sito attuale non si modifica.
- **Database:** si usa quello esistente, senza copie. Il nome è nella configurazione del vecchio CRM, oppure si vede con `sudo mariadb -e "SHOW DATABASES"`. Va scritto al posto di `manage2` in tre punti: `GRANT` (passo 2), `DATABASE_URL` (passo 4) e `DB_NAME` del backup. L'utente del database si chiama comunque `manage2`.
- **Cron del vecchio CRM:** resta attivo per il report. L'invio dei promemoria passa a Manage 2.0 solo quando lo attivi (vedi [Promemoria](#promemoria-con-manage-20)).
- **Per tornare indietro:** `sudo a2dissite manage2 && sudo systemctl reload apache2` e `sudo systemctl disable --now manage2-backend`. Il vecchio CRM non se ne accorge; i dati inseriti dal nuovo restano nel database.

Controlli prima di iniziare, che non modificano nulla:

```bash
cat /etc/debian_version ; mariadb --version
getent ahosts manage2.313group.it       # deve mostrare l'IP di questo server; se è vuoto, manca il DNS
sudo apache2ctl -S                      # siti già attivi su Apache
sudo ss -ltnp | grep ':8000'            # non deve uscire niente: la porta deve essere libera
timedatectl | grep 'Time zone'          # deve essere Europe/Rome
sudo certbot certificates               # se certbot è già in uso
```

Se la 8000 è occupata, scegli un'altra porta e cambiala in `manage2-backend.service` e `apache-manage2.conf`.

Backup del database prima di partire:

```bash
sudo sh -c 'umask 077; mariadb-dump --single-transaction <database_vecchio> | gzip > /root/crm-prima-di-manage2.sql.gz'
```

## 1. Pacchetti e utente di sistema

Controlla la versione con `cat /etc/debian_version`:

| | Debian 12 (bookworm) | Debian 13 (trixie) |
|---|---|---|
| Python | 3.11, troppo vecchio: `uv` scarica da solo una versione adatta | 3.13, va bene |
| MariaDB | 10.11, la stessa di oggi | 11.8: Manage 2.0 non è ancora stato provato su questa versione. Se il database va spostato qui, prova prima su una copia |
| fail2ban | serve una configurazione in più ([passo 8](#8-protezione-del-login)) | nessuna modifica prevista |

Se lavori come `root`, i comandi con `sudo` funzionano lo stesso, purché il pacchetto ci sia: `apt install sudo`.

La 12.4 è una versione di dicembre 2023: conviene installare gli aggiornamenti di Debian 12 (`apt update && apt upgrade`), ma in un momento a parte, con un backup fatto e controllando poi il vecchio CRM, perché possono riavviare Apache e MariaDB.

```bash
sudo apt update
sudo apt install apache2 certbot python3-certbot-apache rsync curl mariadb-client
# solo su un server nuovo (non su quello del vecchio CRM, dove ci sono già):
#   sudo apt install mariadb-server
#   sudo timedatectl set-timezone Europe/Rome

# uv: installa le dipendenze Python e, se manca, anche Python 3.12+
curl -LsSf https://astral.sh/uv/install.sh | sudo env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh

sudo useradd --system --home-dir /opt/manage2 --shell /usr/sbin/nologin manage2
sudo mkdir -p /opt/manage2/backend /opt/manage2/python /var/www/manage2 /var/lib/manage2/storage /etc/manage2
```

Sul server non serve Node.js: il frontend si compila sul computer di sviluppo.

## 2. Database

Il database di produzione è MariaDB 10.11. Nel nome del database qui si usa `manage2`: nei casi A e B usa quello del vecchio CRM.

**Caso C, copia su un server nuovo.** Esporta dal server di produzione, non dal database di sviluppo:

```bash
# sul vecchio server
mysqldump --single-transaction <database_vecchio> | gzip > manage.sql.gz
# sul nuovo server
sudo mariadb -e "CREATE DATABASE manage2 CHARACTER SET utf8mb4"
zcat manage.sql.gz | sudo mariadb manage2
```

**In tutti i casi**, crea un utente dedicato con i soli permessi necessari:

```sql
-- sudo mariadb
CREATE USER 'manage2'@'localhost' IDENTIFIED BY '<password>';
-- caso A: al posto di manage2.* il database del vecchio CRM, es. `nome_database`.*
GRANT SELECT, INSERT, UPDATE, DELETE ON manage2.* TO 'manage2'@'localhost';
```

Nel caso B al posto di `localhost` metti l'indirizzo del nuovo server, e apri la porta 3306 solo a quell'indirizzo.

## 3. Compilare e copiare i file

Dal computer di sviluppo, nella cartella `manage-2.0` (serve Node.js 22.22.3+, 24.15+ o 26):

```bash
(cd frontend && npm ci && npm run build)

rsync -rtz --delete --exclude .env --exclude .venv --exclude storage --exclude tests \
      --exclude __pycache__ --exclude '.*_cache' --exclude .DS_Store \
      backend/ utente@server:manage2-upload/backend/
rsync -rtz --delete frontend/dist/frontend/browser/ utente@server:manage2-upload/frontend/
rsync -rtz --delete deploy/ utente@server:manage2-upload/deploy/
rsync -rtz backend/storage/ utente@server:manage2-upload/storage/   # logo dei PDF, solo la prima volta
```

Sul server, dalla propria home:

```bash
sudo rsync -rt --delete --exclude .env --exclude .venv manage2-upload/backend/ /opt/manage2/backend/
sudo rsync -rt --delete manage2-upload/frontend/ /var/www/manage2/
sudo rsync -rt manage2-upload/storage/ /var/lib/manage2/storage/

cd /opt/manage2/backend
sudo env UV_PYTHON_INSTALL_DIR=/opt/manage2/python uv sync --frozen --no-dev --compile-bytecode

sudo chown -R root:manage2 /opt/manage2
sudo chmod -R u=rwX,g=rX,o= /opt/manage2
sudo chown -R manage2:manage2 /var/lib/manage2
sudo chmod -R u=rwX,g=rX,o= /var/lib/manage2
sudo chmod -R u=rwX,go=rX /var/www/manage2
```

I `chmod` servono: i file che arrivano dal Mac possono essere leggibili solo dal proprietario.

## 4. Configurazione

Crea `/opt/manage2/backend/.env` con `sudo nano /opt/manage2/backend/.env`:

```ini
APP_ENV=production
DATABASE_URL=mysql+pymysql://manage2:<password>@localhost:3306/manage2?charset=utf8mb4
# generare con: openssl rand -hex 32
SECRET_KEY=<stringa casuale>
ACCESS_TOKEN_EXPIRE_MINUTES=480
# true richiede HTTPS: senza, il login non resta attivo
COOKIE_SECURE=true
CORS_ORIGINS=[]
ONLY_ADMIN_CAN_DELETE=true
STORAGE_DIR=/var/lib/manage2/storage
```

Se la password del database contiene caratteri come `@ : / % #`, vanno codificati (`@` diventa `%40`, `%` diventa `%25`).

```bash
sudo chown root:manage2 /opt/manage2/backend/.env
sudo chmod 640 /opt/manage2/backend/.env
```

### Segnare la versione dello schema

Le tabelle esistono già, quindi la migrazione iniziale **non va eseguita**: si segna soltanto come applicata. Il comando aggiunge la tabella `alembic_version` e non tocca il resto. Serve un utente del database che possa creare tabelle, solo per questo comando:

```bash
cd /opt/manage2/backend
sudo env DATABASE_URL='mysql+pymysql://<utente_admin>:<password>@localhost:3306/manage2?charset=utf8mb4' \
     .venv/bin/alembic stamp 0001
```

Poi applica la sola modifica allo schema, che aggiunge la colonna facoltativa `reminders.notifiedAt` (il vecchio CRM la ignora). Va fatto **prima** di avviare il backend, dopo un backup:

```bash
sudo env DATABASE_URL='mysql+pymysql://<utente_admin>:<password>@localhost:3306/manage2?charset=utf8mb4' \
     .venv/bin/alembic upgrade head
```

> Non lanciare `alembic upgrade head` **senza** aver prima eseguito `stamp 0001` su un database che contiene già dati.
> Solo per un'installazione da zero, su un database **vuoto**, si usa `alembic upgrade head`; poi si crea il primo amministratore con
> `sudo -u manage2 .venv/bin/python -m app.cli create-admin <username> <email>`.
> Con il database esistente si entra con gli utenti e le password del vecchio CRM.

## 5. Avviare il backend

```bash
sudo cp ~/manage2-upload/deploy/manage2-backend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now manage2-backend
curl http://127.0.0.1:8000/api/v1/health        # risponde {"status":"ok"}
```

Se non parte: `sudo journalctl -u manage2-backend -n 50`.

Nota: `health` conferma che il servizio è attivo, non che il database risponde. Quello si verifica con il login.

## 6. Apache e HTTPS

```bash
sudo cp ~/manage2-upload/deploy/apache-manage2.conf /etc/apache2/sites-available/manage2.conf
sudo a2enmod proxy proxy_http headers rewrite ssl
sudo a2ensite manage2
sudo apache2ctl configtest && sudo systemctl reload apache2

sudo certbot --apache -d manage2.313group.it --redirect
```

certbot crea la versione HTTPS del sito, aggiunge il reindirizzamento da HTTP e rinnova il certificato da solo (`sudo certbot renew --dry-run` per provarlo). Se hai già un certificato, duplica invece il blocco come `<VirtualHost *:443>` e aggiungi `SSLEngine on`, `SSLCertificateFile` e `SSLCertificateKeyFile`.

Nel firewall devono essere aperte solo le porte 80 e 443 (e SSH). La 8000 e la 3306 non vanno esposte.

## 7. Verifica

1. Apri `https://manage2.313group.it` ed entra con un utente esistente.
2. Apri un'azienda e ricarica la pagina: deve riaprirsi la stessa azienda, non un errore 404.
3. Genera il PDF di un preventivo e controlla che ci sia il logo.
4. `https://manage2.313group.it/api/docs` deve rispondere "Forbidden".
5. `systemctl is-enabled manage2-backend` deve rispondere `enabled`: così il CRM riparte da solo dopo un riavvio del server.
6. Controlla che il vecchio CRM funzioni ancora al suo indirizzo.

## 8. Protezione del login

Il nuovo applicativo **non blocca ancora i tentativi di accesso ripetuti** (NFR-04) e le password sono salvate nel vecchio formato, debole. Se il CRM è raggiungibile da Internet attiva almeno fail2ban; se lo usate solo dall'ufficio o in VPN, è meglio limitare l'accesso a quegli indirizzi (`Require ip ...` al posto di `Require all granted`, e lo stesso in un blocco `<Location /api>`).

```bash
sudo apt install fail2ban
sudo cp ~/manage2-upload/deploy/fail2ban-manage2.conf /etc/fail2ban/filter.d/manage2-login.conf
sudo cp ~/manage2-upload/deploy/fail2ban-manage2.jail /etc/fail2ban/jail.d/manage2-login.conf

# solo Debian 12: senza queste righe fail2ban può non avviarsi, perché cerca /var/log/auth.log che non esiste
sudo apt install python3-systemd
printf '[sshd]\nbackend = systemd\n' | sudo tee /etc/fail2ban/jail.d/sshd-debian12.conf

sudo systemctl restart fail2ban
sudo fail2ban-client status manage2-login
```

## Operazioni pianificate

| Operazione | Quando | Stato in Manage 2.0 | Cosa usare oggi |
|---|---|---|---|
| Backup di database e file | ogni notte, 02:30 | pronto | timer qui sotto |
| Email di avviso dei promemoria (FR-63) | ogni minuto | pronto | cron del vecchio CRM, finché non attivi il timer qui sotto |
| Report giornaliero delle attività (FR-100) | ogni giorno, 19:00 | pronto | cron del vecchio CRM, finché non attivi il timer qui sotto |
| Rinnovo del certificato HTTPS | automatico | gestito da certbot | niente da fare |

L'invito di calendario (FR-62) non è un'operazione pianificata: parte quando si salva il promemoria. Nel nuovo CRM non è ancora sviluppato.

### Backup (da attivare subito)

```bash
sudo cp ~/manage2-upload/deploy/manage2-backup.sh /usr/local/sbin/manage2-backup
sudo chmod 755 /usr/local/sbin/manage2-backup
sudo cp ~/manage2-upload/deploy/manage2-backup.{service,timer} /etc/systemd/system/

# credenziali del backup, leggibili solo da root
sudo touch /etc/manage2/backup.cnf && sudo chmod 600 /etc/manage2/backup.cnf
sudo nano /etc/manage2/backup.cnf
```

```ini
[client]
host=localhost
user=<utente con permessi di lettura sul database>
password="<password>"
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now manage2-backup.timer
sudo systemctl start manage2-backup            # prova immediata
sudo ls -l /var/backups/manage2
systemctl list-timers manage2-backup.timer     # prossima esecuzione
```

Se il database non si chiama `manage2`, cambia `DB_NAME` in `manage2-backup.service`. Le copie più vecchie di 30 giorni vengono cancellate. Restano sullo stesso server: copiale anche altrove, e ogni tanto prova un ripristino su un database di prova:

```bash
sudo mariadb -e "CREATE DATABASE prova_ripristino"
sudo sh -c 'zcat /var/backups/manage2/db-<data>.sql.gz | mariadb prova_ripristino'
```

### Con il cron del vecchio CRM

Il vecchio CRM legge le stesse tabelle, quindi il suo cron avvisa anche per i promemoria creati nel nuovo. Lascialo attivo e controlla che ci sia:

```bash
sudo crontab -l | grep cron.php ; sudo grep -r cron.php /etc/cron* /var/spool/cron 2>/dev/null
```

La riga deve girare **ogni minuto**; è lo script a decidere cosa lanciare (promemoria ogni 5 minuti, report alle 19:00):

```cron
* * * * * php /percorso/crm-php/cron/cron.php > /dev/null 2>&1
```

Usa l'utente con cui gira già oggi. Condizioni e limiti, ricavati dal codice del vecchio CRM:

- spedisce tramite un server di posta locale sulla porta 25 (es. Postfix): se sposti il cron su un altro server, lì deve esserci (`ss -ltn | grep ':25'`) e il dominio mittente deve autorizzarlo (SPF/DKIM), altrimenti le email finiscono nello spam;
- lo stesso avviso può arrivare **due o tre volte**, perché ogni 5 minuti cerca in una finestra di 10;
- avvisa anche per i promemoria già chiusi e per quelli impostati su "nessun avviso";
- nel report le righe sui promemoria possono indicare l'azienda sbagliata.

### Promemoria con Manage 2.0

Ogni minuto un timer systemd lancia `python -m app.jobs.reminders`. Non va messo dentro il servizio web. Invia un'email a ogni assegnato e segna `reminders.notifiedAt`, così non ci sono doppioni; non avvisa per i promemoria chiusi o con "nessun avviso".

1. Verifica di aver eseguito la migrazione ([passo 4](#segnare-la-versione-dello-schema)).
2. Aggiungi a `/opt/manage2/backend/.env` (la pagina Impostazioni **non** vale per questo invio):

```ini
REMINDERS_ENABLED=true
# Data e ora di attivazione: ciò che era dovuto prima non viene spedito
REMINDERS_START_AT=2027-01-15T09:00:00
SMTP_HOST=<server di posta>
SMTP_PORT=587
SMTP_USERNAME=<utente, se richiesto>
SMTP_PASSWORD=<password, se richiesta>
# true per la connessione cifrata diretta (porta 465)
SMTP_SSL=false
REMINDER_FROM_EMAIL=<mittente>
REMINDER_FROM_NAME=Manage 2.0
```

**Con un account Gmail o Google Workspace** i valori di posta sono:

```ini
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_SSL=false
SMTP_USERNAME=nome@example.com
SMTP_PASSWORD=<password per le app, 16 caratteri senza spazi>
REMINDER_FROM_EMAIL=nome@example.com
```

- Attiva la [verifica in due passaggi](https://myaccount.google.com/security) sull'account, poi crea una [password per le app](https://myaccount.google.com/apppasswords). La password normale dell'account viene rifiutata.
- Con `SMTP_SSL=false` la connessione viene comunque cifrata (STARTTLS). In alternativa: porta `465` e `SMTP_SSL=true`.
- `REMINDER_FROM_EMAIL` deve essere l'account stesso o un suo alias verificato, altrimenti Gmail sostituisce il mittente.
- Se la pagina delle password per le app non è disponibile su un account Workspace, può dipendere dalle regole dell'amministratore del dominio.
- Gmail limita il numero di invii giornalieri.

3. Prova senza inviare e controlla l'elenco:

```bash
cd /opt/manage2/backend
sudo -u manage2 .venv/bin/python -m app.jobs.reminders --dry-run
```

4. Spegni il solo job dei promemoria del vecchio CRM (il report resta attivo):

```bash
sudo mv /percorso/crm-php/cron/reminder.inc.php /percorso/crm-php/cron/reminder.inc.php.off
```

5. Attiva il timer:

```bash
sudo cp ~/manage2-upload/deploy/manage2-reminders.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now manage2-reminders.timer
```

6. Crea un promemoria assegnato solo a te, a pochi minuti: deve arrivare **una** email entro 2 minuti. Il log è in `journalctl -u manage2-reminders`.

**Per tornare indietro:** `sudo systemctl disable --now manage2-reminders.timer` e rinomina di nuovo il file del vecchio CRM in `reminder.inc.php`.

**Limiti:** se l'email riesce solo ad alcuni assegnati, gli altri non la ricevono; nessuno viene avvisato se il job fallisce, quindi controlla il log o `systemctl --failed`.

### Report giornaliero

Alle 19:00 un timer systemd lancia **una volta** `python -m app.jobs.daily_report`, che invia le attività di oggi agli indirizzi salvati in Impostazioni. Non scrive nel database. Finché non lo attivi, il report lo spedisce il cron del vecchio CRM.

1. Controlla l'ora del database: `SELECT NOW();` deve dare l'ora di Roma, altrimenti le attività vicine a mezzanotte finiscono nel giorno sbagliato.
2. In Impostazioni inserisci tutti i destinatari, compresi quelli oggi scritti nel vecchio CRM.
3. La posta è quella dei promemoria (`SMTP_*` e `REMINDER_FROM_*` nel file `.env`). Aggiungi `DAILY_REPORT_ENABLED=true`.
4. Prova senza inviare e confronta il testo con le attività della giornata:

```bash
cd /opt/manage2/backend
sudo -u manage2 .venv/bin/python -m app.jobs.daily_report --dry-run
```

5. Spegni il solo report del vecchio CRM:

```bash
sudo mv /percorso/crm-php/cron/dailyReport.inc.php /percorso/crm-php/cron/dailyReport.inc.php.off
```

6. Attiva il timer: il primo invio è alle 19:00 successive.

```bash
sudo cp ~/manage2-upload/deploy/manage2-daily-report.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now manage2-daily-report.timer
```

**Se un invio fallisce** non ci sono nuovi tentativi: il motivo è in `journalctl -u manage2-daily-report`. In giornata puoi rilanciarlo con `sudo systemctl start manage2-daily-report`; chi l'aveva già ricevuto lo riceve di nuovo. Se il server è spento alle 19:00, il report di quel giorno non parte.

**Per tornare indietro:** `sudo systemctl disable --now manage2-daily-report.timer` e rinomina di nuovo il file del vecchio CRM in `dailyReport.inc.php`.

## Aggiornare a una nuova versione

Dal computer di sviluppo, nella cartella `manage-2.0`:

```bash
deploy/update.sh --check    # solo controlli: non ferma e non modifica l'installazione
deploy/update.sh            # aggiorna, chiedendo conferma
```

Lo script è fatto per il server `root@www.officeontop.it`, con backend in `/opt/manage2/backend` e frontend in `/var/www/manage2/html` (cartella diversa da quella usata nei passi di installazione qui sopra). Per un altro server: `SERVER=root@altro deploy/update.sh`; le altre cartelle si cambiano nelle variabili in testa a `deploy/update-server.sh`.

Cosa fa, nell'ordine: compila il frontend, carica i file in `/root/manage2-upload`, controlla il server, chiede conferma, ferma backend e promemoria, salva database, backend e frontend in `/var/backups/manage2/update-<data>`, installa il backend e le dipendenze, esegue `alembic upgrade head`, riavvia, verifica e pubblica il frontend. `.env` e `storage` non vengono toccati. Servizi systemd e sito Apache non vengono sovrascritti: se differiscono da quelli in `deploy/` lo segnala.

**Migrazioni.** Con MariaDB sullo stesso server usano `root` tramite socket, senza password. Altrimenti servono `/etc/manage2/migrate.env` (`chmod 600`, con `MIGRATE_DATABASE_URL='mysql+pymysql://...'` di un utente che possa modificare le tabelle) e `/etc/manage2/backup.cnf`. Se il database non ha ancora la tabella `alembic_version`, lo script si ferma: va prima [segnata la versione dello schema](#segnare-la-versione-dello-schema).

**Se qualcosa fallisce** lo script rimette il codice precedente e riavvia. Il database non viene ripristinato in automatico: MariaDB non annulla le modifiche alle tabelle, e il dump è in `db.sql.gz` nella cartella del backup. Ripristinarlo sovrascrive i dati inseriti dopo il dump, anche dal vecchio CRM, che continua a lavorare durante l'aggiornamento.

I backup degli aggiornamenti contengono `.env` e i dati: sono leggibili solo da `root` e non vengono cancellati in automatico.

## Problemi comuni

| Sintomo | Causa probabile |
|---|---|
| 503 su `/api/...` | backend fermo: `systemctl status manage2-backend` |
| Login accettato ma si torna subito alla pagina di accesso | sito aperto in HTTP con `COOKIE_SECURE=true` |
| 500 al login | database: password, permessi o nome errati in `.env`. Dettagli in `journalctl -u manage2-backend` |
| `Access denied for user 'manage2'@'127.0.0.1'` | MariaDB con `skip-name-resolve`: crea l'utente anche per `127.0.0.1` |
| Servizio in errore con `Permission denied` | rifare `chown` e `chmod` del passo 3 |
| 404 ricaricando una pagina interna | manca `FallbackResource` nel sito attivo |
| PDF senza logo | manca il file in `/var/lib/manage2/storage/layout/logo/`, con il nome scritto nell'impostazione `LOGO`: copialo, oppure carica un logo da Impostazioni → Aspetto PDF |

## Differenze su Rocky, Alma e RHEL

| Debian/Ubuntu | Rocky/Alma/RHEL |
|---|---|
| `apt install apache2` | `dnf install httpd mod_ssl` |
| `certbot`, `fail2ban` | servono i pacchetti EPEL: `dnf install epel-release` |
| `/etc/apache2/sites-available/` + `a2ensite` | `/etc/httpd/conf.d/manage2.conf`, attivo da solo |
| `a2enmod ...` | moduli già attivi |
| `${APACHE_LOG_DIR}` | sostituire con `/var/log/httpd`, anche in fail2ban |
| `systemctl reload apache2` | `systemctl reload httpd` |
| `sudo uv ...` | `sudo /usr/local/bin/uv ...` |
| niente | SELinux: `sudo setsebool -P httpd_can_network_connect 1`, poi `sudo restorecon -R /var/www/manage2 /opt/manage2` |

## Cosa è stato provato

Il 21/12/2026, su Ubuntu 24.04 con Apache 2.4.58, MariaDB 10.11.14 e Python 3.13, con un database di prova: compilazione del frontend, permessi del database, `alembic stamp`, sito Apache in HTTPS, login, creazione di un'azienda, PDF, backup e ripristino, riconoscimento dei login falliti da parte di fail2ban. Dei servizi systemd è stata controllata solo la sintassi. Non sono stati provati Debian, certbot, il blocco effettivo di fail2ban, le istruzioni per Rocky/Alma/RHEL e il server reale.
