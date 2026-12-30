# Quickstart: verificare l'export vCard

Contratto: [contracts/contact-vcard.md](contracts/contact-vcard.md).

## Test automatici

Backend, da `backend/`: `uv run pytest`, `ruff check .`, `ruff format --check .`, `mypy app`.
Frontend, da `frontend/`: `npm test`, `npm run lint`, `npm run build`. Il database di test deve
essere acceso.

## Prova a mano

1. Compila un contatto con accenti, una virgola nel ruolo e una nota su due righe.
2. Scaricalo dalla pagina Contatti e dalla scheda dell'azienda: i due file sono uguali.
3. Importalo in Contatti di Apple e in Google Contatti: ogni dato è nel campo giusto.
4. Con un utente senza diritti di modifica il pulsante c'è; con un utente che non vede il
   contatto, l'indirizzo dà 404.
5. Su uno schermo di 320 px il pulsante è raggiungibile senza scorrimento laterale.
