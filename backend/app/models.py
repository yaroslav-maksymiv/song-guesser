from . import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = "users"
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "is_admin": self.is_admin,
        }


class Artist(db.Model):
    __tablename__ = "artists"

    id = db.Column(db.Integer, primary_key=True)
    artist_id = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    picture = db.Column(db.String(120), nullable=False)
    tracks = db.relationship(
        "Track",
        backref="artist",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="Track.rank",
    )

    def to_dict(self):
        return {
            "id": self.id,
            "artist_id": self.artist_id,
            "name": self.name,
            "picture": self.picture
        }

    def __repr__(self):
        print(f"{self.id} - {self.name}:{self.artist_id}")


class Track(db.Model):
    __tablename__ = "tracks"
    __table_args__ = (
        db.UniqueConstraint("artist_id", "deezer_track_id", name="uq_artist_track"),
    )

    id = db.Column(db.Integer, primary_key=True)
    artist_id = db.Column(db.Integer, db.ForeignKey("artists.id"), nullable=False)
    deezer_track_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    preview = db.Column(db.String(500), nullable=False)
    album_cover = db.Column(db.String(500), nullable=True)
    rank = db.Column(db.Integer, nullable=False)
    updated_at = db.Column(db.DateTime, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "artist_id": self.artist_id,
            "deezer_track_id": self.deezer_track_id,
            "title": self.title,
            "preview": self.preview,
            "album_cover": self.album_cover,
            "rank": self.rank,
            "updated_at": self.updated_at.isoformat(),
        }
