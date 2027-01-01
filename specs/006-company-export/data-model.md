# Data model: export delle aziende

Nessuna modifica allo schema. Si leggono `customer`, `referrer`, `contacts` (opt-out) e i
contatori; si scrive una riga di `history`.

## Campi esportabili (in quest'ordine)

Chiave e origine; **P** = predefinito.

| Gruppo | Campi |
|---|---|
| Azienda | `company` P, `contact` P, `legal_status`, `type`, `active`, `status` P, `priority`, `assigned_users` P, `referrer`, `vat`, `cf`, `employees`, `revenue` |
| Sede legale | `address`, `zip`, `city` P, `province` P, `nation` P |
| Sede operativa | `address_operational`, `zip_operational`, `city_operational`, `province_operational`, `nation_operational` |
| Recapiti | `telephone`, `fax`, `email`, `pec`, `url`, e i corrispondenti `…_operational` presenti nella scheda |
| Contatto chiave | `contact_title`, `contact_first_name`, `contact_last_name`, `contact_role`, `contact_email`, `contact_phone`, `contact_opt_out` |
| Altro | `notes`, `insert_datetime` P, `last_update_datetime`, `proposal_count` P, `note_count` P, `reminder_count` P |

I nomi sono quelli di `CompanyWrite`/`CompanyListItem`; l'elenco esatto dei campi operativi si
ricava da `CompanyWrite`, escludendo i nascosti.

## Regole

- Almeno un campo; chiavi sconosciute rifiutate; duplicati ignorati; l'ordine è quello della
  tabella.
- `contact_email` o `contact_phone` aggiungono `contact_opt_out`.
- Vuoto o "-" → cella vuota. Date `DD/MM/YYYY HH:mm` (in XLSX sono date). Contatori numerici.
