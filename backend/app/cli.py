"""Command line utilities. Example: uv run python -m app.cli create-admin admin admin@example.com"""

import getpass
import sys

from app.core.db import get_session_factory
from app.core.security import hash_password
from app.models.user import User
from app.repositories import users as users_repo


def create_admin(username: str, email: str) -> None:
    password = getpass.getpass("Password: ")
    if len(password) < 10:
        sys.exit("La password deve avere almeno 10 caratteri.")
    with get_session_factory()() as db:
        if users_repo.get_by_username(db, username):
            sys.exit(f"L'utente {username} esiste già.")
        db.add(
            User(
                username=username,
                email=email,
                password=hash_password(password),
                administrator=1,
                superadmin=1,
                perms=0,
            )
        )
        db.commit()
    print(f"Amministratore {username} creato.")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "create-admin":
        create_admin(sys.argv[2], sys.argv[3])
    else:
        sys.exit("Uso: python -m app.cli create-admin <username> <email>")
