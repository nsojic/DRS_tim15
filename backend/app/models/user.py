from datetime import datetime, timezone
from werkzeug.security import check_password_hash, generate_password_hash
from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    # Obavezna polja pri registraciji (prema specifikaciji)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    # Čuvamo isključivo heširanu lozinku, nikako čist tekst
    password_hash = db.Column(db.String(255), nullable=False)
    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(30), nullable=False)
    country = db.Column(db.String(100), nullable=False)
    street = db.Column(db.String(150), nullable=False)
    house_number = db.Column(db.String(30), nullable=False)

    # Uloga: novi korisnik uvek kreće kao "planinar" (može biti i "autor" ili "admin")
    role = db.Column(db.String(20), nullable=False, default="planinar")

    # Putanja ili URL profilne slike (opciono)
    profile_image = db.Column(db.String(500), nullable=True)

    # Datum pridruživanja platformi (koristi se i na stranici profila autora)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def set_password(self, raw_password: str) -> None:
        """Hešuje lozinku ugradjenom Werkzeug funkcijom i čuva samo heš."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Proverava da li uneta lozinka odgovara sačuvanom hešu."""
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        """Vraća bezbedan prikaz korisnika za JSON odgovor (nikad ne vraća password_hash)."""
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "email": self.email,
            "birth_date": self.birth_date.isoformat() if self.birth_date else None,
            "gender": self.gender,
            "country": self.country,
            "street": self.street,
            "house_number": self.house_number,
            "role": self.role,
            "profile_image": self.profile_image,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }