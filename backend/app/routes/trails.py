import json
import math
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import jwt_required
from werkzeug.utils import secure_filename
from sqlalchemy import inspect, text

from app.extensions import db
from app.models.trail import Trail, TrailRating
from app.models.user import User
from app.utils.auth_decorators import get_current_user, roles_required

trails_bp = Blueprint("trails", __name__, url_prefix="/api")


def payload():
    if request.is_json:
        data = request.get_json(silent=True)
        return data if isinstance(data, dict) else {}
    return request.form.to_dict()


def save_image():
    file = request.files.get("image")
    if not file or not file.filename:
        return None
    name = secure_filename(file.filename)
    extension = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if extension not in {"jpg", "jpeg", "png", "webp"}:
        raise ValueError("Slika mora biti JPG, PNG ili WEBP.")
    filename = f"trail_{uuid.uuid4().hex}.{extension}"
    folder = Path(current_app.config["UPLOAD_FOLDER"])
    folder.mkdir(parents=True, exist_ok=True)
    file.save(folder / filename)
    return f"/uploads/{filename}"


def validated_trail(data):
    result = {}
    for field, limit in (("name", 200), ("massif", 120), ("trail_type", 60),
                         ("season", 100), ("time_of_day", 100), ("difficulty", 30),
                         ("equipment", 10000), ("route_description", 30000)):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
            raise ValueError(f"Polje {field} je obavezno (najviše {limit} znakova).")
        result[field] = value.strip()
    if result["difficulty"] not in {"laka", "srednja", "zahtevna"}:
        raise ValueError("Težina mora biti laka, srednja ili zahtevna.")
    for field, low, high, integer in (
        ("length_km", 0.001, 100000, False), ("elevation_gain_m", 0, 100000, True),
        ("summit_elevation_m", 0, 10000, True), ("latitude", -90, 90, False),
        ("longitude", -180, 180, False), ("duration_minutes", 1, 100000, True),
        ("group_size", 1, 10000, True),
    ):
        try:
            value = float(data[field])
            if not math.isfinite(value) or not low <= value <= high or (integer and not value.is_integer()):
                raise ValueError()
        except (KeyError, TypeError, ValueError, OverflowError):
            raise ValueError(f"Neispravna vrednost za {field}.") from None
        result[field] = int(value) if integer else value
    tags = data.get("tags", [])
    if isinstance(tags, str):
        try:
            tags = json.loads(tags)
        except ValueError:
            raise ValueError("Oznake moraju biti JSON lista.") from None
    if not isinstance(tags, list) or any(not isinstance(tag, str) or len(tag) > 100 for tag in tags):
        raise ValueError("Oznake moraju biti lista tekstova.")
    result["tags"] = tags
    return result


@trails_bp.get("/trails")
def list_trails():
    query = Trail.query
    search = request.args.get("q", "").strip()
    if search:
        query = query.filter(db.or_(Trail.name.contains(search, autoescape=True),
                                    Trail.massif.contains(search, autoescape=True)))
    return jsonify({"trails": [t.to_dict() for t in query.order_by(Trail.id.desc()).all()]})




@trails_bp.get("/trails/<int:trail_id>")
def trail_detail(trail_id):
    trail = db.get_or_404(Trail, trail_id)
    return jsonify({"trail": trail.to_dict(detail=True)})


@trails_bp.post("/trails")
@roles_required("autor")
def create_trail():
    user = get_current_user()
    try:
        values = validated_trail(payload())
        image = save_image()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    trail = Trail(author_id=user.id, image=image, **values)
    db.session.add(trail)
    db.session.commit()
    return jsonify({"trail": trail.to_dict(detail=True)}), 201


@trails_bp.route("/trails/<int:trail_id>", methods=["PUT", "DELETE"])
@roles_required("autor")
def change_trail(trail_id):
    trail = db.get_or_404(Trail, trail_id)
    if trail.author_id != get_current_user().id:
        return jsonify({"error": "Samo autor može menjati svoju stazu."}), 403
    if request.method == "DELETE":
        db.session.delete(trail)
        db.session.commit()
        return jsonify({"message": "Staza je obrisana."})
    try:
        values = validated_trail(payload())
        image = save_image()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    for key, value in values.items():
        setattr(trail, key, value)
    if image:
        trail.image = image
    db.session.commit()
    return jsonify({"trail": trail.to_dict(detail=True)})


@trails_bp.post("/trails/<int:trail_id>/rating")
@jwt_required()
def rate_trail(trail_id):
    trail = db.get_or_404(Trail, trail_id)
    value = payload().get("value")
    if type(value) is not int or not 1 <= value <= 5:
        return jsonify({"error": "Ocena mora biti ceo broj od 1 do 5."}), 400
    user = get_current_user()
    rating = TrailRating.query.filter_by(trail_id=trail.id, user_id=user.id).first()
    if rating:
        rating.value = value
    else:
        db.session.add(TrailRating(trail_id=trail.id, user_id=user.id, value=value))
    db.session.commit()
    db.session.expire(trail, ["ratings"])
    return jsonify({"trail": trail.to_dict(detail=True)})








