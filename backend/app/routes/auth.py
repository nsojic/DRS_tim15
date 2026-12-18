import re
from datetime import date, datetime, timezone
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    jwt_required,
)
from app.extensions import db
from app.models.user import User
from app.services.redis_auth import (
    blacklist_token,
    get_lockout_ttl,
    register_failed_login,
    reset_failed_logins,
)
from app.utils.auth_decorators import get_current_user

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

# Jednostavna provera oblika email adrese (validacija na serveru)
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

REQUIRED_REGISTER_FIELDS = (
    "first_name",
    "last_name",
    "email",
    "password",
    "birth_date",
    "gender",
    "country",
    "street",
    "house_number",
)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    # 1. Provera da li su sva obavezna polja popunjena
    missing = [field for field in REQUIRED_REGISTER_FIELDS if not str(data.get(field, "")).strip()]
    if missing:
        return jsonify({"error": "Sva obavezna polja moraju biti popunjena.", "missing": missing}), 400

    email = data["email"].strip().lower()
    password = str(data["password"])

    if not EMAIL_REGEX.match(email):
        return jsonify({"error": "Email adresa nije validna."}), 400

    if len(password) < 6:
        return jsonify({"error": "Lozinka mora imati najmanje 6 karaktera."}), 400

    # 2. Provera datuma rođenja (očekuje format YYYY-MM-DD)
    try:
        birth_date = date.fromisoformat(str(data["birth_date"]).strip())
    except ValueError:
        return jsonify({"error": "Datum rođenja mora biti u formatu YYYY-MM-DD."}), 400

    if birth_date >= date.today():
        return jsonify({"error": "Datum rođenja mora biti u prošlosti."}), 400

    # 3. Provera da email već nije zauzet
    if User.query.filter_by(email=email).first() is not None:
        return jsonify({"error": "Korisnik sa ovim email-om već postoji."}), 409

    # 4. Kreiranje korisnika (početna uloga je UVEK "planinar")
    user = User(
        first_name=data["first_name"].strip(),
        last_name=data["last_name"].strip(),
        email=email,
        birth_date=birth_date,
        gender=data["gender"].strip(),
        country=data["country"].strip(),
        street=data["street"].strip(),
        house_number=data["house_number"].strip(),
        role="planinar",
    )
    user.set_password(password)

    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "Registracija uspešna.", "user": user.to_dict()}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email i lozinka su obavezni."}), 400

    # 1. Prvo proveravamo u Redis-u da li je nalog privremeno blokiran
    retry_after = get_lockout_ttl(email)
    if retry_after > 0:
        return jsonify({
            "error": f"Nalog je privremeno blokiran zbog previše neuspešnih pokušaja. Pokušajte za {retry_after} sekundi.",
            "retry_after": retry_after,
        }), 429

    # 2. Provera korisnika i lozinke (isti odgovor i za pogrešan email i za lozinku)
    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        result = register_failed_login(email)
        if result["blocked"]:
            return jsonify({
                "error": f"Tri neuspešna pokušaja. Pristup je blokiran na {result['retry_after']} sekundi.",
                "retry_after": result["retry_after"],
            }), 429

        return jsonify({
            "error": "Pogrešan email ili lozinka.",
            "remaining_attempts": result["remaining_attempts"],
        }), 401

    # 3. Uspešna prijava: brišemo brojač neuspešnih pokušaja i pravimo JWT token
    reset_failed_logins(email)

    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={"role": user.role},
    )

    return jsonify({
        "access_token": access_token,
        "user": user.to_dict(),
    }), 200


@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    # Uzimamo jedinstveni ID tokena (jti) i vreme isteka (exp)
    jwt_data = get_jwt()
    jti = jwt_data["jti"]
    exp_timestamp = jwt_data["exp"]

    # Računamo koliko sekundi je još ostalo do isteka tokena
    now_timestamp = datetime.now(timezone.utc).timestamp()
    remaining_seconds = int(exp_timestamp - now_timestamp)

    # Upisujemo token na crnu listu u Redis-u dok sam ne istekne
    blacklist_token(jti, remaining_seconds)

    return jsonify({"message": "Uspešno ste se odjavili."}), 200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user = get_current_user()
    if user is None:
        return jsonify({"error": "Korisnički nalog nije pronađen."}), 401
    return jsonify({"user": user.to_dict()}), 200