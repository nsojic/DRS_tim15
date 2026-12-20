from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models.author_request import AuthorRequest
from app.models.user import User
from app.services.email_queue import notify_author_request_decision
from app.utils.auth_decorators import get_current_user, roles_required

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.route("/users", methods=["GET"])
@roles_required("admin")
def list_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({"users": [u.to_dict() for u in users]}), 200


@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@roles_required("admin")
def delete_user(user_id):
    current_admin = get_current_user()
    if current_admin and current_admin.id == user_id:
        return jsonify({"error": "Administrator ne može obrisati sopstveni nalog."}), 400

    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "Korisnik nije pronađen."}), 404

    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "Korisnički nalog je uspešno obrisan."}), 200


@admin_bp.route("/author-requests", methods=["GET"])
@roles_required("admin")
def list_author_requests():
    status_filter = request.args.get("status", "").strip().lower()
    query = AuthorRequest.query

    if status_filter in {"pending", "approved", "rejected"}:
        query = query.filter_by(status=status_filter)

    requests_list = query.order_by(AuthorRequest.created_at.desc()).all()
    return jsonify({"requests": [r.to_dict() for r in requests_list]}), 200


@admin_bp.route("/author-requests/<int:request_id>/approve", methods=["POST"])
@roles_required("admin")
def approve_author_request(request_id):
    author_request = db.session.get(AuthorRequest, request_id)
    if author_request is None:
        return jsonify({"error": "Zahtev nije pronađen."}), 404

    if author_request.status != "pending":
        return jsonify({"error": "Ovaj zahtev je već obrađen."}), 400

    author_request.status = "approved"
    author_request.rejection_reason = None
    author_request.decided_at = datetime.now(timezone.utc)

    # Korisnik dobija ulogu "autor"
    if author_request.user:
        author_request.user.role = "autor"

    db.session.commit()

    # imejl korisniku o odluci (šalje ga zaseban email proces, HTTP zahtev ne čeka)
    notify_author_request_decision(author_request)

    return jsonify({
        "message": "Zahtev je odobren.",
        "request": author_request.to_dict(),
    }), 200


@admin_bp.route("/author-requests/<int:request_id>/reject", methods=["POST"])
@roles_required("admin")
def reject_author_request(request_id):
    author_request = db.session.get(AuthorRequest, request_id)
    if author_request is None:
        return jsonify({"error": "Zahtev nije pronađen."}), 404

    if author_request.status != "pending":
        return jsonify({"error": "Ovaj zahtev je već obrađen."}), 400

    data = request.get_json(silent=True) or {}
    reason = str(data.get("reason", "")).strip()
    if not reason:
        return jsonify({"error": "Razlog odbijanja je obavezan."}), 400

    author_request.status = "rejected"
    author_request.rejection_reason = reason
    author_request.decided_at = datetime.now(timezone.utc)

    db.session.commit()

    # imejl korisniku o odluci (šalje ga zaseban email proces, HTTP zahtev ne čeka)
    notify_author_request_decision(author_request)

    return jsonify({
        "message": "Zahtev je odbijen.",
        "request": author_request.to_dict(),
    }), 200