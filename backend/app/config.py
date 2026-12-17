import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

# Pronalazi korenski folder projekta (DRS_tim15) bez obzira odakle pokreneš Python:
# __file__ = backend/app/config.py -> parents[0]=app, parents[1]=backend, parents[2]=DRS_tim15
ROOT_DIR = Path(__file__).resolve().parents[2]

# Učitava vrednosti iz .env fajla u os.environ
load_dotenv(ROOT_DIR / ".env")


class Config:
    # --- Baza podataka (MySQL preko SQLAlchemy) ---
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://hiking_user:hiking_pass@localhost:3306/hiking_db",
    )
    # Isključuje nepotrebno praćenje promena objekata u memoriji (štedi RAM i sklanja upozorenja)
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Redis (keš, blokada prijave i JWT crna lista) ---
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # --- JWT autentifikacija ---
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-only-change-in-env")
    # Pretvara sekunde iz .env u timedelta objekat koji Flask-JWT-Extended očekuje
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.getenv("JWT_ACCESS_EXPIRES_SECONDS", "3600"))
    )

    # --- Bezbednost prijave (po zahtevu asistenta: 45s za testiranje na odbrani) ---
    MAX_LOGIN_ATTEMPTS = int(os.getenv("MAX_LOGIN_ATTEMPTS", "3"))
    LOGIN_LOCKOUT_SECONDS = int(os.getenv("LOGIN_LOCKOUT_SECONDS", "45"))

    # --- Frontend / CORS ---
    # Dozvoljava zahteve samo sa URL-a React aplikacije
    CLIENT_ORIGIN = os.getenv("CLIENT_ORIGIN", "http://localhost:5173")

    # --- Upload slika (profilna slika korisnika) ---
    UPLOAD_FOLDER = str(ROOT_DIR / "backend" / "uploads")
    # Maksimalna veličina fajla za upload: 5 MB (sprečava prevelike fajlove)
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024