# Verifica a mano

1. In `.env`: `INVITES_ENABLED=true`, `SMTP_*`, `REMINDER_FROM_EMAIL`; riavviare il backend.
2. Creare un promemoria futuro assegnato a sé (meglio se il mittente è un altro indirizzo).
3. Aggiungerlo al calendario dalla mail: 30 minuti, avviso come il preavviso (Google può usare il
   proprio predefinito).
4. Spostarlo: l'evento si aggiorna. Eliminarlo: l'evento sparisce o risulta annullato.
5. Scaricare il `.ics` e importarlo in Apple Calendario, Google Calendar, Outlook.
6. A 320 px le azioni del promemoria restano usabili.
