# Data Model: Invio automatico dei promemoria

## Modifica allo schema (migrazione `0002`)

| Tabella | Colonna | Tipo | Significato |
|---|---|---|---|
| `reminders` | `notifiedAt` | `DATETIME NULL` | ultimo invio, ora locale; vuoto = mai inviato |

Modello: `Reminder.notified_at`, tipo `LegacyDateTime`. Nessun indice. Le righe esistenti
restano vuote. Il codice richiede la colonna: la migrazione va eseguita **prima** di
aggiornare il backend.

## Letti

`reminders`, `reminderTypes`, `users` (`username, email`), nome dell'entità collegata da
`customer`, `contacts`, `proposal`. Il testo delle aziende si mostra senza il suffisso di
FR-61; per contatti e preventivi resta com'è salvato.

## Quando un promemoria è dovuto

`momento = dueDateTime - alert minuti`. Devono valere tutte:

1. `state = 0` e `alert >= 0`;
2. `notifiedAt` è vuoto, oppure `notifiedAt < momento`;
3. `REMINDERS_START_AT <= momento <= adesso`;
4. `adesso - max(momento, lastUpdateDateTime) <= 24 ore` (senza `lastUpdateDateTime` vale il
   momento);
5. se `lastUpdateDateTime > momento`, deve essere anche `lastUpdateDateTime < dueDateTime`.

La query filtra stato, preavviso e `dueDateTime >= adesso - 24 ore`; il resto si calcola in
Python, senza funzioni SQL sulle date.

## Passaggi di `notifiedAt`

```text
vuoto o vecchio → adesso (prima dell'invio, se la riga è ancora come letta)
adesso          → valore precedente, se falliscono tutti i destinatari
```

L'aggiornamento non tocca `lastUpdateDateTime`. Se non c'è un destinatario valido o manca
l'entità collegata, il campo non si scrive.
