# Red za slanje imejlova.
# Flask ruta NE šalje imejl sama (to bi blokiralo HTTP zahtev dok SMTP server ne odgovori).
# Umesto toga samo ubaci poruku u Redis listu i odmah vrati odgovor klijentu.
# Zaseban proces worker/email_worker.py čeka na toj listi i šalje imejlove jedan po jedan.

import json
import os
from flask import current_app
from redis.exceptions import RedisError
from app.extensions import get_redis

# Ime Redis liste koju čita email worker
EMAIL_QUEUE_KEY = os.getenv("EMAIL_QUEUE_KEY", "email:queue")


def _client():
    """Uzima Redis klijent iz Flask aplikacije."""
    return current_app.extensions.get("redis") or get_redis()


def enqueue_email(to: str, subject: str, body: str) -> None:
    """
    Zakazuje slanje imejla: ubacuje poruku u Redis red i odmah se vraća.
    Registruje se kao app.extensions["enqueue_email"].
    """
    if not to or not isinstance(to, str):
        raise ValueError("Imejl primaoca je obavezan.")

    message = json.dumps({"to": to, "subject": subject, "body": body}, ensure_ascii=False)
    # RPUSH dodaje na kraj liste, worker uzima sa početka (BLPOP) -> redosled slanja je očuvan
    _client().rpush(EMAIL_QUEUE_KEY, message)


def notify_author_request_decision(author_request) -> None:
    """
    Zakazuje imejl korisniku kada administrator odobri ili odbije zahtev za ulogu autora.
    Ako zakazivanje ne uspe (npr. Redis nije dostupan), odluka admina ostaje sačuvana,
    a greška se samo beleži u log — imejl ne sme da obori HTTP zahtev.
    """
    user = author_request.user
    if user is None:
        return

    name = f"{user.first_name} {user.last_name}"
    if author_request.status == "approved":
        subject = "Zahtev za ulogu autora je odobren"
        body = (
            f"Poštovani/a {name},\n\n"
            "Vaš zahtev za ulogu autora je odobren. "
            "Sada možete da objavljujete nove planinarske staze na platformi.\n"
        )
    else:
        subject = "Zahtev za ulogu autora je odbijen"
        body = (
            f"Poštovani/a {name},\n\n"
            "Vaš zahtev za ulogu autora je odbijen.\n"
            f"Razlog: {author_request.rejection_reason}\n"
        )

    try:
        enqueue_email(to=user.email, subject=subject, body=body)
    except (RedisError, ValueError):
        current_app.logger.exception("Imejl o odluci za zahtev %s nije zakazan.", author_request.id)