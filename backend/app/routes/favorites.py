# Omiljene staze
# GET    /api/favorites                 — lista omiljenih staza prijavljenog korisnika
# GET    /api/trails/<id>/favorite      — da li je staza u omiljenima (za dugme na stranici staze)
# POST   /api/trails/<id>/favorite      — dodavanje staze u omiljene
# DELETE /api/trails/<id>/favorite      — uklanjanje staze iz omiljenih

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models.favorite import Favorite
from app.models.trail import Trail
from app.utils.auth_decorators import get_current_user

favorites_bp = Blueprint("favorites", __name__, url_prefix="/api")


def _current_user_or_error():
    """Vraća (korisnik, None) ili (None, JSON greška) ako nalog više ne postoji."""
    user = get_current_user()
    if user is None:
        return None, (jsonify({"error": "Korisnički nalog nije pronađen."}), 401)
    return user, None


def _find_trail(trail_id):
    """Vraća stazu ili None ako ne postoji."""
    return db.session.get(Trail, trail_id)


@favorites_bp.route("/favorites", methods=["GET"])
@jwt_required()
def list_favorites():
    user, error = _current_user_or_error()
    if error:
        return error

    favorites = (
        Favorite.query
        .filter_by(user_id=user.id)
        .order_by(Favorite.created_at.desc())
        .all()
    )
    trails = [f.trail.to_dict() for f in favorites if f.trail is not None]
    return jsonify({"trails": trails}), 200


@favorites_bp.route("/trails/<int:trail_id>/favorite", methods=["GET"])
@jwt_required()
def favorite_status(trail_id):
    user, error = _current_user_or_error()
    if error:
        return error

    if _find_trail(trail_id) is None:
        return jsonify({"error": "Staza nije pronađena."}), 404

    exists = Favorite.query.filter_by(user_id=user.id, trail_id=trail_id).first() is not None
    return jsonify({"is_favorite": exists}), 200


@favorites_bp.route("/trails/<int:trail_id>/favorite", methods=["POST"])
@jwt_required()
def add_favorite(trail_id):
    user, error = _current_user_or_error()
    if error:
        return error

    if _find_trail(trail_id) is None:
        return jsonify({"error": "Staza nije pronađena."}), 404

    # Ako je staza već u omiljenima, ne pravimo duplikat
    existing = Favorite.query.filter_by(user_id=user.id, trail_id=trail_id).first()
    if existing is not None:
        return jsonify({"message": "Staza je već u omiljenima.", "is_favorite": True}), 200

    db.session.add(Favorite(user_id=user.id, trail_id=trail_id))
    db.session.commit()
    return jsonify({"message": "Staza je dodata u omiljene.", "is_favorite": True}), 201


@favorites_bp.route("/trails/<int:trail_id>/favorite", methods=["DELETE"])
@jwt_required()
def remove_favorite(trail_id):
    user, error = _current_user_or_error()
    if error:
        return error

    if _find_trail(trail_id) is None:
        return jsonify({"error": "Staza nije pronađena."}), 404

    favorite = Favorite.query.filter_by(user_id=user.id, trail_id=trail_id).first()
    if favorite is not None:
        db.session.delete(favorite)
        db.session.commit()

    return jsonify({"message": "Staza je uklonjena iz omiljenih.", "is_favorite": False}), 200