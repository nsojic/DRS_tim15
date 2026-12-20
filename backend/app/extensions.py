#Ovaj fajl postoji zato da baza (db), JWT (jwt) i Redis (redis_client) budu napravljeni na jednom mestu, bez vezivanja odmah za app. Na taj način ih svi modeli i rute mogu uvesti bez circular import greške.

import redis
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

# Objekat za rad sa MySQL bazom preko SQLAlchemy ORM-a.
# Ovde ga samo pravimo, a povezujemo ga sa Flask aplikacijom tek u __init__.py (db.init_app(app)).
db = SQLAlchemy()

# Objekat za JWT tokene (pravljenje tokena, provera potpisa, crna lista pri odjavi).
jwt = JWTManager()

# WebSocket server
socketio = SocketIO()

# Globalna promenljiva za Redis konekciju (postavlja se kad se aplikacija pokrene).
redis_client = None


def init_redis(app):
    """Otvara konekciju ka Redis serveru koristeći REDIS_URL iz konfiguracije."""
    global redis_client
    # decode_responses=True znači da Redis vraća obične stringove ("3", "blocked")
    # umesto bajtova (b"3", b"blocked"), što je mnogo lakše za rad.
    redis_client = redis.from_url(
        app.config["REDIS_URL"],
        decode_responses=True,
    )
    # Čuvamo klijent i u app.extensions da ga je lako zameniti lažnim Redis-om u testovima.
    app.extensions["redis"] = redis_client
    return redis_client


def get_redis():
    """Vraća aktivni Redis klijent (koristi se u servisima za blokadu prijave i crnu listu)."""
    return redis_client