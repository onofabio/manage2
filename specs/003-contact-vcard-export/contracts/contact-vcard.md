# Contratto: vCard del contatto

`GET /api/v1/contacts/{contact_id}/vcard`

| Caso | Risposta |
|---|---|
| contatto visibile | 200 |
| inesistente o non visibile | 404 `contact_not_found` |
| sessione assente | 401 |

Intestazioni del 200:

- `Content-Type: text/vcard; charset=utf-8`
- `Content-Disposition: attachment; filename="<ascii>.vcf"; filename*=UTF-8''<nome>.vcf`
- `Cache-Control: no-store`

Il nome del file è `nome cognome`, o in mancanza `contatto-<id>`, senza caratteri di percorso, di
controllo o virgolette. Nella versione ASCII gli accenti si tolgono.

```
BEGIN:VCARD
VERSION:3.0
N:Rossi;Ada;;Dott.ssa;
FN:Dott.ssa Ada Rossi
ORG:Acme S.r.l.
TITLE:Responsabile acquisti
EMAIL;TYPE=INTERNET,PREF:ada@example.com
TEL;TYPE=CELL,VOICE:+39 333 0000000
END:VCARD
```

## Interfaccia

Un pulsante "Scarica vCard" per ogni riga, nella pagina Contatti e nella scheda Contatti
dell'azienda, anche quando il contatto è in sola lettura. Il clic non apre la finestra di
modifica.
