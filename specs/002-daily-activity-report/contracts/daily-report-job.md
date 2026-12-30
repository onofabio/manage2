# Contratto: job del report giornaliero

```
python -m app.jobs.daily_report [--dry-run]
```

| Situazione | Effetto | Uscita |
|---|---|---|
| tutti i destinatari riusciti | invia | 0 |
| qualche o tutti i destinatari falliti, o server irraggiungibile | errore nel log | 1 |
| disabilitato, configurazione mancante o nessun destinatario | nulla, log con il motivo | 2 |
| `--dry-run` | stampa destinatari, oggetto e testo; non invia | 0 |

Il job non controlla l'ora e non scrive nel database: ogni avvio invia le attività di oggi fino a
quel momento. La cadenza è data solo dal timer.

`--dry-run` funziona anche da disabilitato. È l'unico caso in cui indirizzi e
testo compaiono in uscita.

| Variabile | Default | Uso |
|---|---|---|
| `DAILY_REPORT_ENABLED` | `false` | abilita l'invio |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_SSL` | come oggi | server |
| `REMINDER_FROM_EMAIL`, `REMINDER_FROM_NAME` | come oggi | mittente |

## Email

Oggetto `Activities daily report`, testo semplice:

```
User: anna
Added proposal on PROPOSAL 812 (Acme)

User: mario
Updated customer on CUSTOMER Acme
Added note on CUSTOMER Acme
```

Le sezioni sono in ordine alfabetico. Senza attività il testo è `NO ACTIVITIES TODAY`. Ogni
valore preso dal database sta su una sola riga.
