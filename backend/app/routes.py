from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from . import db
from .models import User, Artist
from .decorators import admin_required
from .services import get_artist_data

main_bp = Blueprint("main", __name__)


# ── Public ────────────────────────────────────────────────────────────────────

@main_bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@main_bp.get("/artists/")
def list_artists():
    artists = Artist.query.all()
    return jsonify({"users": [a.to_dict() for a in artists]})


@main_bp.get("/artists/<int:artist_id>")
def get_artist(artist_id):
    artist = Artist.query.get(int(artist_id))
    if not artist:
        return jsonify({"error": "Artist not found"}), 404
    return jsonify({"user": artist.to_dict()})


# ── Authenticated users ───────────────────────────────────────────────────────

@main_bp.get("/dashboard")
@jwt_required()
def dashboard():
    user_id = get_jwt_identity()
    user = db.session.get(User, int(user_id))
    return jsonify({"message": f"Welcome, {user.username}!", "user": user.to_dict()})


# ── Admin only ────────────────────────────────────────────────────────────────

@main_bp.get("/admin/users")
@admin_required
def list_users():
    users = User.query.all()
    return jsonify({"users": [u.to_dict() for u in users]})


@main_bp.patch("/admin/users/<int:user_id>/promote")
@admin_required
def promote_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    user.is_admin = True
    db.session.commit()
    return jsonify({"message": f"{user.username} is now an admin", "user": user.to_dict()})


@main_bp.post("/admin/artists")
@admin_required
def add_artist():
    data = request.get_json()
    artist_id = data.get("id")

    if artist_id is None:
        return jsonify({"error": "Please provide artist id"}), 400

    artist_data = get_artist_data(artist_id)
    if not artist_data:
        return jsonify({"error": "Artist not found"}), 404

    artist = Artist(
        artist_id=artist_data.get("artist_id"),
        name=artist_data.get("name"),
        picture=artist_data.get("picture")
    )
    db.session.add(artist)
    db.session.commit()

    return jsonify({"message": "Artist added", "artist": artist.to_dict()}), 201