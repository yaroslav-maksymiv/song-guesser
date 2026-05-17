from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from . import db
from .models import User, Artist
from .decorators import admin_required
from .services import (
    DeezerServiceError,
    QuizGenerationError,
    create_quiz_session,
    get_artist_data,
    score_quiz_session,
    validate_quiz_answer,
)

main_bp = Blueprint("main", __name__)


# ── Public ────────────────────────────────────────────────────────────────────

@main_bp.get("/health")
def health():
    return jsonify({"status": "ok"})


@main_bp.get("/artists/")
def list_artists():
    artists = Artist.query.all()
    return jsonify({"artists": [a.to_dict() for a in artists]})


@main_bp.get("/artists/<int:artist_id>")
def get_artist(artist_id):
    artist = Artist.query.get(int(artist_id))
    if not artist:
        return jsonify({"error": "Artist not found"}), 404
    return jsonify({"artist": artist.to_dict()})


@main_bp.post("/quiz/sessions")
def create_quiz():
    data = request.get_json(silent=True) or {}
    artist_id = data.get("artist_id")
    limit = data.get("limit", 200)

    if artist_id is None:
        return jsonify({"error": "Please provide artist_id"}), 400

    try:
        limit = int(limit)
    except (TypeError, ValueError):
        return jsonify({"error": "limit must be a number"}), 400

    if limit < 10:
        return jsonify({"error": "limit must be at least 10"}), 400

    try:
        artist_id = int(artist_id)
    except (TypeError, ValueError):
        return jsonify({"error": "artist_id must be a number"}), 400

    artist = db.session.get(Artist, artist_id)
    if not artist:
        return jsonify({"error": "Artist not found"}), 404

    try:
        quiz_session = create_quiz_session(artist, limit=limit)
    except DeezerServiceError as exc:
        return jsonify({"error": str(exc)}), 502
    except QuizGenerationError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(quiz_session), 201


@main_bp.post("/quiz/sessions/<session_id>/answer")
def submit_quiz_answer(session_id):
    data = request.get_json(silent=True) or {}
    question_id = data.get("question_id")
    choice_id = data.get("choice_id")

    if not question_id:
        return jsonify({"error": "Please provide question_id"}), 400

    if "choice_id" not in data:
        return jsonify({"error": "Please provide choice_id"}), 400

    try:
        result = validate_quiz_answer(
            session_id=session_id,
            question_id=question_id,
            choice_id=choice_id,
        )
    except QuizGenerationError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify(result)


@main_bp.post("/quiz/sessions/<session_id>/answers")
def submit_quiz_answers(session_id):
    data = request.get_json(silent=True) or {}
    answers = data.get("answers", [])

    if not isinstance(answers, list):
        return jsonify({"error": "answers must be a list"}), 400

    try:
        result = score_quiz_session(session_id, answers)
    except QuizGenerationError as exc:
        return jsonify({"error": str(exc)}), 404

    return jsonify(result)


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
