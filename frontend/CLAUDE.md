# CLAUDE.md — Frontend

Leggi prima `../CLAUDE.md` e `../SPEC.md`.

## Stack
- **Angular**, versione stabile corrente, con Angular CLI
- **daisyUI** (v5) su **Tailwind CSS** (v4) come unica libreria grafica
- TypeScript in modalità `strict`
- **@ngx-translate/core** per le traduzioni a runtime (lingua scelta al login): file in `public/i18n/it.json` e `en.json`, chiavi annidate per area (`nav.*`, `auth.*`, `common.*`, una per feature)
- Test con Vitest (runner predefinito del CLI); lint con `angular-eslint`; format con Prettier

## Struttura
```
frontend/
├── src/app/
│   ├── core/              # auth, interceptor HTTP, guard, servizio permessi, layout (sidebar, navbar)
│   ├── shared/            # componenti riusabili (tabella paginata, filtri, dialog di conferma, form field), pipe, util
│   ├── api/               # client e modelli TypeScript dell'API (generati dall'OpenAPI del backend)
│   └── features/
│       ├── companies/     # lista, scheda a tab, export
│       ├── contacts/
│       ├── proposals/
│       ├── settings/
│       └── users/
public/i18n/                # traduzioni it / en (ngx-translate)
```
Ogni feature ha le sue route caricate in lazy (`loadChildren` / `loadComponent`).

## Regole Angular
- Solo **componenti standalone**, niente NgModule.
- **Signals** per lo stato (`signal`, `computed`, `input()`, `output()`, `model()`); RxJS solo per i flussi HTTP e gli eventi.
- **Nuovo control flow** nei template (`@if`, `@for` con `track`, `@switch`), non `*ngIf` / `*ngFor`.
- `inject()` al posto dell'iniezione nel costruttore.
- `ChangeDetectionStrategy.OnPush` su tutti i componenti.
- **Form reattivi tipizzati** per tutti i form; la validazione rispecchia quella del backend.
- Chiamate HTTP solo tramite servizi in `api/` o nei servizi della feature, mai dai componenti direttamente con URL scritti a mano.
- Un interceptor gestisce credenziali/CSRF e gli errori 401 (redirect al login) e 403.
- Guard di route e direttive per nascondere ciò che l'utente non può fare. Resta solo un aiuto visivo: è il backend a decidere.

## Regole UI (daisyUI)
- Usa i **componenti daisyUI** (`btn`, `card`, `table`, `modal`, `tabs`, `drawer`, `navbar`, `menu`, `input`, `select`, `badge`, `alert`, `toast`…) e le utility Tailwind. Non aggiungere altre librerie di componenti (Angular Material, PrimeNG, Bootstrap…).
- Un tema daisyUI personalizzato (`manage`) con i colori di 313 Group (palette in SPEC §10.1), definito una sola volta in `src/styles.css`. Niente colori scritti a mano nei componenti: usa i token (`primary`, `secondary`, `accent`, `base-*`, stati). Niente testo `accent` su sfondo chiaro.
- Layout: `drawer` con sidebar (Aziende, Contatti; Impostazioni e Utenti solo per gli admin). Note e Promemoria non hanno voci di menu né pagine proprie: stanno in `companies/` (SPEC v0.18). Nemmeno i Preventivi hanno una voce di menu (SPEC v0.30).
- Liste: tabella paginata (100 righe), colonne ordinabili, filtri che restano salvati per utente (FR-12).
- Scheda azienda: `tabs` (classe `section-tabs`: griglia di pulsanti quando lo spazio non basta) con Dati generali, Contatti, Note, Promemoria, Preventivi e ordini, Allegati (FR-14).
- Le azioni irreversibili chiedono sempre conferma. Per **ogni eliminazione** usa `app-delete-dialog` (`shared/delete-dialog`, NFR-16): il cestino apre la finestra, l'API si chiama solo su `(confirmed)`. Non scrivere altre finestre di eliminazione e non usare `window.confirm`. Il pulsante si mostra solo con `can_delete`. Il cambio di stato del preventivo ha la sua finestra (`modal`).
- Responsive e accessibile: label sui campi, focus visibile, contrasto adeguato.
- Mobile (NFR-12): ogni schermata deve funzionare da 320 px. Le regole comuni sono in `src/styles.css`: ogni tabella va in un contenitore `cards-box` con classe `table-cards` e `data-label` sulle celle, così diventa un elenco di schede quando lo spazio non basta; `cards-skip` nasconde le celle vuote. Con molte colonne o testi lunghi aggiungi `table-fit` alla tabella e una larghezza alle intestazioni: la tabella non supera mai il contenitore (niente scorrimento laterale). Finestre (`modal`) e dimensioni touch sono già gestite lì, senza classi aggiuntive.
- Testi dell'interfaccia sempre tradotti (it default, en); date nel formato `DD/MM/YYYY`, importi in EUR.

## Comandi
```bash
npm install
npm start          # ng serve, con proxy verso il backend su /api
npm test           # vitest, esecuzione singola
npm run lint
npm run build
```
