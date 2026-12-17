from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from app.extensions import db
from app.models.user import User


def get_current_user():
    """Vraća trenutno prijavljenog korisnika iz baze na osnovu JWT tokena (ili None)."""
    identity = get_jwt_identity()
    if identity is None:
        return None
    try:
        user_id = int(identity)
    except (TypeError, ValueError):
        return None
    return db.session.get(User, user_id)


def roles_required(*allowed_roles):
    """
    Dekorator koji štiti rutu:
    1. Proverava da je poslat važeći (i neodjavljen) JWT token -> inače 401.
    2. Proverava da korisnik još postoji u bazi -> inače 401.
    3. Proverava da korisnik ima jednu od dozvoljenih uloga -> inače 403.

    Primer korišćenja:
        @roles_required("admin")
        @roles_required("autor", "admin")
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            # Proverava JWT token (i automatski pokreće proveru crne liste u Redis-u)
            verify_jwt_in_request()

            user = get_current_user()
            if user is None:
                return jsonify({"error": "Korisnički nalog nije pronađen."}), 401

            if user.role not in allowed_roles:
                return jsonify({"error": "Nemate dozvolu za ovu akciju."}), 403

            return fn(*args, **kwargs)

        return wrapper

    return decorator