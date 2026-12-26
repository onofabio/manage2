import hashlib
import hmac
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings

_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Legacy MySQL/MariaDB PASSWORD() format: '*' + upper(hex(SHA1(SHA1(password)))).

    SPEC v0.6 keeps the legacy `users` table (password VARCHAR(50)) so that the old and the
    new application can share the database: a stronger hash (Argon2) does not fit the column.
    This is a known security debt, tracked in SPEC section 12.
    """
    digest = hashlib.sha1(hashlib.sha1(password.encode("utf-8")).digest()).hexdigest()
    return "*" + digest.upper()


def verify_password(password: str, hashed: str) -> bool:
    return hmac.compare_digest(hash_password(password), hashed.upper())


def _password_mark(password_hash: str) -> str:
    """Ties a session to the password it was opened with, without revealing the hash."""
    key = get_settings().secret_key.encode()
    return hmac.new(key, password_hash.encode(), hashlib.sha256).hexdigest()[:32]


def create_access_token(user_id: int, locale: str, password_hash: str) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "locale": locale,
        "pwd": _password_mark(password_hash),
        "exp": expire,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=_ALGORITHM)


def decode_access_token(token: str) -> tuple[int, str, str] | None:
    """Return (user id, locale, password mark), or None if the token is invalid or expired.

    The locale lives in the session because the legacy `users` table has no locale column.
    """
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[_ALGORITHM])
        return int(payload["sub"]), str(payload.get("locale", "it")), str(payload["pwd"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


def session_matches_password(mark: str, password_hash: str) -> bool:
    """FR-97: false when the password changed after the session was opened."""
    return hmac.compare_digest(mark, _password_mark(password_hash))
