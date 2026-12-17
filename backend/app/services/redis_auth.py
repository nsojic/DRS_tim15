from flask import current_app
from app.extensions import get_redis


def _client():
    """Uzima Redis klijent iz Flask aplikacije (lako za zamenu lažnim Redis-om u testovima)."""
    return current_app.extensions.get("redis") or get_redis()


def _normalize_email(email: str) -> str:
    """Normalizuje email (mala slova, bez razmaka) da 'A@b.com' i 'a@b.com' dele isti ključ."""
    return email.strip().lower()


def _attempts_key(email: str) -> str:
    return f"auth:login_attempts:{_normalize_email(email)}"


def _blocked_key(email: str) -> str:
    return f"auth:login_blocked:{_normalize_email(email)}"


def _blacklist_key(jti: str) -> str:
    return f"auth:jwt_blacklist:{jti}"


def get_lockout_ttl(email: str) -> int:
    """
    Proverava da li je nalog trenutno blokiran.
    Vraća preostale sekunde blokade (> 0) ili 0 ako nalog nije blokiran.
    """
    ttl = _client().ttl(_blocked_key(email))
    # Redis vraća -2 kad ključ ne postoji i -1 kad nema TTL
    return ttl if ttl and ttl > 0 else 0


def register_failed_login(email: str) -> dict:
    """
    Beleži jedan neuspešan pokušaj prijave.
    Ako korisnik dostigne MAX_LOGIN_ATTEMPTS (3), blokira mu prijavu na LOGIN_LOCKOUT_SECONDS (45s).
    """
    r = _client()
    max_attempts = current_app.config["MAX_LOGIN_ATTEMPTS"]
    lockout_seconds = current_app.config["LOGIN_LOCKOUT_SECONDS"]

    attempts_key = _attempts_key(email)
    # INCR atomično povećava brojač za 1 (čak i kad stignu dva zahteva u isto vreme)
    attempts = r.incr(attempts_key)

    # Na prvom neuspešnom pokušaju postavljamo TTL na brojač da ne ostane zauvek u RAM-u
    if attempts == 1:
        r.expire(attempts_key, lockout_seconds)

    if attempts >= max_attempts:
        # Postavlja blokadu sa automatskim istekom (TTL = 45s za testiranje na odbrani)
        r.setex(_blocked_key(email), lockout_seconds, "1")
        # Resetuje brojač pokušaja kad je blokada aktivirana
        r.delete(attempts_key)
        return {
            "blocked": True,
            "attempts": attempts,
            "retry_after": lockout_seconds,
        }

    return {
        "blocked": False,
        "attempts": attempts,
        "remaining_attempts": max_attempts - attempts,
    }


def reset_failed_logins(email: str) -> None:
    """Briše brojač neuspešnih pokušaja kada se korisnik uspešno prijavi."""
    _client().delete(_attempts_key(email))


def blacklist_token(jti: str, expires_in_seconds: int) -> None:
    """
    Stavlja JWT token na crnu listu u Redis-u do njegovog isteka.
    jti = jedinstveni ID svakog JWT tokena.
    """
    ttl = max(int(expires_in_seconds), 1)
    _client().setex(_blacklist_key(jti), ttl, "revoked")


def is_token_blacklisted(jti: str) -> bool:
    """Vraća True ako je token odjavljen (nalazi se na crnoj listi u Redis-u)."""
    return bool(_client().exists(_blacklist_key(jti)))