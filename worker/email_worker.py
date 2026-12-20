# Zaseban proces za slanje imejlova.
# Pokreće se odvojeno od Flask aplikacije:   python worker/email_worker.py
# Čeka poruke u Redis listi (EMAIL_QUEUE_KEY) koje Engine ubacuje preko enqueue_email()
# i šalje ih preko SMTP servera iz .env. Tako slanje imejla nikad ne blokira HTTP zahtev.

import json
import os
import smtplib
import time
from email.message import EmailMessage
from pathlib import Path

import redis
from dotenv import load_dotenv

# Učitava isti .env kao backend 
ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
EMAIL_QUEUE_KEY = os.getenv("EMAIL_QUEUE_KEY", "email:queue")

SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "2525"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "noreply@hiking-platform.local")

# Koliko puta pokušavamo da pošaljemo isti imejl ako SMTP server ne odgovori
MAX_ATTEMPTS = int(os.getenv("EMAIL_MAX_ATTEMPTS", "3"))


def send_email(to: str, subject: str, body: str) -> None:
    """Šalje jedan imejl preko SMTP servera."""
    message = EmailMessage()
    message["From"] = SMTP_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as smtp:
        smtp.ehlo()
        if smtp.has_extn("starttls"):
            smtp.starttls()
            smtp.ehlo()
        if SMTP_USER:
            smtp.login(SMTP_USER, SMTP_PASSWORD)
        smtp.send_message(message)


def parse_message(raw: str):
    """Pretvara JSON iz reda u rečnik. Vraća None ako poruka nije ispravna."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict) or not data.get("to") or not data.get("subject"):
        return None
    data.setdefault("body", "")
    data.setdefault("attempts", 0)
    return data


def process_one(r, raw: str) -> None:
    """Obrađuje jednu poruku iz reda; ako slanje ne uspe, vraća je u red dok ne potroši pokušaje."""
    data = parse_message(raw)
    if data is None:
        print(f"[email-worker] Neispravna poruka je preskočena: {raw[:100]}", flush=True)
        return

    try:
        send_email(data["to"], data["subject"], data["body"])
        print(f"[email-worker] Poslato: {data['to']} | {data['subject']}", flush=True)
    except (smtplib.SMTPException, OSError) as exc:
        data["attempts"] += 1
        if data["attempts"] < MAX_ATTEMPTS:
            print(f"[email-worker] Slanje nije uspelo ({exc}), pokušaj {data['attempts']}/{MAX_ATTEMPTS}, vraćam u red.", flush=True)
            time.sleep(2)
            r.rpush(EMAIL_QUEUE_KEY, json.dumps(data, ensure_ascii=False))
        else:
            print(f"[email-worker] Odustajem posle {MAX_ATTEMPTS} pokušaja: {data['to']} | {data['subject']} ({exc})", flush=True)


def main() -> None:
    r = redis.from_url(REDIS_URL, decode_responses=True)
    print(f"[email-worker] Pokrenut. Čekam imejlove u Redis listi '{EMAIL_QUEUE_KEY}' (SMTP: {SMTP_HOST}:{SMTP_PORT})", flush=True)

    while True:
        try:
            # BLPOP čeka dok se u listi ne pojavi poruka (najviše 5 s, pa proverava ponovo)
            item = r.blpop(EMAIL_QUEUE_KEY, timeout=5)
        except redis.RedisError as exc:
            print(f"[email-worker] Redis nije dostupan ({exc}), pokušavam ponovo za 3 s...", flush=True)
            time.sleep(3)
            continue

        if item is None:
            continue

        _, raw = item
        process_one(r, raw)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("[email-worker] Zaustavljen.", flush=True)