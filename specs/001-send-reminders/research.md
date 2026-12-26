# Research: Invio automatico dei promemoria

## 1. Come ricordare l'invio

- **Decision**: colonna `reminders.notifiedAt` (`DATETIME NULL`), migrazione `0002`.
- **Rationale**: richiesta del product owner. Confrontata con il momento di notifica, gestisce
  anche le scadenze spostate dal legacy, che non conosce il campo.
- **Alternatives**: righe in `settings` (escluse); un secondo campo con i destinatari già
  raggiunti (permetterebbe di ritentare i singoli, non richiesto).
- **Limiti accettati**: invio riuscito solo in parte, o processo interrotto durante l'invio:
  non si ritenta.

## 2. Niente doppioni

- **Decision**: prima di inviare, un `UPDATE` condizionato scrive `notifiedAt` e viene
  confermato; invia solo chi ha modificato la riga. Se falliscono tutti i destinatari, torna il
  valore precedente.
- **Rationale**: regge anche due esecuzioni sovrapposte.
- **Alternatives**: scrivere dopo l'invio (doppioni in caso di interruzione).

## 3. Ritentativi

- **Decision**: a ogni esecuzione, finché il promemoria è dovuto. La connessione alla posta si
  apre prima di segnare: se il server non risponde, non si scrive nulla. L'ultimo tentativo
  utile registra `abandoned`.
- **Limite**: senza altro stato non c'è attesa crescente, e se il job è fermo allo scadere delle
  24 ore l'abbandono non compare nel log.

## 4. Posta

- **Decision**: tutto da variabili d'ambiente. Con `SMTP_SSL` connessione cifrata diretta,
  altrimenti STARTTLS se il server lo offre. Timeout 30 s.
- **Alternatives**: impostazioni FR-90 (stanno in `settings`, esclusa).

## 5. Attivazione

- **Decision**: variabile `REMINDERS_START_AT`; l'invio reale richiede anche
  `REMINDERS_ENABLED=true`.
- **Rationale**: nessun arretrato e nessuna riscrittura dei 42.000 promemoria; il database di
  sviluppo contiene indirizzi veri.
- **Alternatives**: valorizzare `notifiedAt` nella migrazione (modifica dati esistenti).

## 6. Pianificazione

- **Decision**: timer systemd ogni minuto, servizio `oneshot`.
- **Rationale**: come il backup in `deploy/`; uno scheduler dentro il backend, che ha 2 worker,
  raddoppierebbe il job.

## 7. Legacy

- **Compatibilità**: il codice dei promemoria letto in `classes/Reminder.php` scrive indicando i
  nomi delle colonne, quindi una colonna facoltativa non dovrebbe disturbare. Da provare su una
  copia.
- **Spegnimento del suo job**: in produzione rinominare `cron/reminder.inc.php` in
  `reminder.inc.php.off`; il report giornaliero resta attivo. La copia locale non si tocca.
