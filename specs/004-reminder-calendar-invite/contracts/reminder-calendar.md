# Contratto

## `GET /api/v1/companies/{id}/reminders/{reminderId}/ics`

- 200 `text/calendar; charset=utf-8`, `Content-Disposition: attachment; filename="promemoria-<id>.ics"`,
  `Cache-Control: no-store`. Sola lettura, `METHOD:PUBLISH`.
- 401 senza sessione; 404 se l'azienda non è visibile o il promemoria non è suo.

## Email

| Caso | Oggetto | Metodo |
|---|---|---|
| nuovo, o assegnato aggiunto | `Invito: <tipo> – <azienda> – <gg/mm/aaaa hh:mm>` | `REQUEST` |
| modifica rilevante | `Aggiornato: …` | `REQUEST` |
| eliminazione, assegnato rimosso | `Annullato: …` | `CANCEL` |

Un messaggio per destinatario: testo, parte `text/calendar; method=…` e allegato `invito.ics`.
Organizzatore: `REMINDER_FROM_EMAIL`. Ambiente: `INVITES_ENABLED` (predefinito `false`), più
`SMTP_*` e `REMINDER_FROM_*`.
