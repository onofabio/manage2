# SPEC — Riscrittura del CRM "Manage" (313 Group)

> Documento di specifica per la riscrittura da zero secondo l'approccio **Spec-Driven Development (SDD)**.
> Ricavato dall'analisi del codice PHP esistente (`crm-php`). Descrive **cosa** deve fare il sistema, non **come**.
> Dove il comportamento attuale è un difetto o un residuo, è segnalato come tale con una proposta.
>
> Stato: v0.32 (export delle aziende) · Data: 01/01/2027

---

## 0. Come leggere questo documento

- **[AS-IS]** = comportamento osservato nel codice attuale, da preservare salvo diversa decisione.
- **[TO-BE]** = miglioramento proposto per la riscrittura.
- **[DA DECIDERE]** = punto aperto per il product owner.
- Ogni requisito ha un ID (`FR-xx`, `NFR-xx`) e criteri di accettazione in formato Given/When/Then (sez. 11).

---

## Decisioni di perimetro (v0.2)
Confermate dal product owner il 19/12/2026:
- **Moduli inclusi:** Aziende, Contatti, Note, Promemoria, Preventivi (con ordini e fatture).
- **Esclusi:** Opportunità (Prospectives), le viste separate Lead/Prospect, tutte le integrazioni esterne (FattureInCloud, KloudyMail, form WordPress CF7, web service SOAP, VIES).
- **Single-tenant:** il sistema serve solo 313 Group.
- L'invio email (SMTP/PEC) e l'invito calendario .ics restano, perché servono a Preventivi e Promemoria: sono infrastruttura, non integrazioni.
- Le sezioni del documento sui moduli esclusi sono marcate **[ESCLUSO v0.2]** e restano solo come riferimento.
- **v0.32:** Export delle aziende in CSV o Excel dall'elenco (FR-21).
- **v0.31:** Allegati dell'azienda (FR-80): caricamento, download ed eliminazione.
- **v0.30:** La voce *Preventivi e ordini* non è più nel menu.
- **v0.29:** Invito di calendario dei promemoria (FR-62): evento di 30 minuti, aggiornamento e annullamento, file `.ics` scaricabile.
- **v0.28:** Il vecchio CRM è disattivato: lo schema del database si può modificare (MIG-06). La tabella `settings` contiene solo impostazioni (FR-DATA-08).
- **v0.27:** Export vCard del singolo contatto (FR-32).
- **v0.26:** Il report giornaliero (FR-100) lo invia Manage 2.0 con un job proprio, avviato una volta al giorno e senza scritture nel database (sez. 7).
- **v0.25:** Le email dei promemoria le invia Manage 2.0 con un job proprio (FR-63, sez. 7). Prima modifica allo schema: colonna facoltativa `reminders.notifiedAt` (MIG-06). La posta del job si configura con variabili d'ambiente.
- **v0.24:** Pagina *Impostazioni* per gli amministratori (FR-90…FR-96b, FR-98): eliminazioni, nomi del menu, email e PEC, testi di preventivi e fatture, aspetto del PDF, tabelle di dominio.
- **v0.23:** Ogni utente può cambiare la propria password dalla barra in alto (FR-05). Confermate le regole della pagina Utenti (FR-97).
- **v0.22:** Pagina *Utenti* per gli amministratori (FR-97): elenco, creazione, modifica, permessi, cambio password ed eliminazione con conferma.
- **v0.21.1:** Anche l'elenco Aziende e le schede Note, Promemoria e Preventivi stanno sempre nella larghezza disponibile, senza scorrimento laterale (NFR-12).
- **v0.21:** Ogni eliminazione chiede sempre conferma prima di procedere (NFR-16). Aggiunte l'eliminazione dell'azienda (FR-19) e quella del contatto dalla scheda dell'azienda (FR-31). L'installazione in produzione è rimandata a uno step successivo.
- **v0.20:** La pagina Contatti e la scheda Contatti dell'azienda stanno sempre nella larghezza disponibile, senza scorrimento laterale (NFR-12).
- **v0.19:** Pagina *Contatti* del menu (FR-30, FR-31): elenco di tutti i contatti, anche senza azienda, con creazione, modifica ed eliminazione.
- **v0.18:** Note e Promemoria non hanno voci di menu né pagine proprie: si usano solo dall'azienda (schede *Note* e *Promemoria*, FR-14, e creazione rapida dai contatori dell'elenco aziende, FR-71). Escluse le liste globali di FR-65 e FR-70.
- **v0.17:** tutte le schermate già sviluppate si usano da smartphone e tablet (NFR-12).
- **v0.3:** si tengono solo i campi oggi **visibili** nell'interfaccia (vedi 4.2). L'export CSV resta. La libreria **Media è esclusa per ora**. Allegati su azienda restano (oggi visibili).
- **v0.6:** la prima versione usa **le stesse tabelle del database attuale** (MariaDB 10.11), senza migrazione dei dati: vecchio e nuovo applicativo possono condividere il database. [v0.25] Unica aggiunta allo schema: `reminders.notifiedAt`. I modelli SQLAlchemy sono ricavati dal dump del 19/12/2026. Lo schema è descritto nell'Appendice B; i vincoli che ne derivano sono marcati **[v0.6]**. [v0.28] Superato: vedi MIG-06.
- **v0.5:** report giornaliero confermato; dashboard rimandata a una fase successiva; nessun controllo sulla P.IVA; nessun campo obbligatorio per ora.
- **v0.4:** niente import CSV. Stack tecnologico deciso (sez. 10): Angular + daisyUI per il frontend, FastAPI + Pydantic + SQLAlchemy + Alembic per il backend.

---

## 1. Contesto e obiettivi

### 1.1 Cos'è oggi
Un CRM web monolitico in PHP procedurale + classi "active record" artigianali (PHP 5.x/7, MySQL via `mysqli`,
jQuery 1.10, Bootstrap 3, SB-Admin), interfaccia in inglese con traduzione italiana via gettext.
Usato da 313 Group per gestire aziende (clienti/lead/prospect), contatti, preventivi→ordini→fatture,
promemoria, note, opportunità ("prospectives"), allegati, export verso newsletter (KloudyMail) e
sincronizzazione con FattureInCloud e con form di siti WordPress (Contact Form 7).

### 1.2 Obiettivi della riscrittura
1. Preservare le funzionalità di business realmente usate.
2. Eliminare i difetti strutturali (sicurezza, campi multivalore in CSV, configurazioni hardcoded).
3. Modello dati relazionale pulito, API documentata, UI moderna e responsive.
4. Testabilità: ogni requisito ha criteri di accettazione verificabili.

### 1.3 Fuori ambito (proposta)
- `phpmyadmin/` e lo zip incluso nel repository, `samples/`, `test*.php`, `phpinfo.php`, `index_1.php`,
  `contacts/export_20171020/`, metodi `*_20180717`, `models/*.tpl.html` (template newsletter statici),
  `stats/proposals` (grafico demo con dati finti), `import.php` (script di import una tantum hardcoded).
- Opportunità (Prospectives), viste Lead/Prospect, integrazioni esterne (vedi "Decisioni di perimetro").
- **Deciso:** il menu principale contiene Aziende, Contatti e, solo per gli admin, Impostazioni e Utenti. [v0.18] Note e Promemoria non sono nel menu. [v0.30] Nemmeno Preventivi e ordini: si usano dalla scheda dell'azienda.

---

## 2. Glossario

| Termine | Significato |
|---|---|
| Azienda (Customer/Company) | Anagrafica dell'organizzazione; il "tipo" la classifica come cliente, lead, prospect, altro |
| Contatto (Contact) | Persona fisica, opzionalmente legata a un'azienda; uno può essere "contatto chiave" |
| Preventivo (Proposal) | Offerta commerciale verso un'azienda; evolve in Ordine e poi Fattura |
| Opportunità (Prospective) | Trattativa/opportunità per un servizio, con valore, scadenza e stato |
| Promemoria (Reminder) | Attività con scadenza e preavviso, assegnata a utenti, notificata via mail/invito calendario |
| Nota (Note) | Annotazione tipizzata e datata su un'entità |
| Storico (History) | Log di audit delle azioni degli utenti |
| Media | Libreria di file comuni allegabili alle mail (es. brochure) |
| Allegato (Attachment) | File caricato e legato a un'entità (oggi solo Azienda) |
| Referrer | Fonte di provenienza dell'azienda (es. "Sito X - form Y") |
| PEC | Posta Elettronica Certificata |
| VIES | Servizio UE di validazione partita IVA |
| ATECO | Classificazione ISTAT delle attività economiche |

---

## 3. Attori, ruoli e permessi

### 3.1 Ruoli [AS-IS]
| Ruolo | Flag | Note |
|---|---|---|
| Utente | `administrator=0` | Accesso secondo i permessi granulari |
| Amministratore | `administrator=1` | Ha implicitamente **tutti** i permessi; vede tutti gli utenti nei filtri; accede a Impostazioni, Utenti e tabelle di dominio |
| Super-amministratore | `superadmin=1` | Unico (insieme ad admin) che può eliminare contatti/note quando `ONLY_ADMIN_CAN_DELETE` è attivo |

### 3.2 Permessi granulari (bitmask `perms`) [AS-IS]
| Bit | Codice | Significato |
|---|---|---|
| 1 | READ_ALL | Vedere tutti i record; **senza** questo permesso l'utente vede solo i record a lui assegnati (`assignedUser`) |
| 2 | EDIT_ALL | Modificare record non assegnati a sé |
| 4 | IMPORT | [ESCLUSO v0.4] Import CSV aziende |
| 8 | EXPORT_CSV | Export CSV aziende/contatti |
| 16 | EXPORT_KM | [ESCLUSO v0.2] Export liste verso KloudyMail |
| 32 | INTEGRATION | [ESCLUSO v0.2] Gestire integrazioni |
| 64 | MEDIA | [ESCLUSO v0.3] Gestire la libreria Media |

### 3.3 Regole di visibilità
- **FR-AUTH-01** Un utente senza READ_ALL vede solo aziende/contatti/preventivi/note/promemoria in cui è tra gli utenti assegnati.
- **FR-AUTH-02** Un utente può modificare un record se è admin, o è assegnato, o ha EDIT_ALL.
- **FR-AUTH-03** Eliminazione: se l'impostazione "solo admin può eliminare" è attiva, solo gli amministratori possono eliminare. [v0.12] Chi elimina deve comunque poter modificare il record (FR-AUTH-02); "amministratori" comprende i super-amministratori. [v0.24] L'interruttore è nella pagina Impostazioni (`settings.ONLY_ADMIN_CAN_DELETE`, categoria `GENERAL`, `1`/`0`); finché nessuno lo salva vale la variabile d'ambiente `ONLY_ADMIN_CAN_DELETE` (default `true`). Vale solo per questo applicativo: il legacy ha una costante nel codice.
- **[TO-BE]** Sostituire flag + bitmask con RBAC esplicito (ruoli → permessi) mantenendo la stessa matrice di default.

---

## 4. Modello dati

> **[v0.6]** Lo schema è quello del database attuale (Appendice B), usato senza modifiche, salvo `reminders.notifiedAt` [v0.25]. I nomi qui sotto sono quelli logici; tabelle e colonne reali sono nell'Appendice B. [v0.28] Lo schema può cambiare secondo MIG-06.
> I campi multivalore restano stringhe di username separati da virgola (`customer.assignedUser`, `reminders.users`); la loro conversione in relazioni N:M è rimandata a una versione successiva.

### 4.1 Diagramma (sintesi)
```
User ─┬─< CompanyAssignment >─ Company ─┬─< Contact
      │                                 ├─< Proposal ─< ProposalItem
      │                                 │                                 ├─< Attachment
      │                                 └── N:M Category / Industry / Product / Activity / AtecoCode
      ├─< Reminder (polimorfico: Company | Contact | Proposal) >─< ReminderAssignee
      ├─< Note     (polimorfico: Company | Contact | Proposal)
      ├─< ExportQuery (filtri salvati)
      └─< HistoryEvent (audit)
Settings (chiave/valore per categoria) · Referrer · LegalStatus · CompanyType
```

### 4.2 Entità principali

**User** — `id, username (unico), email, password (hash), isAdministrator, isSuperadmin, perms, locale`
- [AS-IS] password con `PASSWORD()` di MySQL (deprecato). [TO-BE] Argon2id/bcrypt; migrazione forzando il reset.

**Company** (oggi `customer`) — solo i campi oggi visibili nella scheda (v0.3)
- Identità: `id, company (ragione sociale), legalStatus (forma giuridica, da tabella), type (lista fissa: customer/lead/prospect/other; [v0.6] la tabella customerTypes non esiste), active (sì/no)`
- Commerciale: `assignedUser (uno o più utenti), referrer (fonte, da tabella), status, priority (High/Normal/Low)`
  - Status pipeline: `To contact, Contacted, Contact in future, Budgeted, Closing, Goal, Lost, Not interesting`
- Fiscale e web: `vat (P.IVA), cf (codice fiscale), url`
- Sede legale: `address, zip, city, country (provincia), state (nazione), telephone, fax, email, pec`
- Sede operativa ("se diversa dalla sede legale"): stessi campi con suffisso `_operational`
- Dimensione: `employees, revenue (fatturato), employees_revenueDateTime (data di riferimento di dipendenti/fatturato)`
- Contatto chiave: `contactTitle, contactFirstName, contact (cognome), contactRole, contactEmail, contactPhone`. [v0.6] Restano colonne di `customer` e, come nel legacy, al salvataggio si crea/aggiorna anche il Contact con `keyContact=1` (FR-18).
- Note libere: `notes`
- Tecnici: `insertDateTime, lastUpdateDateTime`
- Derivati in lista: numero preventivi, numero promemoria, numero note.
- **Lista aziende (colonne visibili):** ragione sociale, contatto, città, provincia, nazione, status, assegnato a, data inserimento, contatori.
- **[ESCLUSO v0.3] Campi oggi nascosti, da non riportare:** `language, isForeign, bank, bankBranch, iban, swift, accountOwner` (scheda Dati bancari), `categories, industries, products, activities, codice_ateco, reliability, reliabilityColor, balanceSheet, budgetUpdate, autonomy, ownedBy, ownedIn, manuallyLastUpdate, sendFaxTime`. Il loro contenuto resta nell'archivio della migrazione.
- Nota: senza il campo `language` la scelta del template email IT/EN non è più automatica (vedi FR-43).

**Contact** — campi oggi visibili (v0.3): `id, idCompany (opz.), title, firstName, lastName, role, phone, mobile, email, email2, website, officePhone, officePhone2, note, opt_out` + tecnici `idCustomer (0 = nessuna azienda), keyContact`. [v0.6] La tabella non ha `assignedUser`: la visibilità di un contatto segue quella della sua azienda.
- Lista contatti (colonne): cognome e nome (una sola colonna, v0.19), azienda, ruolo, email, telefono, cellulare, nota, promemoria.
- [ESCLUSO v0.3] Campi oggi nascosti: `address, city, zip, state, vip, star, firstContact, company (testo libero)`.
- Esportabile in vCard.

**Proposal** — `id, idCustomer, insertDate, orderDate, invoiceDate, status (proposal|order|invoice), description (generica), paymentDetails, notes, invoice (numero fattura), invoiceName (nome file)`. [v0.6] Le colonne `code, proposalName, amountOneTime, amountRecurring, assignedUser` usate dal codice PHP non esistono nel database; il totale si calcola dalle righe. La visibilità segue l'azienda.
**ProposalItem** — `idProposal, code (da ProposalProduct), description, amount, discount`
**ProposalProduct** (catalogo) — `id, code, description`

**[ESCLUSO v0.2] Prospective** (opportunità) — `id, idCompany, idService, description, users (multi), creatorUser, detectionDateTime, expirationDateTime, reminderDateTime, status (da prospectiveStatus), value, insert/lastUpdate`

**Reminder** — `id, creatorUser, reminderType, text, users (multi), entityType (CUSTOMER|CONTACT|PROPOSAL), idEntity, dueDateTime, alert (minuti di preavviso), state (aperto/chiuso), insert/lastUpdate` [v0.25] `notifiedAt`: data e ora dell'ultimo invio dell'email, vuoto = mai inviato; non si mostra e non si modifica dall'interfaccia.
**Note** — `id, noteType, text, user, entityType, idEntity, noteDateTime, insert/lastUpdate`
**Attachment** — `id, user, entityType (CUSTOMER), idEntity, fileName, path, insert/lastUpdate`
**[ESCLUSO v0.3] Media** — `name, size` (file in `media/files/`)
**HistoryEvent** — `historyDateTime, idEntity, entityType, user, message`
**[ESCLUSO v0.6] ExportQuery** (la tabella `exportQueries` non esiste) — `id, user, entityType (CUSTOMER|CONTACT), name (unico per utente), query (filtri serializzati)`
**[ESCLUSO v0.2] Integration** — `id, type (1 = WordPress CF7 DB), name, enabled, data (JSON: host, db, tabella, credenziali, prefisso referrer, mappatura campi), lastRun`
**Settings** — `name, value, category` (vedi sez. 7)
**Tabelle di dominio** (CRUD admin): `customerTypes, customerLegalStatus, referrers, noteTypes, reminderTypes, proposalProducts`. [ESCLUSO v0.3] `customerCategories, customerIndustries, customerProducts, customerActivities, customerReliability, Ateco` (legate a campi nascosti).
[ESCLUSO v0.2] `prospectiveServices, prospectiveStatus` e le tabelle di mapping FattureInCloud.

### 4.3 Regole sui dati
- **FR-DATA-01** Unicità azienda (controllo sempre attivo, come oggi `COMPANY_DUPLICATION_CHECK`; confronto secondo la collation del DB, quindi senza distinzione maiuscole/minuscole): non si possono avere due aziende con stessa ragione sociale (non vuota) o stessa P.IVA (non vuota).
- **FR-DATA-01b** Nessun campo azienda obbligatorio (v0.5). Si valida solo il formato dei campi compilati (es. email). Nessun controllo di validità su P.IVA e codice fiscale. [v0.24.1] Formati e lunghezze si controllano solo in scrittura: i dati già presenti nel database si leggono così come sono (es. un'email del legacy con un `;` finale) e la scheda si apre; al salvataggio il valore va corretto.
- **FR-DATA-02** Username utente univoco.
- **FR-DATA-03** Creare/aggiornare un preventivo imposta l'azienda come `active=1`.
- **FR-DATA-04** Le date sono inserite in formato `DD/MM/YYYY [HH:mm]`. [v0.6] Nel database restano in ora locale Europe/Rome senza fuso, come nel legacy; le "zero date" (`0000-00-00`) presenti nei dati si leggono come vuote.
- **FR-DATA-05** Ogni create/update/delete su Company, Contact, Proposal, Note, Reminder, Attachment genera un HistoryEvent.
- **FR-DATA-06** [v0.6] Nessuna cancellazione logica (lo schema non ha la colonna). Le cancellazioni sono fisiche: eliminare un'azienda cancella a cascata i preventivi (FK esistente); contatti, note, promemoria e allegati collegati vanno eliminati dal servizio nella stessa transazione, per non lasciare orfani. [Versione successiva] soft delete e FK complete.
- **FR-DATA-08** [v0.28] La tabella `settings` si usa **solo per le impostazioni**, cioè valori di configurazione scelti da un amministratore. Non vi si scrivono stati tecnici, esiti dei job, contatori, segnaposto o dati di business: se servono, hanno una colonna o una tabella propria, con la sua migrazione (MIG-06).
- **FR-DATA-07** [v0.16] Campo "Assegnato a" (utenti assegnati dell'azienda, `customer.assignedUser`, e del promemoria, `reminders.users`). La tabella `users` non ha un flag di attivazione: è **attivo** un utente che esiste ancora in `users`; uno username rimasto nelle colonne CSV dopo la cancellazione dell'utente è un **utente rimosso** (nel database di sviluppo sono la maggior parte degli username assegnati).
  - Interfaccia, un solo componente condiviso (`app-user-picker`) in *Dati generali* dell'azienda e nella finestra del promemoria: si vedono **solo gli utenti assegnati**, come chip nell'ordine salvato, ciascuna con la "x" per toglierla; un menu "+ Aggiungi utente" offre gli utenti attivi non ancora assegnati. Gli utenti rimossi restano visibili con chip `warning`, icona di avviso e l'etichetta "utente rimosso", e restano assegnati finché qualcuno non li toglie; non si possono riassegnare. In sola lettura spariscono la "x" e il menu. Senza assegnati compare "Nessun utente assegnato".
  - API: chi salva può **aggiungere** solo utenti attivi; gli username già presenti sul record (anche di utenti rimossi) si possono mantenere. Altrimenti 422 `invalid_users` (aziende e promemoria). Il promemoria deve avere almeno un assegnato attivo (FR-60), perché solo quelli ricevono notifiche; per l'azienda non c'è minimo.
  - Filtro "Assegnato a" della lista aziende (FR-12): gli utenti attivi, poi un gruppo "Utenti rimossi" con gli username ancora presenti in `customer.assignedUser` che non esistono più in `users` (solo per gli admin; `former_users` in `GET /api/v1/companies/filters`, confronto senza distinzione maiuscole/minuscole come la collation).
  - Le colonne "Assegnato a" delle liste (aziende, promemoria) mostrano gli username come sono salvati.

---

## 5. Requisiti funzionali

### 5.1 Autenticazione e sessione
- **FR-01** Login con username e password; scelta della lingua al login (default it_IT).
- **FR-02** Logout.
- **FR-03** Tutte le pagine richiedono sessione valida; altrimenti redirect al login.
- **FR-04** La pagina di login mostra link rapidi a strumenti esterni (Gmail, Calendar, Drive, Meet, Office on Top). Confermato v0.5; link configurabili. Aspetto: una riga di pulsanti rotondi con icona ed etichetta sotto il riquadro di accesso, anche su telefono (da 320 px); si aprono in una nuova scheda.
- **FR-05** [v0.23] Ogni utente, anche senza permessi, cambia la propria password premendo il suo nome nella barra in alto. Servono la password attuale e la nuova scritta due volte, con le regole di FR-97 (almeno 10 caratteri, niente barra rovesciata) e diversa dall'attuale. Vale anche nel legacy. La sessione in uso resta aperta, le altre dell'utente in Manage 2.0 si chiudono. API `PUT /api/v1/auth/password` con `{"current_password", "new_password"}` (204; 422 `wrong_current_password`, `password_unchanged`, `password_too_short`, `password_backslash`). Storico "Changed password of user: <nome>".
- [AS-IS] reCAPTCHA presente in pagina ma la verifica lato server è **commentata**. [TO-BE] rate limiting + CAPTCHA o MFA.

### 5.2 Aziende
- **FR-10** Lista paginata (100 righe/pagina di default; scelta 25/50/100/200) e ordinabile per colonna (ordine secondario per id). Colonne: ragione sociale, contatto (nome + cognome del contatto chiave), città, provincia, nazione, status, assegnato a, data inserimento, contatori di preventivi, note e promemoria. Le aziende non attive restano in lista, evidenziate. [v0.21.1] Provincia e nazione stanno nella colonna della città, la data inserimento sotto lo status; ogni campo resta ordinabile. API: `GET /api/v1/companies` (parametri `page`, `page_size`, `sort`, `direction`, `search` e i filtri di FR-12), `GET /api/v1/companies/filters` (valori per i filtri; un non admin vede solo sé stesso nella lista utenti; [v0.16] per gli admin anche gli utenti rimossi ancora assegnati, FR-DATA-07).
- **FR-11** Ricerca testuale su P.IVA, ragione sociale, contatto, città (legale e operativa).
- **FR-12** Filtri: attivo, tipo, utente assegnato, priorità, status, telefono, P.IVA, referrer. [ESCLUSO v0.3] filtri per settore e codice ATECO. I filtri (con ordinamento e righe per pagina) persistono per utente nel browser (localStorage, v0.7); la pagina riparte da 1. Telefono e P.IVA filtrano per "contiene"; utente assegnato per appartenenza alla lista CSV.
- **FR-13** [ESCLUSO v0.2] Viste separate "Leads" e "Prospects". Il tipo azienda (cliente/lead/prospect/altro) resta come campo e filtro nella lista aziende.
- **FR-14** Scheda azienda a schede: *Dati generali, Contatti, Note, Promemoria, Preventivi e ordini, Allegati* ([ESCLUSO v0.3] la scheda Dati bancari), con creazione rapida di ciascuna entità figlia.
  - [v0.9] Pagine: `/companies/new` (solo *Dati generali*; le altre schede si attivano dopo il primo salvataggio) e `/companies/:id/<scheda>`. Intestazione con ragione sociale, tipo, status, "non attiva" e "sola lettura" quando l'utente non può modificare. Ogni scheda di entità collegata mostra il numero di elementi; per ora sono segnaposto, da sostituire una alla volta.
  - [v0.9] *Dati generali*: dati principali (ragione sociale, forma giuridica, tipo, status, priorità, segnalatore, attiva, utenti assegnati), sede legale, sede operativa (nascosta finché vuota, con "copia dalla sede legale"), dati fiscali e dimensione, contatto chiave, note. Lunghezze massime pari alle colonne della tabella `customer` (es. CAP 5 caratteri, note 255 byte); email e PEC controllate solo se compilate.
  - [v0.9] API: `GET /api/v1/companies/{id}` (404 se non esiste o non è visibile, FR-AUTH-01; include i contatori e `can_edit`), `POST /api/v1/companies` (201), `PUT /api/v1/companies/{id}` (403 senza diritti di modifica, FR-AUTH-02), `GET /api/v1/companies/form-options` (tipi, status, priorità, forme giuridiche, segnalatori, tutti gli utenti assegnabili). Duplicati: 409 con `{"code": "company_exists", "field": "company"|"vat"}`.
  - [v0.10] Scheda *Contatti*: elenco in sola lettura dei contatti dell'azienda (`idCustomer`), contatto chiave in cima e poi per cognome e nome. Colonne: nome (con titolo), ruolo, email, telefono (o telefono ufficio se manca), cellulare, nota, numero di promemoria del contatto; badge "contatto chiave" e "opt-out". API `GET /api/v1/companies/{id}/contacts` (404 se l'azienda non è visibile). Da v0.11 la scheda permette anche di creare e modificare i contatti (FR-31).
  - [v0.11] "Nuovo contatto" e clic sulla riga aprono una finestra con i campi visibili del contatto (titolo, nome, cognome, ruolo, email, email 2, telefono, cellulare, telefono ufficio 1 e 2, sito web, note, opt-out), nessuno obbligatorio, lunghezze pari alle colonne di `contacts`. Serve il diritto di modifica sull'azienda (FR-AUTH-02). Il flag di contatto chiave non si cambia qui: segue i dati generali (FR-18). Modificare il contatto chiave aggiorna anche i campi del contatto chiave in `customer`; per questo il suo cellulare può avere al massimo 20 caratteri (`customer.contactPhone`). API `POST /api/v1/companies/{id}/contacts` (201) e `PUT /api/v1/companies/{id}/contacts/{contactId}` (404 se il contatto è di un'altra azienda). Storico: "Added contact" / "Updated contact" con entityType CONTACT (il legacy non scriveva storico per i contatti; lo richiede FR-DATA-05). L'eliminazione è in FR-31.
  - [v0.12] Scheda *Note* (FR-70): note dell'azienda (`entityType = CUSTOMER`), dalla più recente (`noteDateTime` decrescente, poi id). Colonne: data e ora, tipo (da `noteTypes`, etichette tradotte; i tipi aggiunti in seguito si mostrano come sono), testo (a capo conservati), autore. Chi vede l'azienda vede tutte le sue note, chiunque le abbia scritte (il legacy mostrava ai non admin solo le proprie, ma contava tutte le note nella lista: si sceglie la regola FR-AUTH-01). "Nuova nota" e la matita aprono una finestra con data e ora (default adesso; vuota = adesso, come nel legacy), tipo (default "Nota libera") e testo obbligatorio (al massimo 65.535 caratteri, colonna TEXT). Serve il diritto di modifica sull'azienda (FR-AUTH-02); l'autore resta quello originale anche quando un altro utente modifica la nota. Il cestino elimina dopo conferma secondo FR-AUTH-03. API `GET /api/v1/notes/types`, `GET|POST /api/v1/companies/{id}/notes`, `PUT|DELETE /api/v1/companies/{id}/notes/{noteId}` (404 se la nota è di un'altra entità; 422 `invalid_note_type`). `GET /api/v1/companies/{id}` restituisce anche `can_delete`. Storico con i messaggi e la convenzione del legacy, letta dal report giornaliero: "Added note" / "Updated note" con l'id della **nota** e `entityType = CUSTOMER`; "Deleted note" con l'id dell'**azienda**.
  - [v0.13] Scheda *Promemoria* (FR-60, FR-61, FR-64): promemoria dell'azienda (`entityType = CUSTOMER`); prima gli aperti, dalla scadenza più vicina, poi i chiusi, dal più recente (poi per id). Colonne: scadenza (evidenziata in `error` se il promemoria aperto è scaduto, in `warning` se scade oggi), tipo (da `reminderTypes`, etichette tradotte; i tipi aggiunti in seguito si mostrano come sono), testo (a capo conservati), preavviso, assegnati, creatore, stato. Come per le note, chi vede l'azienda vede tutti i suoi promemoria, a chiunque siano assegnati (FR-AUTH-01 sull'azienda). "Nuovo promemoria" e la matita aprono una finestra con scadenza obbligatoria (default: domani alle 9:00), preavviso (le scelte del legacy: nessun avviso, alla scadenza, 15 e 30 minuti, 1, 2, 3, 4, 8 e 12 ore, 1, 2 e 3 giorni, 1 e 2 settimane; `-1` = nessun avviso; un valore diverso già nel database si mostra in minuti), tipo (default il primo), testo obbligatorio e utenti assegnati (almeno uno attivo, FR-DATA-07; default l'utente corrente; la colonna TINYTEXT ne contiene al massimo 255 caratteri). Serve il diritto di modifica sull'azienda (FR-AUTH-02); il creatore resta quello originale. Il pulsante di stato chiude o riapre il promemoria (FR-64). Il cestino elimina dopo conferma secondo FR-AUTH-03. Il contatore della scheda, come i contatori della lista aziende e della scheda Contatti, conta solo i promemoria **aperti** (`state = 0`), come nel legacy. API `GET /api/v1/reminders/options` (tipi e utenti assegnabili), `GET|POST /api/v1/companies/{id}/reminders`, `PUT|DELETE /api/v1/companies/{id}/reminders/{reminderId}`, `PUT /api/v1/companies/{id}/reminders/{reminderId}/state` con `{"closed": true|false}` (404 se il promemoria è di un'altra entità; 422 `invalid_reminder_type`, `invalid_users`, `users_too_long`, `text_too_long`). FR-61: nel database il testo resta con il suffisso del legacy " - Azienda: <ragione sociale>", aggiornato a ogni salvataggio; l'API lo toglie in lettura (anche la variante inglese " - Company: …"), così modificando un promemoria il suffisso non si ripete (il legacy lo duplicava). Storico come per le note: "Added reminder" / "Updated reminder" (anche per chiusura e riapertura) con l'id del **promemoria** e `entityType = CUSTOMER`; "Deleted reminder" con l'id dell'**azienda**. [v0.29] Il salvataggio invia l'invito di calendario (FR-62); la notifica è del job della sez. 7 (FR-63).
  - [v0.14] Scheda *Preventivi e ordini* (FR-40, FR-41, FR-42, FR-46): preventivi dell'azienda (`idCustomer`), dal più recente (`insertDate` decrescente, poi id), come nel legacy. Colonne: numero (id), data di inserimento, descrizione generica, stato (*Preventivo*, *Ordine* con la data d'ordine, *Fattura* con la data e il numero di fattura, o un avviso `warning` "numero fattura mancante", FR-42), importo; in fondo il totale della scheda. L'importo di un preventivo è la somma degli importi delle righe meno la somma degli sconti: lo sconto di una riga è un importo in euro, non una percentuale, come nel legacy (elenco e PDF). Chi vede l'azienda vede tutti i suoi preventivi (la visibilità segue l'azienda, sez. 4.2). "Nuovo preventivo" e la riga aprono una finestra con descrizione generica, righe (codice dal catalogo `proposalProducts`, facoltativo; descrizione obbligatoria, al massimo 255 caratteri; importo obbligatorio e sconto, default 0, entrambi tra 0 e 99.999.999,99 con due decimali, sconto non superiore all'importo; almeno una riga, al massimo 100), condizioni di pagamento e note, con i totali (importi, sconti, totale) aggiornati mentre si scrive. Scegliere un codice compila la descrizione della riga se è vuota. Un codice già salvato che non è più nel catalogo resta selezionabile; il codice si salva al massimo di 20 caratteri (colonna `proposalItems.code`). Serve il diritto di modifica sull'azienda (FR-AUTH-02). Come nel legacy, il salvataggio sostituisce tutte le righe e imposta l'azienda come attiva (FR-DATA-03). In stato *Ordine* o *Fattura* la finestra è in sola lettura (FR-41) e l'API risponde 409 `proposal_locked`. Il pulsante di stato porta il preventivo al passo successivo dopo una conferma: *Preventivo → Ordine* (imposta `orderDate` = oggi), *Ordine → Fattura* (imposta `invoiceDate` = oggi; nella stessa conferma si può già scrivere il numero di fattura); ogni altro passaggio è rifiutato con 409 `invalid_status_transition`. Su una fattura il numero (al massimo 10 caratteri, colonna `proposal.invoice`) si inserisce o si modifica in seguito (FR-42); su un preventivo non fatturato l'API risponde 409 `not_invoiced`. Il cestino elimina il preventivo in qualunque stato dopo conferma secondo FR-AUTH-03; le righe se ne vanno con la FK, le note e i promemoria del preventivo (`entityType = PROPOSAL`) sono eliminati nella stessa transazione (FR-DATA-06). API `GET /api/v1/proposals/products` (catalogo), `GET|POST /api/v1/companies/{id}/proposals`, `PUT|DELETE /api/v1/companies/{id}/proposals/{proposalId}`, `PUT /api/v1/companies/{id}/proposals/{proposalId}/status` con `{"status": "order"|"invoice", "invoice": "..."}`, `PUT /api/v1/companies/{id}/proposals/{proposalId}/invoice` con `{"invoice": "..."}` (404 se il preventivo è di un'altra azienda). Storico: i messaggi del legacy "Change status to: order" / "Change status to: invoice" e "Set invoice number: <numero>" con l'id del **preventivo** e `entityType = PROPOSAL` (il report giornaliero li legge così); il legacy non scriveva storico per creazione, modifica ed eliminazione, che FR-DATA-05 richiede: "Added proposal" / "Updated proposal" con l'id del **preventivo** e `entityType = PROPOSAL`, "Deleted proposal" con l'id dell'**azienda** e `entityType = CUSTOMER` (il report non troverebbe più il preventivo). Rimandati, perché richiedono servizi che non esistono ancora: upload del PDF della fattura (FR-42; il nome di un file già caricato dal legacy si mostra in sola lettura), invio di preventivo e fattura via email/PEC (FR-43, FR-44), note e promemoria del singolo preventivo (FR-60, FR-70 su `PROPOSAL`), lista globale (FR-45) e gestione del catalogo (FR-46, FR-98).
  - [v0.15] PDF del preventivo (FR-40, FR-94): `GET /api/v1/companies/{id}/proposals/{proposalId}/pdf?lang=it|en` (default `it`; 404 se il preventivo non è visibile o è di un'altra azienda; 422 per altre lingue) restituisce `application/pdf` da aprire in una nuova scheda (`inline`, nome `preventivo-<id>.pdf` o `proposal-<id>.pdf`). Lo può scaricare chi vede l'azienda (il legacy lo mostrava solo a chi poteva modificare, ma i dati sono gli stessi della finestra in sola lettura), in qualunque stato. Generato lato backend da un template HTML (Jinja2 → xhtml2pdf, libreria solo Python, senza dipendenze di sistema), A4, con la struttura del legacy: logo, titolo "Preventivo / Ordine", riquadro cliente (ragione sociale, indirizzo, CAP, città e provincia, P.IVA / C.F., telefono, contatto chiave), riquadro ordine (data e numero = id), descrizione generica se presente, righe (codice, descrizione, importo; sotto a ogni riga scontata una riga in corsivo "SCONTO: <descrizione>" con l'importo negativo), totale IVA esclusa, dettagli di pagamento, note aggiuntive, data di accettazione e riquadro per firma e timbro "per riconoscimento del debito e accettazione delle condizioni generali"; piè di pagina con il testo del footer e "Pagina n / m". Importi "€ 1.200,50" (inglese "€ 1,200.50"), date `DD/MM/YYYY`. Testi IT/EN dalle traduzioni del legacy; la lingua si sceglie a ogni download (FR-43): l'icona della riga apre l'italiano, la finestra del preventivo offre italiano e inglese. Aspetto dalle impostazioni LAYOUT già nel database (FR-94): colori `HEADER1_*`, `HEADER2_*`, `ITEMS_*`, `FOOTER_*` (solo valori esadecimali; altrimenti la palette 313 della sez. 10.1), `FOOTER_TEXT` (HTML del legacy: si tiene solo il testo, riga per riga) e `LOGO` (nome di un file .png/.jpg nella cartella `<STORAGE_DIR>/layout/logo/`, fuori dalla webroot; senza file il PDF esce senza logo). Il template non carica altre risorse: i testi inseriti dagli utenti sono sempre escapati. [v0.24] Queste impostazioni si gestiscono nella pagina Impostazioni (FR-94).
  - [v0.9, confermato dal PO] Chi crea un'azienda senza READ_ALL viene aggiunto agli assegnati, altrimenti non la vedrebbe più.
  - [v0.9] Ogni salvataggio scrive nello storico i messaggi del legacy "Added customer" / "Updated customer" (FR-DATA-05), così il report giornaliero resta invariato.
- **FR-15** [ESCLUSO v0.2] Validazione P.IVA tramite VIES (paese UE + numero) con precompilazione dei dati restituiti.
- **FR-16** [ESCLUSO v0.3] Autocompletamento codici ATECO (ricerca paginata).
- **FR-17** Assegnazione a uno o più utenti.
- **FR-18** Il contatto chiave inserito in scheda azienda crea/aggiorna il relativo Contact con `isKeyContact`.
- **FR-19** Eliminazione secondo FR-AUTH-03.
  - [v0.21] Pulsante "Elimina azienda" nell'intestazione della scheda azienda, visibile solo a chi può eliminare (`can_delete`). La conferma (NFR-16) riporta quanti contatti, note, promemoria, preventivi e allegati spariscono con l'azienda, compresi i promemoria chiusi e i record dei suoi contatti e preventivi, e avvisa se tra i preventivi ci sono ordini o fatture. Finché il riepilogo non è caricato non si può confermare. Dopo l'eliminazione si torna all'elenco, con un messaggio.
  - [v0.21] Eliminazione fisica in un'unica transazione (FR-DATA-06): note, promemoria e allegati dell'azienda, dei contatti e dei preventivi; contatti; preventivi con le righe (FK). [v0.31] Degli allegati si eliminano le righe e, dopo il salvataggio, i file nella cartella degli allegati (FR-80). Lo storico resta. Un solo evento, sull'azienda: "Deleted customer: <ragione sociale>" (con il nome, perché la riga non esiste più e il report giornaliero non potrebbe ricavarlo).
  - [v0.21] API `GET /api/v1/companies/{id}/deletion-summary` e `DELETE /api/v1/companies/{id}` (204; 404 se non visibile, 403 senza diritto).
- **FR-20** [ESCLUSO v0.4] Import CSV (perm. IMPORT) in wizard: (1) upload file, separatore, presenza intestazioni → anteprima colonne e prima riga; (2) associazione colonna→campo importabile (ragione sociale, indirizzo, CAP, città, provincia, nazione, telefono, email, fax, PEC, P.IVA, CF, sito, cognome/nome/email/telefono contatto, settori, categorie, attività, note); (3) import.
- **FR-21** Export delle aziende in CSV o Excel (`.xlsx`) dall'elenco (perm. EXPORT_CSV). [v0.32] Sostituisce il wizard: niente filtri propri né anteprima.
  - Contiene le aziende che soddisfano ricerca e filtri dell'elenco, nello stesso ordine, **senza paginazione**, limitate a quelle visibili (FR-AUTH-01).
  - L'utente sceglie i campi (almeno uno) tra quelli visibili dell'azienda e del contatto chiave, l'opt-out, le date e i contatori; sono preselezionati quelli dell'elenco (ragione sociale, contatto, status, assegnato a, città, provincia, nazione, data inserimento, preventivi, note, promemoria aperti). La scelta, con il formato, è ricordata per utente nel browser.
  - Con l'email o il cellulare del contatto chiave si esporta anche il suo opt-out (FR-35).
  - Intestazioni, sì/no ed etichette di tipo, status e priorità nella lingua della sessione. CSV: UTF-8 con BOM, separatore `;`, apostrofo davanti ai testi che iniziano con `= + - @`, tabulazione o a capo. Excel: i testi sono sempre testo, date e contatori hanno il loro tipo.
  - API `POST /api/v1/companies/export`; il file `aziende-AAAA-MM-GG` non resta sul server. Storico "Exported companies: <n> (csv|xlsx)" con `entityType = CUSTOMER` e id 0.
- **FR-22** [ESCLUSO v0.2] Export verso KloudyMail (perm. EXPORT_KM): crea o sceglie una lista, mappa i campi e invia gli iscritti tramite API.

### 5.3 Contatti
- **FR-30** Lista paginata, ricerca, filtri (incl. utente assegnato), ordinamento.
  - [v0.19] Pagina `/contacts`: colonne della sez. 4.2, 100 righe per pagina (25/50/100/200). Si ordina per ogni colonna tranne la nota (default cognome e nome); le righe con il campo vuoto stanno sempre in fondo. Ricerca per nome e cognome (in qualunque ordine), azienda, ruolo, email e telefoni. Filtri: utente assegnato all'azienda, collegato o no a un'azienda, contatto chiave, opt-out; persistono per utente nel browser come FR-12. Il nome dell'azienda porta alla sua scheda; il contatore dei promemoria conta solo gli aperti.
  - [v0.20] Nella pagina e nella scheda azienda il ruolo sta sotto il nome, e telefono e cellulare nella stessa colonna ("Tel.", "Cell."); nella pagina ogni campo resta ordinabile. Le colonne hanno larghezze proporzionali e i testi lunghi vanno a capo.
  - [v0.19] Visibilità: un contatto segue la sua azienda (FR-AUTH-01/02). Un contatto senza azienda, o la cui azienda non esiste più, si vede con READ_ALL e si modifica con EDIT_ALL.
  - [v0.19] API `GET /api/v1/contacts` (`page`, `page_size`, `sort`, `direction`, `search`, `assigned_user`, `has_company`, `key_contact`, `opt_out`); ogni riga ha `can_edit` e `can_delete`.
- **FR-31** CRUD contatto, collegato o meno a un'azienda; flag opt-out ([ESCLUSO v0.3] VIP e Star).
  - [v0.19] Dalla pagina Contatti la finestra è la stessa della scheda azienda (FR-14) più il campo *Azienda*, facoltativo: si cerca per nome tra le aziende che l'utente può modificare (al massimo 20 risultati). Chi non ha sia READ_ALL sia EDIT_ALL deve scegliere un'azienda, altrimenti non vedrebbe più il contatto (422 `company_required`). L'azienda di un contatto chiave non si cambia (422 `key_contact_company_locked`), perché i suoi dati sono copiati in `customer` (FR-18).
  - [v0.19] Eliminazione dopo conferma, secondo FR-AUTH-03, con le note, i promemoria e gli allegati del contatto (FR-DATA-06). Eliminare il contatto chiave svuota anche i campi del contatto chiave dell'azienda: altrimenti il salvataggio successivo dell'azienda lo ricreerebbe (FR-18). Storico "Deleted contact" sull'azienda, o sul contatto se non ha azienda.
  - [v0.21] Il contatto si elimina anche dalla scheda *Contatti* dell'azienda, con le stesse regole e la stessa API.
  - [v0.19] API `POST /api/v1/contacts` (201), `PUT|DELETE /api/v1/contacts/{id}` (404 se non visibile), `GET /api/v1/contacts/company-options?search=`.
- **FR-32** Export vCard del singolo contatto.
  - [v0.27] Pulsante "Scarica vCard" su ogni riga della pagina Contatti e della scheda *Contatti* dell'azienda. Basta vedere il contatto (FR-AUTH-01); EXPORT_CSV non serve e l'opt-out non lo impedisce. vCard 3.0 in UTF-8 con titolo, nome, cognome, azienda collegata, ruolo, email, email 2, telefono, cellulare, telefoni d'ufficio, sito web e nota; i campi nascosti non si esportano; i valori vuoti o "-" si omettono. Il file si genera a ogni richiesta e non resta sul server (NFR-05). API `GET /api/v1/contacts/{id}/vcard` (404 se non visibile). Lo scaricamento non scrive nello storico.
- **FR-33** Export CSV contatti (perm. EXPORT_CSV, **confermato v0.3**) con costruttore di filtri: campi azienda e contatto (assegnato a, ragione sociale, indirizzo, CAP, provincia, città, note azienda, nome, cognome, opt-out; [ESCLUSO v0.3] ATECO, categoria e indirizzo del contatto) e operatori *contiene / uguale / inizia con / finisce con*, con autocompletamento dei valori.
- **FR-34** [ESCLUSO v0.6] Salvataggio di filtri con nome (richiederebbe la tabella `exportQueries`, che non esiste). I filtri dell'export si impostano a ogni utilizzo.
- **FR-35** I contatti con opt-out non devono finire negli export marketing. [TO-BE: regola esplicita; oggi è solo un campo filtrabile]

### 5.4 Preventivi, ordini, fatture
- **FR-40** [v0.6] Solo la modalità **GENERATED** (è quella impostata in produzione; la modalità FROM_FILE richiede colonne che non esistono). Descrizione originale delle due modalità:
  - **GENERATED**: righe (codice da catalogo, descrizione, importo, sconto) + descrizione generica, condizioni di pagamento, note; PDF generato da template HTML con logo e colori configurabili.
  - **FROM_FILE**: upload del PDF del preventivo + codice, nome, importo una tantum, importo ricorrente.
- **FR-41** Ciclo di vita: `proposal → order → invoice`. Passaggio a *order* imposta `orderDate`; a *invoice* imposta `invoiceDate`. Conferma esplicita a ogni passaggio. Solo in stato *proposal* il preventivo è modificabile, poi è in sola lettura.
- **FR-42** In stato *invoice*: inserimento/modifica del numero fattura (avviso visivo se mancante) e upload del PDF della fattura.
- **FR-43** Invio del preventivo via email: destinatario, destinatari aggiuntivi, oggetto e corpo precompilati da template IT/EN, allegato il PDF. Con il campo lingua escluso, la lingua del template si sceglie al momento dell'invio (default IT). [ESCLUSO v0.3] allegati dalla libreria Media.
- **FR-44** Invio della fattura via email ordinaria e/o PEC (SMTP distinti), con template IT/EN (lingua scelta all'invio); ogni invio genera un evento di storico distinto (mail / PEC).
- **FR-45** Lista globale preventivi con filtri (stato, azienda, utente, date) e ordinamento.
- **FR-46** Catalogo prodotti/servizi per preventivo (codice, descrizione), CRUD admin.
- **FR-47** Storico del preventivo: cambi di stato, numero fattura, upload, invii.

### 5.5 [ESCLUSO v0.2] Opportunità (Prospectives)
- **FR-50** CRUD opportunità legata a un'azienda: servizio, descrizione, utenti assegnati, data rilevazione, data scadenza, data/ora promemoria, stato, valore.
- **FR-51** Lista globale con ricerca per azienda/descrizione, filtro utente e stato.
- **FR-52** Alla data/ora promemoria, email agli utenti assegnati con azienda, descrizione e scadenza.

### 5.6 Promemoria
- **FR-60** CRUD promemoria su Azienda, Contatto o Preventivo: tipo, testo, scadenza, preavviso, utenti assegnati.
- **FR-61** Il testo è arricchito con il riferimento all'entità (es. "… - Azienda: X").
- **FR-62** [v0.29] Alla creazione di un promemoria con scadenza futura, e alle modifiche di scadenza, preavviso, tipo o testo, ogni assegnato con indirizzo valido riceve un invito di calendario (iCalendar `METHOD:REQUEST`, **30 minuti** dalla scadenza, fuso Europe/Rome, avviso pari al preavviso, nessuno con "nessun avviso"). Un assegnato aggiunto riceve l'invito; gli altri non ricevono nulla se cambiano solo gli assegnati. All'eliminazione del promemoria (anche con la sua azienda) e alla rimozione di un assegnato parte l'annullamento (`METHOD:CANCEL`) dello stesso evento; chiusura e riapertura non inviano nulla, e la modifica di un promemoria chiuso non invia inviti. Per scadenze passate non parte nulla. La posta parte dopo il salvataggio, senza bloccarlo né annullarlo se fallisce (errore nel log, senza nuovi tentativi); si abilita con `INVITES_ENABLED` e usa la posta dei promemoria. Chi vede l'azienda scarica il file `.ics` del promemoria (`GET /api/v1/companies/{id}/reminders/{reminderId}/ics`). Le risposte all'invito non sono registrate.
- **FR-63** All'orario `dueDateTime - alert`, email di notifica agli assegnati.
  - [v0.25] Non si notificano i promemoria chiusi né quelli con "nessun avviso" (`alert = -1`). Vale per i promemoria di aziende, contatti e preventivi, creati da entrambi gli applicativi.
  - [v0.25] Un messaggio in italiano a ogni assegnato esistente e con email valida, con entità collegata, tipo, scadenza `DD/MM/YYYY HH:mm` e testo.
  - [v0.25] Si invia se `notifiedAt` è vuoto o precede il momento di notifica: una scadenza spostata in avanti genera una nuova email.
  - [v0.25] Se falliscono tutti i destinatari si ritenta per 24 ore dal momento di notifica, o dall'ultima modifica se successiva; l'abbandono si registra nel log se il job è attivo in quel momento. Se l'invio riesce almeno per uno, o il processo si interrompe durante l'invio, non si ritenta.
  - [v0.25] Un promemoria salvato dopo il momento di notifica ma prima della scadenza parte subito; salvato dopo la scadenza non parte. Nulla di ciò che era dovuto prima dell'attivazione viene inviato.
  - [v0.25] Modalità di prova che elenca promemoria e destinatari senza inviare né scrivere. L'invio non scrive nello storico.
- **FR-64** Chiusura/riapertura del promemoria (toggle `state`).
- **FR-65** [ESCLUSO v0.18] Lista globale filtrabile per utente, tipo, stato, intervallo date.

### 5.7 Note
- **FR-70** CRUD note tipizzate e datate su Azienda/Contatto/Preventivo. [ESCLUSO v0.18] Lista globale con filtri.
- **FR-71** Contatori di note e promemoria visibili nelle liste aziende. [v0.12] Nella lista aziende il contatore delle note di un'azienda modificabile è un pulsante che apre la finestra "Nuova nota" (FR-70) senza lasciare l'elenco; al salvataggio il contatore si aggiorna. Per le aziende in sola lettura resta un semplice badge. Per questo ogni riga di `GET /api/v1/companies` ha `can_edit` (FR-AUTH-02). [v0.13] Allo stesso modo il contatore dei promemoria (aperti) di un'azienda modificabile apre la finestra "Nuovo promemoria" (FR-60) senza lasciare l'elenco; al salvataggio il contatore si aggiorna. [v0.14] Anche il contatore dei preventivi di un'azienda modificabile apre la finestra "Nuovo preventivo" (FR-40) senza lasciare l'elenco: la finestra è la stessa della scheda, con le righe in un riquadro più largo; al salvataggio il contatore si aggiorna.

### 5.8 Allegati
- **FR-80** Upload/elenco/eliminazione di allegati su azienda, nella scheda *Allegati* (FR-14). [v0.31]
  - Chi vede l'azienda vede l'elenco (nome, dimensione, data, autore; dal più recente) e scarica; per caricare serve il diritto di modifica (FR-AUTH-02), per eliminare quello di FR-AUTH-03, con conferma (NFR-16).
  - Uno o più file per volta, ognuno accettato o rifiutato per conto proprio: da 1 byte a 20 MB, estensione tra pdf, doc, docx, xls, xlsx, ppt, pptx, odt, ods, odp, txt, csv, rtf, xml, jpg, jpeg, png, gif, webp, heic, eml, msg, zip, p7m. Il contenuto non si ispeziona (nessun antivirus).
  - I file stanno in `<STORAGE_DIR>/attachments/` con un nome generato; nel database `fileName` è il nome originale ripulito (al massimo 100 caratteri, estensione conservata) e `path` il nome generato. Si servono solo tramite API, come download (`application/octet-stream`, NFR-05).
  - Gli allegati già nel database restano in elenco; se il file non è nella cartella compare "File non disponibile" (MIG-05).
  - API `GET|POST /api/v1/companies/{id}/attachments`, `GET …/attachments/{attachmentId}/file`, `DELETE …/attachments/{attachmentId}`. Errori: 422 `empty_file`, `file_too_big`, `type_not_allowed`; 404 `attachment_not_found`, `file_not_available`.
  - Storico "Added attachment" / "Deleted attachment" con l'id dell'**azienda** ed `entityType = CUSTOMER`.
- **FR-81** [ESCLUSO v0.3] Libreria Media (perm. MEDIA): upload, elenco, eliminazione; i file sono selezionabili come allegati nelle mail.

### 5.9 Impostazioni (solo admin)
- [v0.24] Pagina `/settings`, solo per gli amministratori (gli altri ricevono 403 dall'API e la pagina non si apre), con le schede *Generale*, *Email e PEC*, *Preventivi*, *Fatture*, *Aspetto PDF*, *Tabelle*. Ogni modulo ha il suo salvataggio.
  - Le righe di `settings` sono quelle del legacy (stessi nomi, categorie e formati): le modifiche valgono subito anche lì. Si scrivono **solo i valori cambiati**, così un testo che nessuno ha toccato resta identico.
  - Le password SMTP e PEC non escono mai dall'API, che dice solo se ce n'è una (`has_password`); in scrittura `null` = invariata, `""` = tolta. Restano in chiaro nel database perché il legacy le legge così (debito di sicurezza, sez. 12).
  - Testi su una riga: niente `< > " \` né caratteri di controllo, perché il legacy li stampa senza escape; solo caratteri latin1. I corpi delle email sono HTML riscritto dal backend con i soli tag `p, br, strong, em, u, a (http, https, mailto), ul, ol, li`.
  - Storico con `entityType = SETTINGS`: "Updated settings: <sezione>", "Deleted PDF logo", "Added|Updated|Deleted <tabella>: <nome>"; mai i valori delle impostazioni.
  - API `GET /api/v1/settings`; `PUT /api/v1/settings/{general|mail|pec|proposals|invoices|layout}`; `GET|PUT|DELETE /api/v1/settings/layout/logo`; `GET /api/v1/settings/layout/preview?lang=it|en`. Errori 422 `{"code", "field"}`: `invalid_characters`, `invalid_email`, `invalid_host`, `invalid_colour`, `invalid_logo`, `logo_too_big`, `too_long`.
  - Finché non esiste il servizio email di questo applicativo, FR-90…FR-93 servono solo al legacy; la pagina lo dice. [v0.25] Anche il job dei promemoria non le usa (sez. 7).
- **FR-90** SMTP ordinario: host, porta, utente, password, SSL.
- **FR-91** PEC: host, porta, utente, password, mittente.
- **FR-92** Preventivi: modalità, mittente (nome, email), oggetto e corpo IT/EN. [v0.24] La modalità (generato / da file) vale solo per il legacy.
- **FR-93** Fatture: mittente, oggetto e corpo IT/EN.
- **FR-94** Layout PDF: logo (upload), colori sfondo/testo righe e footer, testo footer.
  - [v0.24] Otto colori (titoli dei riquadri, intestazioni, righe, piè di pagina; sfondo e testo), con anteprima e ritorno ai colori predefiniti. Il piè di pagina si scrive come testo semplice, una riga per volta. Un PDF di prova mostra l'aspetto salvato su dati inventati.
  - [v0.24] Logo PNG o JPEG (controllato dal contenuto, non dal nome), al massimo 500 KB e 4000 px per lato, ridotto nel PDF a un riquadro di 120 × 18 mm, salvato in `<STORAGE_DIR>/layout/logo/` con un nome generato e scritto nella chiave `LOGO_MANAGE2`. La chiave `LOGO` del legacy non si tocca, perché indica un file nella cartella del legacy; si usa se non c'è un logo caricato qui. L'eliminazione chiede conferma (NFR-16).
- **FR-95** [ESCLUSO v0.2] KloudyMail: URL, API key, account code, mittente.
- **FR-96** Etichette personalizzabili delle voci di menu (Aziende, Contatti; [v0.30] non più Preventivi, che non è nel menu: il valore già salvato resta). [v0.24] Al massimo 30 caratteri; vuota = nome standard. Le vede ogni utente (`menu_labels` in `POST /auth/login` e `GET /auth/me`), anche come titolo degli elenchi Aziende e Contatti.
- **FR-96b** Destinatari del report giornaliero (lista di email). [v0.24] Chiave `DAILY_REPORT_RECIPIENTS`, separati da virgola, al massimo 20. [v0.26] Li usa il job del report di Manage 2.0, quando è attivato; il legacy continua ad avere i suoi nel codice.
- **FR-97** Gestione utenti: CRUD, ruolo, permessi granulari, cambio password con conferma.
  - [v0.22] Pagina `/users`, solo per gli amministratori (gli altri ricevono 403 dall'API e la pagina non si apre). Elenco con nome utente, email, ruolo e permessi; ricerca per nome utente o email, filtro per ruolo, ordinamento per nome utente, email e ruolo, 100 righe per pagina (25/50/100/200); ricerca, filtro e ordinamento persistono per utente nel browser come FR-12. Il proprio account è segnato con "tu".
  - [v0.22] Nome utente: obbligatorio, univoco senza distinzione maiuscole/minuscole (FR-DATA-02), solo lettere senza accenti, numeri e `. _ - @`, al massimo 50 caratteri (finisce nelle liste separate da virgola e in `notes.user` e `history.user`, VARCHAR(50)). Come nel legacy non si cambia più, perché aziende, promemoria, note e storico lo citano come testo. Un nuovo utente con il nome di uno eliminato ne eredita le assegnazioni. Email facoltativa, controllata solo se cambia.
  - [v0.22] Permessi: si impostano solo quelli di questo applicativo (READ_ALL, EDIT_ALL, EXPORT_CSV); gli altri bit di `perms`, ancora usati dal legacy, non si mostrano e restano come sono. Un amministratore ha tutti i permessi. `superadmin` si mostra ma non si assegna; togliere il ruolo di amministratore lo azzera, altrimenti l'utente potrebbe ancora eliminare (FR-AUTH-03).
  - [v0.22] Password: almeno 10 caratteri, scritta due volte; in modifica, vuota = invariata. Stesso formato del legacy (NFR-04), quindi vale in entrambi gli applicativi; la barra rovesciata è rifiutata perché il login del legacy la toglie. Cambiare la password chiude le sessioni aperte dell'utente in Manage 2.0, tranne quella di chi cambia la propria; le sessioni del legacy restano aperte fino alla loro scadenza.
  - [v0.22] Nessuno può eliminare sé stesso né togliersi il ruolo di amministratore: così resta sempre almeno un amministratore.
  - [v0.22] Eliminazione fisica dopo conferma (NFR-16). La conferma dice a quante aziende e a quanti promemoria aperti l'utente resta assegnato, e avvisa se alcuni di questi promemoria non hanno altri utenti attivi. Assegnazioni, note e storico conservano il nome (FR-DATA-07: utente rimosso).
  - [v0.22] API `GET|POST /api/v1/users`, `PUT|DELETE /api/v1/users/{id}`, `GET /api/v1/users/{id}/deletion-summary`. Errori: 409 `username_exists`, `cannot_demote_self`, `cannot_delete_self`; 422 `invalid_username`, `invalid_email`, `password_too_short`, `password_backslash`. Storico con `entityType = USER`: "Added user: <nome>", "Updated user: <nome>", "Changed password of user: <nome>", "Deleted user: <nome>"; compaiono anche nel report giornaliero.
- **FR-98** Tabelle di dominio: tipi azienda, forme giuridiche, referrer, tipi nota, tipi promemoria, prodotti preventivo (CRUD; nome univoco).
  - [v0.24] Tabelle gestite: `customerLegalStatus` (30 caratteri), `referrers` (100), `noteTypes` (50), `reminderTypes` (50), `proposalProducts` (codice 20, come `proposalItems.code`, e descrizione 250). I tipi azienda non sono modificabili: la tabella non esiste nel database e l'elenco è fisso. Nome univoco senza distinzione maiuscole/minuscole.
  - [v0.24] L'elenco dice quanti record usano ogni voce. **Una voce in uso non si può eliminare** (409 `in_use`), tranne i prodotti: i preventivi conservano una copia di codice e descrizione. Le altre si eliminano dopo conferma (NFR-16).
  - [v0.24] Rinominare una forma giuridica aggiorna anche le aziende che la usano, perché `customer.legalStatus` contiene il testo. Per le altre tabelle i record usano l'id; i preventivi già scritti non cambiano.
  - [v0.24] API `GET|POST /api/v1/settings/tables/{legal-statuses|referrers|note-types|reminder-types|products}`, `PUT|DELETE .../{id}`. Errori: 409 `name_exists`, `in_use`; 422 `name_required`, `too_long`, `invalid_characters`.

### 5.10 Report e audit
- **FR-100** Report giornaliero alle 19:00: per ogni utente, elenco delle azioni del giorno con riferimento leggibile all'entità; "NO ACTIVITIES TODAY" se vuoto; inviato a una lista di destinatari. Confermato v0.5. [TO-BE] destinatari configurabili nelle Impostazioni (oggi scritti nel codice); formato testo come oggi.
  - [v0.26] Oggetto `Activities daily report`, solo testo, in inglese: sezioni `User: <nome>` in ordine alfabetico, righe `<azione> on <tipo> <riferimento>` dalle 00:00 all'ora di invio. Riferimento: azienda; contatto e azienda; numero del preventivo e azienda; per note e promemoria il record a cui appartengono; se il record non c'è più, il numero. Sono inclusi gli utenti poi eliminati. Un messaggio per destinatario. Stesso server di posta e mittente dei promemoria.
- **FR-101** Consultazione dello storico per entità.
- **[RIMANDATO]** Dashboard/statistiche: fuori dalla prima versione, da aggiungere in seguito (v0.5).

### 5.11 Internazionalizzazione
- **FR-110** UI in italiano e inglese (oggi ~460 righe di traduzioni), lingua scelta al login.
- **FR-111** Formati data italiani; valuta EUR.

---

## 6. Integrazioni

> **[ESCLUSO v0.2]** Nessuna integrazione esterna nel perimetro. Restano solo SMTP/PEC (INT-06) e l'invito calendario .ics via mail (INT-07). La tabella sotto descrive l'esistente come riferimento.

| ID | Sistema | Direzione | Oggi | Requisito TO-BE |
|---|---|---|---|---|
| INT-01 | **VIES** (SOAP UE) | Uscita | Verifica P.IVA dalla scheda azienda | Mantenere, con timeout e gestione errori |
| INT-02 | **FattureInCloud** (API v1 legacy) | Uscita | Script manuale: sincronizza prodotti, crea/abbina clienti (per P.IVA), crea preventivi dal 2017; mappa centri di ricavo; mail all'amministrazione se cliente senza P.IVA | Migrare ad **API v2 OAuth**; job idempotente; [DA DECIDERE] se serve ancora |
| INT-03 | **KloudyMail** (REST) | Uscita | Crea liste, campi, iscritti | Mantenere come connettore "email marketing" astratto |
| INT-04 | **WordPress Contact Form 7 DB** | Entrata | Ogni ora legge direttamente il DB MySQL del sito (`submit_time > lastRun`, max 10 per run), crea azienda + referrer "prefisso + nome form" | [TO-BE] webhook HTTP firmato dal sito al CRM invece di accesso diretto al DB |
| INT-05 | **Web service SOAP** `WS/company.php` | Entrata | `addCompany`, `addLead` (username/password nel body + dati JSON + flag distinct) | Sostituire con API REST autenticata a token |
| INT-06 | **SMTP / PEC** | Uscita | Mail preventivi, fatture, promemoria, report | Coda di invio con retry e log |
| INT-07 | **Calendario** | Uscita | Invito .ics via mail | Mantenere; [DA DECIDERE] sincronizzazione Google Calendar |

---

## 7. Processi schedulati [AS-IS]
Un unico cron di sistema esegue `cron/cron.php` ogni minuto, che lancia:

| Job | Frequenza | Azione |
|---|---|---|
| sendReminder | ogni 5 min | Notifica promemoria nella finestra ±5 min da `dueDateTime - alert` |
| sendProspectiveReminder [ESCLUSO v0.2] | ogni 5 min | Notifica opportunità con `reminderDateTime` nella finestra ±5 min |
| sitesSync [ESCLUSO v0.2] | ogni ora al minuto 0 | Sync integrazioni CF7 |
| sendDailyReport | 19:00 | Report attività giornaliero |

- [AS-IS] La finestra ±5 min con esecuzione ogni 5 min può produrre **notifiche doppie o perse**.
- **[v0.25]** Il job dei promemoria gira ogni minuto (timer di sistema) e segna `reminders.notifiedAt` prima di inviare, così ogni notifica parte una sola volta (FR-63). Server di posta, mittente, abilitazione e data di attivazione vengono da variabili d'ambiente, non dalla tabella `settings`. Se il legacy è ancora attivo sullo stesso database, il suo job dei promemoria va spento per non avere doppi invii; il suo report giornaliero resta.
- **[v0.26]** Il job del report giornaliero è avviato dal timer di sistema **una sola volta al giorno, alle 19:00** (ora di Roma), e **non scrive nel database**: non registra l'invio, non fa nuovi tentativi e non recupera un orario saltato; avviato a mano invia di nuovo. Abilitazione e posta vengono da variabili d'ambiente, i destinatari dalle Impostazioni (FR-96b). Quando si attiva, il report del legacy va spento (MIG-04).

---

## 8. Requisiti non funzionali

| ID | Requisito |
|---|---|
| NFR-01 Sicurezza | Query solo parametrizzate (oggi quasi tutte le query concatenano input utente → **SQL injection** diffusa) |
| NFR-02 Sicurezza | Output HTML escapato (XSS); token CSRF su tutte le azioni di scrittura |
| NFR-03 Sicurezza | Nessun segreto nel codice: oggi sono **in chiaro nel repository** password DB, password PEC, API key KloudyMail, segreto reCAPTCHA e credenziali di test del WS → spostarli in variabili d'ambiente/secret manager e **ruotarli** |
| NFR-04 Sicurezza | [v0.6] Le password restano nel formato `PASSWORD()` di MySQL/MariaDB (la colonna è VARCHAR(50)): è un debito di sicurezza da chiudere appena si potrà aggiungere una colonna. Blocco dopo N tentativi; sessioni sicure (HttpOnly, Secure, SameSite) |
| NFR-05 Sicurezza | Upload: verifica tipo/dimensione, nomi file generati, storage fuori dalla webroot, download autorizzato (oggi PDF di fatture e vCard stanno in cartelle pubbliche) |
| NFR-06 Sicurezza | Rimuovere phpMyAdmin e `phpinfo.php` dal deploy |
| NFR-07 Privacy/GDPR | Gestione opt-out, export e cancellazione dei dati di un contatto, log degli accessi ai dati personali |
| NFR-08 Audit | Storico immutabile di chi ha fatto cosa e quando |
| NFR-09 Prestazioni | Liste < 1 s fino a 100k aziende; eliminare le query N+1 (oggi conteggi note/promemoria per ogni riga) |
| NFR-10 Affidabilità | Invii email e sync in coda asincrona con retry e dead-letter |
| NFR-11 Manutenibilità | Migrazioni DB versionate (oggi assenti per lo schema iniziale); test automatici; CI |
| NFR-12 Usabilità | UI responsive [v0.17]: usabile da 320 px di larghezza senza scorrimento orizzontale della pagina; dove le colonne non ci stanno le tabelle diventano schede (con un campo per ordinare l'elenco aziende), [v0.21.1] nessuna tabella scorre di lato, a qualunque larghezza: i testi lunghi vanno a capo, le finestre sul telefono si aprono dal basso con i pulsanti sempre visibili, sui touch screen pulsanti e campi sono alti almeno 40 px e i campi hanno testo da 16 px; le sezioni della scheda azienda, quando non stanno su una riga, diventano una griglia di pulsanti tutti visibili (tre per riga sul telefono); telefoni ed email dei contatti sono link (`tel:`, `mailto:`); filtri persistenti per utente; navigazione "indietro" coerente (oggi uno stack di pagine in sessione) |
| NFR-13 i18n | IT/EN, estendibile |
| NFR-14 Osservabilità | Log strutturati, monitoraggio dei job schedulati |
| NFR-15 Backup | Backup giornaliero del DB e dei file, con test di ripristino |
| NFR-16 Conferma delle eliminazioni | [v0.21] Ogni eliminazione di dati salvati, presente e futura, chiede conferma in una finestra prima di procedere: dice che cosa si elimina e che cosa sparisce insieme; il focus parte da "Annulla"; Esc e clic fuori annullano; durante l'operazione non si può confermare due volte; un errore si legge nella finestra, che resta aperta. Togliere una riga da un modulo non ancora salvato non è un'eliminazione: vale solo con il salvataggio |

---

## 9. Migrazione dei dati
**[v0.6] Nessuna migrazione dei dati nella prima versione.** Il nuovo applicativo lavora sul database attuale. [v0.25] C'è una sola migrazione di schema, la `0002`.
- **MIG-01** Lo schema attuale è la baseline Alembic `0001` (`backend/alembic/legacy_schema.sql`, solo struttura). Sul database di produzione si marca come applicata (`alembic stamp 0001`) senza eseguire nulla; Alembic aggiunge solo la sua tabella `alembic_version`. [v0.25] Dopo lo `stamp`, `alembic upgrade head` applica la `0002`, da eseguire prima di aggiornare il backend.
- **MIG-02** Le tabelle e le colonne fuori perimetro restano nel database intatte e non vengono lette né scritte dal nuovo applicativo.
- **MIG-03** Le password esistenti restano valide (stesso formato di hash, vedi NFR-04).
- **MIG-04** Durante la transizione vecchio e nuovo applicativo possono girare insieme; i job schedulati (promemoria, report) devono essere attivi in uno solo dei due. [v0.28] Transizione conclusa: il vecchio applicativo è disattivato, quindi i job girano solo in Manage 2.0.
- **MIG-05** I file esistenti (`invoices/`, `upload/`, logo) vanno resi accessibili al nuovo backend nello stesso percorso o copiati nel nuovo storage, mantenendo i nomi registrati nel database.
- **MIG-06** [v0.28] Lo schema non deve più restare quello del legacy. Ogni modifica si concorda nella SPEC e si fa solo con una migrazione Alembic, che conserva i dati esistenti; se ne elimina, va confermata esplicitamente dal product owner. [v0.25] `0002`: `reminders.notifiedAt DATETIME NULL`, senza riscrivere le righe esistenti.

---

## 10. Architettura e stack (deciso v0.4)
- **Frontend:** Angular (versione stabile corrente) con componenti standalone e signals; UI con **daisyUI** su Tailwind CSS. Dettagli in `frontend/CLAUDE.md`.
- **Backend:** **FastAPI** con API REST documentata in OpenAPI, **Pydantic** per gli schemi, **SQLAlchemy** 2.x come ORM, **Alembic** per le migrazioni. Dettagli in `backend/CLAUDE.md`.
- Job schedulati (notifiche promemoria, report giornaliero) eseguiti dal backend (vedi sez. 7). [v0.26] Lo stato persistito vale per i promemoria; il report giornaliero non ne ha.
- PDF dei preventivi generati lato backend da template HTML.
- File (allegati, PDF di preventivi e fatture, logo) salvati fuori dalla webroot e serviti solo tramite API autorizzata.
- Single-tenant, solo 313 Group.
- **Database: MariaDB 10.11**, lo stesso server di oggi (il dump è MariaDB, non MySQL). [v0.28] Tabelle del database attuale, modificabili secondo MIG-06; connessione in `utf8mb4` (le tabelle sono latin1/utf8mb3).

### 10.1 Stile visivo (v0.8)
I colori derivano dal logo di 313 Group (`crm-php/images/logo.png`, lo stesso pubblicato sul sito del CRM attuale): tre cerchi in blu, blu notte e azzurro su fondo bianco, scritta bianca.

| Ruolo (token daisyUI) | Colore | Testo sopra | Contrasto | Uso |
|---|---|---|---|---|
| `primary` | `#1F52A0` blu 313 (cerchio grande) | `#FFFFFF` | 7,6:1 | azioni principali, link, voce di menu attiva, ordinamento attivo |
| `secondary` | `#1A3167` blu notte (cerchio scuro) | `#FFFFFF` | 12,5:1 | barra laterale e intestazioni, azioni secondarie |
| `accent` | `#3CC0F0` azzurro (cerchio piccolo) | `#1A3167` | 6,0:1 | evidenziazioni puntuali: badge, contatori, focus. Mai testo azzurro su bianco (2,1:1) |
| `neutral` | `#1A2B4A` | `#FFFFFF` | 14,1:1 | elementi neutri scuri (tooltip, badge neutri) |
| `base-100` | `#FFFFFF` | `#1A2B4A` | 14,1:1 | sfondo di card, tabelle, moduli |
| `base-200` | `#EDF2FA` | `#1A2B4A` | 12,6:1 | sfondo dell'area di lavoro (grigio-azzurro) |
| `base-300` | `#D5E0F0` | `#1A2B4A` | 10,6:1 | bordi e separatori |
| `info` | `#0369A1` | `#FFFFFF` | 5,9:1 | messaggi informativi |
| `success` | `#1E7B45` | `#FFFFFF` | 5,3:1 | conferme, stati positivi (es. preventivo ordinato) |
| `warning` | `#F59E0B` | `#1A2B4A` | 6,6:1 | avvisi, promemoria in scadenza |
| `error` | `#C0262D` | `#FFFFFF` | 5,9:1 | errori, promemoria scaduti, azioni distruttive |

Regole:
- I colori esistono solo come token del tema daisyUI `manage` in `frontend/src/styles.css`; i componenti usano le classi daisyUI (`btn-primary`, `badge-accent`, `bg-base-200`…), mai valori esadecimali.
- Ogni coppia testo/sfondo rispetta WCAG AA (almeno 4,5:1 per il testo normale), come da tabella.
- Il blu `primary` è il colore dominante; `accent` si usa con parsimonia, solo per attirare l'attenzione.
- I colori di stato (`info`, `success`, `warning`, `error`) si usano solo per il loro significato, non come decorazione.
- Forme: angoli arrotondati (campi 0,5 rem, riquadri 1 rem), che richiamano i cerchi del logo.
- Composizione (v0.8, dopo il feedback "troppo bianco"): il blu deve dominare la cornice dell'app, il bianco resta per i contenuti.
  - Barra laterale con sfumatura verticale da `secondary` a `primary`, testo bianco; la voce attiva ha un velo bianco e una barretta `accent` a sinistra.
  - Barra superiore bianca semitrasparente con sfocatura; iniziale dell'utente in un cerchio `accent`.
  - Login su sfondo a sfumatura diagonale `secondary` → `primary` → `secondary`, con due cerchi sfocati (`accent` e `primary`) come nel logo; modulo in una card bianca, link rapidi in una card trasparente con testo bianco.
  - Tabelle: intestazione `secondary` con testo bianco e indicatore di ordinamento `accent`; prima colonna in `primary`; passaggio del mouse in `primary` al 5%.
  - Status come badge `info` tenue; contatori come badge pieni (`primary` preventivi, `accent` note, `warning` promemoria), in grigio attenuato quando sono zero.
  - [v0.12] Icone: un solo set di icone a contorno (tratti di Lucide, licenza ISC, incluse nel componente `app-icon`, senza librerie esterne), colorate con il testo che le circonda. Ogni entità ha sempre la stessa icona: aziende (edificio), contatti (persone), note (foglietto con righe), promemoria (campanella), preventivi e ordini (ricevuta con il simbolo dell'euro), allegati (graffetta). Compaiono nella barra laterale, nelle schede dell'azienda, sui contatori della lista aziende (al posto delle lettere P/N/R) e nelle intestazioni delle schede. Le icone sono decorative (`aria-hidden`): il testo o l'`aria-label` del controllo resta l'etichetta accessibile.
- Il logo compare nella pagina di login e in cima alla barra laterale, su fondo bianco o `base-100`.
- Per ora solo tema chiaro; un tema scuro, se servirà, userà gli stessi ruoli.

---

## 11. Criteri di accettazione (estratto per requisito)

**AC-05** (FR-05) [v0.23]
- *Given* l'utente "luca", senza permessi, collegato da computer e da telefono
- *When* dal telefono cambia la password scrivendo quella attuale *Then* resta collegato sul telefono, il computer torna al login e si entra solo con la nuova.
- *And* con la password attuale sbagliata non cambia nulla e l'errore compare sotto il campo.

**AC-AUTH-01** (FR-AUTH-01)
- *Given* un utente senza READ_ALL assegnato alle aziende A e B
- *When* apre la lista aziende
- *Then* vede solo A e B, e accedere all'URL di C restituisce 403.

**AC-AUTH-03** (FR-AUTH-03)
- *Given* "solo admin può eliminare" attivo e un utente non admin
- *When* tenta di eliminare un'azienda
- *Then* l'azione non è disponibile in UI e l'API risponde 403.

**AC-DATA-07** (FR-DATA-07)
- *Given* un'azienda assegnata ad "anna" e a "vecchio.utente", che non esiste più in `users`
- *When* la si apre e la si salva aggiungendo "luca"
- *Then* il campo mostra solo le chip "anna", "vecchio.utente (utente rimosso)" e poi "luca"; il menu offre solo gli utenti attivi non assegnati; il salvataggio mantiene "vecchio.utente"; aggiungere uno username che non esiste restituisce 422 `invalid_users`.

**AC-DATA-01** (FR-DATA-01)
- *Given* esiste "ACME Srl" con P.IVA 01234567890
- *When* si salva una nuova azienda con stessa ragione sociale **oppure** stessa P.IVA
- *Then* il salvataggio è rifiutato con messaggio "azienda già esistente".
- *And* una ragione sociale o una P.IVA vuota non viene considerata un duplicato.

**AC-12** (FR-12)
- *Given* un utente imposta filtri status = "Closing" e priorità = "High"
- *When* esce e ritorna sulla lista
- *Then* i filtri sono ancora applicati.

**AC-15** (FR-15) [ESCLUSO v0.2]
- *Given* paese "IT" e una P.IVA valida
- *When* si richiede la verifica VIES
- *Then* viene mostrato l'esito e, se valida, ragione sociale e indirizzo sono proposti per la compilazione; se VIES non risponde, compare un errore e il form non si blocca.

**AC-20** (FR-20) [ESCLUSO v0.4]
- *Given* un CSV con separatore ";" e intestazioni
- *When* l'utente mappa le colonne e conferma
- *Then* vengono create le aziende, ogni riga scartata ha il suo motivo nel report finale, e sono applicate le regole sui duplicati.

**AC-19** (FR-19, NFR-16) [v0.21]
- *Given* un amministratore e l'azienda "Acme" con un contatto, un ordine, e note, promemoria e allegati sull'azienda, sul contatto e sull'ordine
- *When* preme "Elimina azienda"
- *Then* compare una conferma con i conteggi e l'avviso sull'ordine; annullando non cambia nulla.
- *When* conferma *Then* spariscono l'azienda e tutti i record collegati, quelli delle altre aziende restano, e lo storico registra "Deleted customer: Acme".

**AC-80** (FR-80) [v0.31]
- *Given* un utente che può modificare "Acme" *When* carica un PDF *Then* l'elenco lo mostra con nome, dimensione, data e autore, il contatore aumenta e il file scaricato è identico.
- *When* carica un file vuoto, oltre 20 MB o di tipo non ammesso *Then* è rifiutato con il motivo e non resta nulla.
- *Given* un utente che vede "Acme" ma non la modifica *Then* scarica ma non carica; chi non la vede riceve 404, chi non è autenticato 401.

**AC-80b** (FR-80, NFR-16) [v0.31]
- *Given* un allegato *When* si preme il cestino e si annulla *Then* nulla cambia; *When* si conferma *Then* spariscono la voce e il file. Senza diritto di eliminazione il cestino non c'è e l'API risponde 403.

**AC-80c** (FR-80, FR-19) [v0.31]
- *Given* "Acme" con due allegati *When* si elimina l'azienda *Then* la conferma li conta e, dopo, non restano né righe né file.

**AC-21** (FR-21) [v0.32]
- *Given* più aziende filtrate di quante stanno in una pagina *When* si esporta *Then* il file le contiene tutte e sole, nell'ordine dell'elenco; senza visibilità su tutte, solo le proprie.

**AC-21b** (FR-21, FR-35) [v0.32]
- *Then* di partenza sono selezionati i campi dell'elenco; il file ha solo le colonne scelte; con email o cellulare del contatto c'è anche l'opt-out.

**AC-21c** (FR-21) [v0.32]
- *Then* accenti, separatori e a capo restano nella loro cella, un testo che inizia con "=" non è calcolato e in Excel il CAP conserva gli zeri iniziali.

**AC-21d** (FR-21) [v0.32]
- *Given* un utente senza EXPORT_CSV *Then* non vede "Esporta" e l'API risponde 403; ogni export riuscito è nello storico.

**AC-31** (FR-31) [v0.19]
- *Given* un amministratore e il contatto chiave "Mario Rossi" dell'azienda "Acme", con una nota e un promemoria
- *When* lo elimina dalla pagina Contatti e conferma
- *Then* spariscono il contatto, la nota e il promemoria, i dati del contatto chiave di "Acme" sono vuoti e un nuovo salvataggio di "Acme" non lo ricrea.
- *And* un utente non amministratore non vede il pulsante e l'API risponde 403.

**AC-32** (FR-32) [v0.27]
- *Given* un utente che vede il contatto "Ada Rossi" di "Acme" senza poterlo modificare
- *When* ne scarica la vCard
- *Then* ottiene un file .vcf con nome, azienda, email e telefoni compilati.
- *And* per un contatto che non vede l'API risponde 404.

**AC-97** (FR-97) [v0.22]
- *Given* un amministratore e l'utente "luca", assegnato a un'azienda e unico assegnato di un promemoria aperto
- *When* gli cambia la password *Then* le sessioni aperte di "luca" si chiudono e si entra solo con la nuova.
- *When* preme il cestino di "luca" *Then* la conferma riporta l'azienda, il promemoria e l'avviso che nessuno lo riceverà; annullando non cambia nulla.
- *When* conferma *Then* "luca" non può più entrare, e nell'azienda compare come utente rimosso.
- *And* l'amministratore non può eliminare sé stesso né togliersi il ruolo; un utente non amministratore riceve 403 da tutte le API degli utenti.

**AC-90** (FR-90, FR-91) [v0.24]
- *Given* una password SMTP salvata *When* l'amministratore cambia il server e lascia vuota la password *Then* la password resta e nessuna risposta dell'API la contiene.
- *And* un utente non amministratore riceve 403 da tutte le API delle impostazioni.

**AC-92** (FR-92) [v0.24]
- *Given* i testi scritti nel legacy *When* si modifica solo il corpo inglese *Then* gli altri testi restano identici nel database.

**AC-94** (FR-94) [v0.24]
- *When* si carica un logo *Then* i PDF di questo applicativo lo usano e la chiave `LOGO` del legacy non cambia; un file che non è un'immagine PNG o JPEG è rifiutato.

**AC-96** (FR-96) [v0.24]
- *When* l'amministratore scrive "Clienti" al posto di "Aziende" *Then* tutti gli utenti vedono "Clienti" nel menu.

**AC-98** (FR-98) [v0.24]
- *Given* un tipo di nota usato da una nota *Then* non c'è il cestino e l'API risponde 409; un tipo mai usato si elimina dopo conferma, e annullando non cambia nulla.
- *When* si rinomina una forma giuridica *Then* le aziende che la usano hanno il nuovo nome.

**AC-41** (FR-41)
- *Given* un preventivo in stato "proposal"
- *When* l'utente conferma il passaggio a "order"
- *Then* lo stato diventa "order", `orderDate` = oggi, viene scritto un evento di storico e il preventivo non è più modificabile.
- *And* da "order" l'unico passaggio possibile è "invoice", che imposta `invoiceDate`.

**AC-42** (FR-42)
- *Given* un preventivo in stato "invoice" senza numero fattura
- *Then* la lista mostra un avviso; *When* si carica il PDF con un numero *Then* il file è associato e lo storico registra "Invoice uploaded" e "Set invoice number".

**AC-44** (FR-44)
- *Given* una fattura caricata e un'azienda con PEC
- *When* si invia sia a email ordinaria sia a PEC
- *Then* partono due invii tramite i rispettivi SMTP, ciascuno con il proprio evento di storico; se un invio fallisce, l'esito riporta quale.

**AC-63b** (FR-63) [v0.25]
- *Given* un promemoria chiuso, uno con "nessun avviso" e uno già notificato
- *When* il job viene eseguito *Then* non parte nessuna email.
- *Given* la posta irraggiungibile al momento previsto *When* torna entro 24 ore *Then* ogni assegnato riceve una sola email.
- *When* si esegue la prova *Then* si vedono promemoria e destinatari, nessuna email parte e `notifiedAt` resta vuoto.

**AC-62/63** (FR-62, FR-63)
- *Given* un promemoria con scadenza 10:00 e preavviso 30 min assegnato a 2 utenti
- *When* viene salvato *Then* ciascun utente riceve un invito .ics 10:00–10:30 Europe/Rome con avviso 30 minuti prima
- *And* alle 9:30 (±1 min) ciascuno riceve **una sola** email di notifica.

**AC-62b** (FR-62) [v0.29]
- *Given* un invito già inviato *When* il promemoria si sposta *Then* arriva l'aggiornamento dello stesso evento; senza modifiche, o alla chiusura, non parte nulla.
- *When* si elimina il promemoria o la sua azienda, o si rimuove un assegnato *Then* l'interessato riceve l'annullamento dello stesso evento.
- *Given* la posta irraggiungibile *When* si salva *Then* il promemoria è salvato.

**AC-100** (FR-100)
- *Given* nella giornata l'utente "mario" ha aggiornato un'azienda e aggiunto una nota
- *When* alle 19:00 gira il report
- *Then* la mail contiene la sezione "User: mario" con le due righe leggibili (nome azienda); se nessuno ha fatto attività, il corpo è "NO ACTIVITIES TODAY".

**AC-INT-04** [ESCLUSO v0.2]
- *Given* un invio del form sul sito con azienda vuota e nome contatto valorizzato
- *When* il webhook arriva al CRM
- *Then* si crea un'azienda con ragione sociale = nome contatto e referrer "<prefisso> <nome form>" (creato se non esiste), e lo stesso invio ripetuto non crea duplicati.

**AC-NFR-01**
- *Given* l'input `' OR 1=1 --` in qualunque campo di ricerca
- *Then* la query restituisce zero risultati coerenti e non errori SQL (test automatico su tutti gli endpoint di ricerca).

**AC-NFR-03**
- *Then* una scansione dei segreti sul repository (es. gitleaks) non trova credenziali.

---

## 12. Punti aperti per il product owner
Tutti risolti.
- v0.2: sezioni del menu, integrazioni escluse, single-tenant.
- v0.3: campi = quelli visibili oggi, export CSV confermato, Media esclusa per ora.
- v0.4: import escluso, stack deciso, database MySQL 8.
- v0.5: report giornaliero confermato, dashboard rimandata, nessun controllo P.IVA, nessun campo obbligatorio.

Da riprendere in una fase successiva: dashboard, campi obbligatori, validazione P.IVA/CF, libreria Media.

Emersi dall'analisi del database (v0.6), per una versione successiva:
1. Hash delle password più robusto: serve una colonna più lunga in `users` (migrazione additiva).
2. Nei dati, `type`, `status` e `priority` delle aziende sono di fatto inutilizzati (tutte "other", vuoto, "Normal"): confermare se tenerli in interfaccia.
3. La tabella `settings` contiene chiavi spurie salvate per errore dal legacy (`PHPSESSID`, `_ga`, `__tawkuuid`, `resolution`, `companyTab`, `settingsTab`): il nuovo applicativo le ignora.
4. Password SMTP e PEC in chiaro in `settings`: da cifrare quando il legacy sarà spento (v0.24).
5. Campi multivalore in testo e FK mancanti: da normalizzare quando il legacy sarà spento.

---

## Appendice A — Mappa del codice attuale
| Cartella | Contenuto |
|---|---|
| `classes/` | Modelli e logica (Customer, Contact, Proposal, Reminder, Note, Prospective, User, Settings, History, Attachment, Media, Integration, FattureInCloud, KloudyMail, DBmanage) |
| `companies/` | list, edit (tab), import, export (CSV), export2km, ateco |
| `contacts/` | list (+vCard), edit, export con filtri salvati |
| `proposals/` | list, edit (generato/upload), print/pdf, mail, invoiceMail, actions (stati, fatture) |
| `prospectives/`, `reminders/`, `notes/`, `attachments/`, `media/`, `integrations/` | Liste globali + finestre modali di modifica |
| `companiesCategories/Industry/Products/Referrers/`, `proposalsProducts/` | CRUD tabelle di dominio |
| `settings/`, `users/` | Amministrazione |
| `cron/` | Scheduler e job |
| `WS/` | Web service SOAP |
| `DB/` | Mini-sistema di migrazioni (`schema_version`) |
| `i18n/` | gettext, locale it_IT |
| `config/` | Costanti di configurazione (contengono segreti, vedi NFR-03) |

## Appendice B — Schema del database esistente (v0.6)
Ricavato dal dump `20261219_dumpmanage.sql` (MariaDB 10.11.19), **solo struttura**. Righe indicative al 19/12/2026.

| Tabella | Uso nel nuovo applicativo | Righe | Note |
|---|---|---|---|
| `users` | Utenti, login, permessi | 18 | `password` VARCHAR(50) con hash `PASSWORD()`; `administrator`, `superadmin`, `perms` (bitmask) |
| `customer` | Aziende | ~7.400 | 69 colonne, molte NOT NULL senza default; `assignedUser` = username separati da virgola; `referrer` → `referrers.id` senza FK; latin1 |
| `contacts` | Contatti | ~7.200 | `idCustomer` 0 = nessuna azienda, senza FK; `keyContact`; utf8mb3 |
| `proposal` | Preventivi, ordini, fatture | ~980 | FK `idCustomer` → `customer` ON DELETE CASCADE; date con valori `0000-00-00` |
| `proposalItems` | Righe preventivo | ~1.100 | FK → `proposal` ON DELETE CASCADE; `amount`, `discount` FLOAT(10,2) |
| `proposalProducts` | Catalogo codici | 11 | |
| `notes`, `noteTypes` | Note | ~56.000 | polimorfica `entityType` (CUSTOMER/CONTACT/PROPOSAL) + `idEntity` |
| `reminders`, `reminderTypes` | Promemoria | ~42.000 | `users` = username separati da virgola; `alert` in minuti; `state` 0/1 |
| `attachments` | Allegati azienda | 1 | |
| `history` | Storico/audit | ~164.000 | |
| `settings` | Impostazioni | 51 | chiave/valore per categoria, senza chiave primaria (`name` unico) |
| `referrers`, `customerLegalStatus` | Tabelle di dominio | 3, 13 | |
| `Ateco`, `customerCategories`, `customerIndustries`, `customerProducts`, `customerActivities`, `customerReliability` | Non usate (campi nascosti, v0.3) | | restano intatte |
| `FattureInCloud_*`, `integrations`, `integrationsTypes` | Non usate (integrazioni escluse, v0.2) | | restano intatte |
| `schema_version` | Non usata (vecchio sistema di migrazioni) | 4 | |

Tabelle citate dal codice PHP ma **assenti** dal database: `customerTypes`, `exportQueries`, `prospective`, `prospectiveServices`, `prospectiveStatus`.

