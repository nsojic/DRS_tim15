from datetime import datetime, timezone
from app.extensions import db


class Favorite(db.Model):
    """Staza koju je korisnik dodao u svoju listu omiljenih."""

    __tablename__ = "favorites"
    # Ista staza može biti samo jednom u listi omiljenih istog korisnika
    __table_args__ = (db.UniqueConstraint("user_id", "trail_id", name="uq_favorite_user_trail"),)

    id = db.Column(db.Integer, primary_key=True)

    # ondelete="CASCADE": kada se obriše korisnik ili staza, baza sama briše i ovaj zapis
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    trail_id = db.Column(
        db.Integer,
        db.ForeignKey("trails.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # Veza samo u jednom smeru (Favorite -> Trail)
    trail = db.relationship("Trail")