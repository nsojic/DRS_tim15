# WebSocket događaji

from flask_jwt_extended import decode_token
from flask_socketio import join_room
from app.extensions import db, socketio
from app.models.user import User
from app.services.redis_auth import is_token_blacklisted

ADMIN_ROOM = "admins"


def user_room(user_id: int) -> str:
    """Ime lične sobe korisnika, npr. 'user_5'."""
    return f"user_{user_id}"


def _user_from_token(token):
    """
    Vraća korisnika iz JWT tokena ili None ako token:
    - nije poslat,
    - nije ispravan ili je istekao,
    - je odjavljen (nalazi se na crnoj listi u Redis-u),
    - pripada korisniku koji više ne postoji.
    """
    if not token or not isinstance(token, str):
        return None

    try:
        # Proverava potpis i rok važenja tokena 
        payload = decode_token(token)
    except Exception:
        return None

    if is_token_blacklisted(payload.get("jti", "")):
        return None

    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError):
        return None

    return db.session.get(User, user_id)


@socketio.on("connect")
def handle_connect(auth=None):
    """
    Pokreće se kada se klijent poveže. Klijent šalje token ovako:
        io(URL, { auth: { token } })
    Vraćanje False odbija konekciju.
    """
    token = auth.get("token") if isinstance(auth, dict) else None
    user = _user_from_token(token)
    if user is None:
        return False

    join_room(user_room(user.id))

    # Samo administratori dobijaju događaje o novim zahtevima za ulogu autora
    if user.role == "admin":
        join_room(ADMIN_ROOM)

    return True


def notify_admins_new_author_request(request_data: dict) -> None:
    """Šalje novi zahtev za ulogu autora svim povezanim administratorima u realnom vremenu."""
    socketio.emit("admin_new_author_request", request_data, to=ADMIN_ROOM)