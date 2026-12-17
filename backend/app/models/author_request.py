from datetime import datetime, timezone
from app.extensions import db


class AuthorRequest(db.Model):
    __tablename__ = "author_requests"

    id = db.Column(db.Integer, primary_key=True)

    # Korisnik koji šalje zahtev da postane autor
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Status zahteva: "pending" (na čekanju), "approved" (odobren), "rejected" (odbijen)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)

    # Obavezno se popunjava kada administrator odbije zahtev (prema specifikaciji)
    rejection_reason = db.Column(db.Text, nullable=True)

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    # Vreme kada je administrator doneo odluku
    decided_at = db.Column(db.DateTime, nullable=True)

    # Veza ka User modelu da admin lako vidi ime i email podnosioca zahteva
    user = db.relationship("User", backref=db.backref("author_requests", cascade="all, delete-orphan"))

    def to_dict(self) -> dict:
        """Pretvara zahtev u JSON za prikaz u admin panelu i korisničkom profilu."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "user_email": self.user.email if self.user else None,
            "user_name": (
                f"{self.user.first_name} {self.user.last_name}" if self.user else None
            ),
            "status": self.status,
            "rejection_reason": self.rejection_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "decided_at": self.decided_at.isoformat() if self.decided_at else None,
        }