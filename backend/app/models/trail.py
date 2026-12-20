from datetime import datetime, timezone
from app.extensions import db


class Trail(db.Model):
    __tablename__ = "trails"

    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    name = db.Column(db.String(200), nullable=False)
    massif = db.Column(db.String(120), nullable=False)
    trail_type = db.Column(db.String(60), nullable=False)
    length_km = db.Column(db.Float, nullable=False)
    elevation_gain_m = db.Column(db.Integer, nullable=False)
    summit_elevation_m = db.Column(db.Integer, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    season = db.Column(db.String(100), nullable=False)
    time_of_day = db.Column(db.String(100), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    difficulty = db.Column(db.String(30), nullable=False)
    group_size = db.Column(db.Integer, nullable=False)
    equipment = db.Column(db.Text, nullable=False)
    route_description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(500), nullable=True)
    tags = db.Column(db.JSON, nullable=False, default=list)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    author = db.relationship("User", foreign_keys=[author_id])
    ratings = db.relationship("TrailRating", cascade="all, delete-orphan", backref="trail")
    comments = db.relationship("TrailComment", cascade="all, delete-orphan", backref="trail")

    def to_dict(self, detail=False):
        values = {key: getattr(self, key) for key in (
            "id", "author_id", "name", "massif", "trail_type", "length_km",
            "elevation_gain_m", "summit_elevation_m", "latitude", "longitude",
            "season", "time_of_day", "duration_minutes", "difficulty", "group_size",
            "equipment", "route_description", "image", "tags",
        )}
        values["created_at"] = self.created_at.isoformat() if self.created_at else None
        values["author_name"] = f"{self.author.first_name} {self.author.last_name}" if self.author else None
        values["average_rating"] = round(sum(r.value for r in self.ratings) / len(self.ratings), 2) if self.ratings else None
        values["rating_count"] = len(self.ratings)
        if detail:
            values["comments"] = [c.to_dict() for c in sorted(self.comments, key=lambda c: c.id, reverse=True)]
        return values


class TrailRating(db.Model):
    __tablename__ = "trail_ratings"
    __table_args__ = (db.UniqueConstraint("trail_id", "user_id"),)
    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    value = db.Column(db.Integer, nullable=False)


class TrailComment(db.Model):
    __tablename__ = "trail_comments"
    id = db.Column(db.Integer, primary_key=True)
    trail_id = db.Column(db.Integer, db.ForeignKey("trails.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    text = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    user = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self):
        return {
            "id": self.id, "title": self.title, "text": self.text, "image": self.image,
            "user_name": f"{self.user.first_name} {self.user.last_name}" if self.user else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
