# PUT /api/users/me — izmena svih podataka profila (sa validacijom email-a, datuma i lozinke)

# POST /api/users/me/avatar — upload profilne slike (proverava dozvoljene ekstenzije i daje slici jedinstveno ime)

# POST /api/users/me/author-request — planinar šalje zahtev administratoru da postane autor

 #GET /api/users/me/author-request — pregled poslednjeg zahteva (da korisnik vidi status i eventualni razlog odbijanja)
import os
import re
import uuid
from datetime import date
from pathlib import Path
from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import jwt_required
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models.author_request import AuthorRequest
from app.models.user import User
from app.sockets import notify_admins_new_author_request
from app.utils.auth_decorators import get_current_user

users_bp = Blueprint("users", __name__, url_prefix="/api/users")

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

EDITABLE_TEXT_FIELDS = (
    "first_name",
    "last_name",
    "gender",
    "country",
    "street",
    "house_number",
)


def _allowed_image(filename: str) -> bool:
    """Proverava da li fajl ima dozvoljenu ekstenziju za profilnu sliku."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_IMAGE_EXTENSIONS


@users_bp.route("/me", methods=["PUT"])
@jwt_required()
def update_profile():
    user = get_current_user()
    if user is None:
        return jsonify({"error": "Korisnički nalog nije pronađen."}), 401

    data = request.get_json(silent=True) or {}

    # 1. Izmena osnovnih tekstualnih polja (ako su poslata)
    for field in EDITABLE_TEXT_FIELDS:
        if field in data:
            value = str(data[field]).strip()
            if not value:
                return jsonify({"error": f"Polje '{field}' ne sme biti prazno."}), 400
            setattr(user, field, value)

    # 2. Izmena email adrese (uz proveru formata i jedinstvenosti)
    if "email" in data:
        new_email = str(data["email"]).strip().lower()
        if not EMAIL_REGEX.match(new_email):
            return jsonify({"error": "Email adresa nije validna."}), 400
        if new_email != user.email:
            existing = User.query.filter_by(email=new_email).first()
            if existing is not None:
                return jsonify({"error": "Ovaj email je već zauzet."}), 409
            user.email = new_email

    # 3. Izmena datuma rođenja
    if "birth_date" in data:
        try:
            birth_date = date.fromisoformat(str(data["birth_date"]).strip())
        except ValueError:
            return jsonify({"error": "Datum rođenja mora biti u formatu YYYY-MM-DD."}), 400
        if birth_date >= date.today():
            return jsonify({"error": "Datum rođenja mora biti u prošlosti."}), 400
        user.birth_date = birth_date

    # 4. Opciona promena lozinke
    if data.get("password"):
        new_password = str(data["password"])
        if len(new_password) < 6:
            return jsonify({"error": "Nova lozinka mora imati najmanje 6 karaktera."}), 400
        user.set_password(new_password)

    db.session.commit()
    return jsonify({"message": "Profil je uspešno ažuriran.", "user": user.to_dict()}), 200


@users_bp.route("/me/avatar", methods=["POST"])
@jwt_required()
def upload_avatar():
    user = get_current_user()
    if user is None:
        return jsonify({"error": "Korisnički nalog nije pronađen."}), 401

    if "image" not in request.files:
        return jsonify({"error": "Slika nije poslata (očekivano polje: 'image')."}), 400

    file = request.files["image"]
    if not file.filename:
        return jsonify({"error": "Nije izabran fajl."}), 400

    if not _allowed_image(file.filename):
        return jsonify({"error": "Dozvoljeni formati slika su: png, jpg, jpeg, webp."}), 400

    # Čistimo naziv fajla i dodajemo UUID da se dva korisnika nikad ne sudare po imenu slike
    original_name = secure_filename(file.filename)
    ext = original_name.rsplit(".", 1)[1].lower()
    unique_name = f"avatar_{user.id}_{uuid.uuid4().hex}.{ext}"

    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    os.makedirs(upload_dir, exist_ok=True)
    file.save(upload_dir / unique_name)

    user.profile_image = f"/uploads/{unique_name}"
    db.session.commit()

    return jsonify({
        "message": "Profilna slika je uspešno sačuvana.",
        "profile_image": user.profile_image,
        "user": user.to_dict(),
    }), 200


@users_bp.route("/me/author-request", methods=["POST"])
@jwt_required()
def create_author_request():
    user = get_current_user()
    if user is None:
        return jsonify({"error": "Korisnički nalog nije pronađen."}), 401

    if user.role != "planinar":
        return jsonify({"error": "Samo korisnici sa ulogom 'planinar' mogu poslati zahtev za autora."}), 400

    # Sprečavamo slanje duplih zahteva dok je jedan već na čekanju
    pending = AuthorRequest.query.filter_by(user_id=user.id, status="pending").first()
    if pending is not None:
        return jsonify({"error": "Već imate zahtev koji čeka odluku administratora."}), 409

    author_request = AuthorRequest(user_id=user.id, status="pending")
    db.session.add(author_request)
    db.session.commit()

    # Novi zahtev se odmah pojavljuje svim povezanim administratorima (WebSocket)
    notify_admins_new_author_request(author_request.to_dict())

    return jsonify({
        "message": "Zahtev za ulogu autora je uspešno poslat.",
        "request": author_request.to_dict(),
    }), 201


@users_bp.route("/me/author-request", methods=["GET"])
@jwt_required()
def get_my_author_request():
    user = get_current_user()
    if user is None:
        return jsonify({"error": "Korisnički nalog nije pronađen."}), 401

    latest = (
        AuthorRequest.query
        .filter_by(user_id=user.id)
        .order_by(AuthorRequest.created_at.desc())
        .first()
    )
    return jsonify({"request": latest.to_dict() if latest else None}), 200