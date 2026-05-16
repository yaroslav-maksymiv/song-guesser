from datetime import datetime, timedelta, timezone
import random
import uuid

import requests

from . import db
from .models import Track

DEFAULT_TRACK_LIMIT = 200
DEFAULT_CACHE_MAX_AGE_HOURS = 48
DEFAULT_QUESTION_COUNT = 10
DEFAULT_SECTION_COUNT = 5
DEFAULT_CHOICES_PER_QUESTION = 4

QUIZ_SESSIONS = {}


class DeezerServiceError(Exception):
    pass


class QuizGenerationError(Exception):
    pass


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_artist_data(artist_id) -> dict:
    url = f"https://api.deezer.com/artist/{artist_id}"
    response = requests.get(url, timeout=10)
    if response.status_code == 200:
        data = response.json()
        return {
            "artist_id": data.get("id"),
            "name": data.get("name"),
            "picture": data.get("picture_medium")
        }
    return {}


def fetch_deezer_artist_top_tracks(deezer_artist_id, limit=DEFAULT_TRACK_LIMIT):
    url = f"https://api.deezer.com/artist/{deezer_artist_id}/top"
    try:
        response = requests.get(url, params={"limit": limit}, timeout=10)
    except requests.RequestException as exc:
        raise DeezerServiceError("Unable to load tracks from Deezer") from exc

    if response.status_code != 200:
        raise DeezerServiceError("Unable to load tracks from Deezer")

    payload = response.json()
    tracks = payload.get("data", [])
    if not isinstance(tracks, list):
        return []

    parsed_tracks = []
    for rank, track in enumerate(tracks, start=1):
        if not isinstance(track, dict):
            continue

        album = track.get("album") or {}
        parsed_tracks.append({
            "deezer_track_id": track.get("id"),
            "title": track.get("title"),
            "preview": track.get("preview"),
            "album_cover": album.get("cover_medium"),
            "rank": rank,
        })

    return [
        track for track in parsed_tracks
        if track["deezer_track_id"] and track["title"]
    ]


def refresh_artist_tracks_if_needed(
    artist,
    limit=DEFAULT_TRACK_LIMIT,
    max_age_hours=DEFAULT_CACHE_MAX_AGE_HOURS,
):
    cached_tracks = Track.query.filter_by(artist_id=artist.id).all()
    refreshed_at = max((track.updated_at for track in cached_tracks), default=None)
    is_stale = (
        refreshed_at is None
        or refreshed_at <= utc_now() - timedelta(hours=max_age_hours)
    )

    if cached_tracks and not is_stale:
        return cached_tracks

    try:
        deezer_tracks = fetch_deezer_artist_top_tracks(artist.artist_id, limit=limit)
    except DeezerServiceError:
        if cached_tracks:
            return cached_tracks
        raise

    now = utc_now()
    existing_by_deezer_id = {
        track.deezer_track_id: track
        for track in Track.query.filter_by(artist_id=artist.id).all()
    }
    seen_deezer_ids = set()

    for track_data in deezer_tracks:
        deezer_track_id = track_data["deezer_track_id"]
        seen_deezer_ids.add(deezer_track_id)
        track = existing_by_deezer_id.get(deezer_track_id)

        if track is None:
            track = Track(
                artist_id=artist.id,
                deezer_track_id=deezer_track_id,
                title=track_data["title"],
                preview=track_data.get("preview") or "",
                album_cover=track_data.get("album_cover"),
                rank=track_data["rank"],
                updated_at=now,
            )
            db.session.add(track)
        else:
            track.title = track_data["title"]
            track.preview = track_data.get("preview") or ""
            track.album_cover = track_data.get("album_cover")
            track.rank = track_data["rank"]
            track.updated_at = now

    stale_tracks = [
        track for deezer_id, track in existing_by_deezer_id.items()
        if deezer_id not in seen_deezer_ids
    ]
    for track in stale_tracks:
        db.session.delete(track)

    db.session.commit()

    return Track.query.filter_by(artist_id=artist.id).order_by(Track.rank).all()


def generate_quiz_from_cached_tracks(
    artist,
    question_count=DEFAULT_QUESTION_COUNT,
    section_count=DEFAULT_SECTION_COUNT,
    choices_per_question=DEFAULT_CHOICES_PER_QUESTION,
):
    tracks = (
        Track.query
        .filter_by(artist_id=artist.id)
        .filter(Track.preview.isnot(None), Track.preview != "")
        .order_by(Track.rank)
        .all()
    )

    if len(tracks) < question_count:
        raise QuizGenerationError("Not enough playable tracks for this artist")

    selected_tracks = _select_tracks_by_sections(
        tracks=tracks,
        question_count=question_count,
        section_count=section_count,
    )
    random.shuffle(selected_tracks)

    questions = []
    answer_key = {}
    for track in selected_tracks:
        question_id = str(uuid.uuid4())
        choices, correct_choice_id = _build_answer_choices(
            correct_track=track,
            track_pool=tracks,
            choices_per_question=choices_per_question,
        )
        answer_key[question_id] = correct_choice_id
        questions.append({
            "id": question_id,
            "track_id": track.id,
            "preview": track.preview,
            "album_cover": track.album_cover,
            "choices": choices,
        })

    return questions, answer_key


def create_quiz_session(artist, limit=DEFAULT_TRACK_LIMIT):
    tracks = refresh_artist_tracks_if_needed(artist, limit=limit)
    playable_tracks = [track for track in tracks if track.preview]

    if len(playable_tracks) < DEFAULT_QUESTION_COUNT:
        raise QuizGenerationError("Not enough playable tracks for this artist")

    questions, answer_key = generate_quiz_from_cached_tracks(artist)
    session_id = str(uuid.uuid4())
    QUIZ_SESSIONS[session_id] = {
        "artist_id": artist.id,
        "answer_key": answer_key,
        "question_order": [question["id"] for question in questions],
        "question_count": len(questions),
        "score": 0,
        "answered_questions": {},
        "current_index": 0,
        "created_at": utc_now(),
    }

    return {
        "session_id": session_id,
        "artist": artist.to_dict(),
        "question_count": len(questions),
        "questions": questions,
    }


def score_quiz_session(session_id, answers):
    session = QUIZ_SESSIONS.get(session_id)
    if session is None:
        raise QuizGenerationError("Quiz session not found")

    for answer in answers:
        if not isinstance(answer, dict):
            continue
        validate_quiz_answer(
            session_id=session_id,
            question_id=answer.get("question_id"),
            choice_id=answer.get("choice_id"),
        )

    results = []
    for question_id in session["question_order"]:
        answered_question = session["answered_questions"].get(question_id, {})
        results.append({
            "question_id": question_id,
            "selected_choice_id": answered_question.get("selected_choice_id"),
            "correct": answered_question.get("correct", False),
        })

    return {
        "session_id": session_id,
        "score": session["score"],
        "question_count": session["question_count"],
        "results": results,
    }


def validate_quiz_answer(session_id, question_id, choice_id):
    session = QUIZ_SESSIONS.get(session_id)
    if session is None:
        raise QuizGenerationError("Quiz session not found")

    answer_key = session["answer_key"]
    if question_id not in answer_key:
        raise QuizGenerationError("Question not found in this quiz session")

    answered_questions = session["answered_questions"]
    if question_id in answered_questions:
        answered_question = answered_questions[question_id]
        return {
            "correct": answered_question["correct"],
            "correct_choice_id": answer_key[question_id],
            "score": session["score"],
            "question_id": question_id,
            "is_last_question": _is_last_question(session),
        }

    correct_choice_id = answer_key[question_id]
    is_correct = choice_id == correct_choice_id
    if is_correct:
        session["score"] += 1

    answered_questions[question_id] = {
        "selected_choice_id": choice_id,
        "correct": is_correct,
    }
    session["current_index"] = max(
        session.get("current_index", 0),
        len(answered_questions),
    )

    return {
        "correct": is_correct,
        "correct_choice_id": correct_choice_id,
        "score": session["score"],
        "question_id": question_id,
        "is_last_question": _is_last_question(session),
    }


def _is_last_question(session):
    return len(session["answered_questions"]) >= session["question_count"]


def _select_tracks_by_sections(tracks, question_count, section_count):
    per_section = question_count // section_count
    selected = []
    used_track_ids = set()
    sections = _chunk_tracks(tracks, section_count)

    for section in sections:
        available = [track for track in section if track.id not in used_track_ids]
        sample_size = min(per_section, len(available))
        section_choices = random.sample(available, sample_size)
        selected.extend(section_choices)
        used_track_ids.update(track.id for track in section_choices)

    if len(selected) < question_count:
        fill_pool = [track for track in tracks if track.id not in used_track_ids]
        needed = question_count - len(selected)
        if len(fill_pool) < needed:
            raise QuizGenerationError("Not enough playable tracks for this artist")
        selected.extend(random.sample(fill_pool, needed))

    return selected[:question_count]


def _chunk_tracks(tracks, section_count):
    sections = []
    for section_index in range(section_count):
        start = round(section_index * len(tracks) / section_count)
        end = round((section_index + 1) * len(tracks) / section_count)
        sections.append(tracks[start:end])
    return sections


def _build_answer_choices(correct_track, track_pool, choices_per_question):
    wrong_pool = []
    used_wrong_titles = {correct_track.title}
    for track in track_pool:
        if track.id == correct_track.id or track.title in used_wrong_titles:
            continue
        wrong_pool.append(track)
        used_wrong_titles.add(track.title)

    if len(wrong_pool) < choices_per_question - 1:
        raise QuizGenerationError("Not enough answer choices for this artist")

    wrong_tracks = random.sample(wrong_pool, choices_per_question - 1)
    choice_tracks = [correct_track, *wrong_tracks]
    random.shuffle(choice_tracks)

    choices = []
    correct_choice_id = None
    for track in choice_tracks:
        choice_id = str(uuid.uuid4())
        if track.id == correct_track.id:
            correct_choice_id = choice_id
        choices.append({
            "id": choice_id,
            "title": track.title,
        })

    return choices, correct_choice_id
