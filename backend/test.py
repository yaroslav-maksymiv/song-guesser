import os
import unittest
from datetime import timedelta
from unittest.mock import patch

os.environ["DATABASE_URI"] = "sqlite:///:memory:"

from app import create_app, db
from app.models import Artist, Track
from app.services import (
    DeezerServiceError,
    QUIZ_SESSIONS,
    create_quiz_session,
    refresh_artist_tracks_if_needed,
    score_quiz_session,
    utc_now,
    validate_quiz_answer,
)


def make_deezer_track(track_id, title=None, preview=True):
    return {
        "id": track_id,
        "title": title or f"Song {track_id}",
        "preview": f"https://preview/{track_id}.mp3" if preview else "",
        "album": {
            "cover_medium": f"https://cover/{track_id}.jpg",
        },
    }


class QuizServiceTest(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.drop_all()
        db.create_all()
        QUIZ_SESSIONS.clear()

        self.artist = Artist(
            artist_id=27,
            name="Daft Punk",
            picture="https://example.com/daft-punk.jpg",
        )
        db.session.add(self.artist)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_first_quiz_start_fetches_and_stores_tracks(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]

        session = create_quiz_session(self.artist, limit=200)

        self.assertEqual(10, session["question_count"])
        self.assertEqual(10, len(session["questions"]))
        self.assertEqual(20, Track.query.count())
        fetch_tracks.assert_called_once_with(self.artist.artist_id, limit=200)

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_fresh_cache_does_not_call_deezer(self, fetch_tracks):
        self._insert_tracks(count=20)

        session = create_quiz_session(self.artist, limit=200)

        self.assertEqual(10, session["question_count"])
        fetch_tracks.assert_not_called()

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_stale_cache_refreshes_tracks(self, fetch_tracks):
        self._insert_tracks(count=20, updated_at=utc_now() - timedelta(hours=72))
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Fresh Song {index}",
                "preview": f"https://fresh-preview/{index}.mp3",
                "album_cover": f"https://fresh-cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]

        refresh_artist_tracks_if_needed(self.artist, limit=200)

        fetch_tracks.assert_called_once()
        self.assertEqual(
            "Fresh Song 1",
            Track.query.filter_by(deezer_track_id=1).one().title,
        )

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_stale_cache_is_used_when_deezer_fails(self, fetch_tracks):
        self._insert_tracks(count=20, updated_at=utc_now() - timedelta(hours=72))
        fetch_tracks.side_effect = DeezerServiceError("Deezer is down")

        tracks = refresh_artist_tracks_if_needed(self.artist, limit=200)

        self.assertEqual(20, len(tracks))

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_questions_hide_correct_answers_and_have_four_unique_choices(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 31)
        ]

        session = create_quiz_session(self.artist, limit=200)

        for question in session["questions"]:
            self.assertNotIn("correct_choice_id", question)
            self.assertEqual(4, len(question["choices"]))
            titles = [choice["title"] for choice in question["choices"]]
            self.assertEqual(4, len(set(titles)))

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_scoring_uses_server_side_answer_key(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]
        session = create_quiz_session(self.artist, limit=200)
        answer_key = QUIZ_SESSIONS[session["session_id"]]["answer_key"]
        answers = [
            {"question_id": question_id, "choice_id": choice_id}
            for question_id, choice_id in answer_key.items()
        ]

        result = score_quiz_session(session["session_id"], answers)

        self.assertEqual(10, result["score"])

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_validate_answer_returns_immediate_feedback(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]
        session = create_quiz_session(self.artist, limit=200)
        question_id = session["questions"][0]["id"]
        correct_choice_id = QUIZ_SESSIONS[session["session_id"]]["answer_key"][question_id]

        result = validate_quiz_answer(
            session_id=session["session_id"],
            question_id=question_id,
            choice_id=correct_choice_id,
        )

        self.assertTrue(result["correct"])
        self.assertEqual(correct_choice_id, result["correct_choice_id"])
        self.assertEqual(1, result["score"])
        self.assertEqual(question_id, result["question_id"])
        self.assertFalse(result["is_last_question"])

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_validate_answer_prevents_double_answering(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]
        session = create_quiz_session(self.artist, limit=200)
        question_id = session["questions"][0]["id"]
        correct_choice_id = QUIZ_SESSIONS[session["session_id"]]["answer_key"][question_id]
        wrong_choice_id = next(
            choice["id"]
            for choice in session["questions"][0]["choices"]
            if choice["id"] != correct_choice_id
        )

        first_result = validate_quiz_answer(
            session_id=session["session_id"],
            question_id=question_id,
            choice_id=correct_choice_id,
        )
        second_result = validate_quiz_answer(
            session_id=session["session_id"],
            question_id=question_id,
            choice_id=wrong_choice_id,
        )

        self.assertTrue(first_result["correct"])
        self.assertTrue(second_result["correct"])
        self.assertEqual(1, second_result["score"])

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_validate_answer_accepts_timeout_without_choice(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]
        session = create_quiz_session(self.artist, limit=200)
        question_id = session["questions"][0]["id"]
        correct_choice_id = QUIZ_SESSIONS[session["session_id"]]["answer_key"][question_id]

        result = validate_quiz_answer(
            session_id=session["session_id"],
            question_id=question_id,
            choice_id=None,
        )
        second_result = validate_quiz_answer(
            session_id=session["session_id"],
            question_id=question_id,
            choice_id=correct_choice_id,
        )

        self.assertFalse(result["correct"])
        self.assertEqual(correct_choice_id, result["correct_choice_id"])
        self.assertEqual(0, result["score"])
        self.assertFalse(second_result["correct"])
        self.assertEqual(0, second_result["score"])

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_immediate_answer_endpoint_returns_feedback(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]
        session = create_quiz_session(self.artist, limit=200)
        question_id = session["questions"][0]["id"]
        correct_choice_id = QUIZ_SESSIONS[session["session_id"]]["answer_key"][question_id]

        response = self.app.test_client().post(
            f"/api/quiz/sessions/{session['session_id']}/answer",
            json={
                "question_id": question_id,
                "choice_id": correct_choice_id,
            },
        )

        self.assertEqual(200, response.status_code)
        data = response.get_json()
        self.assertTrue(data["correct"])
        self.assertEqual(correct_choice_id, data["correct_choice_id"])
        self.assertEqual(1, data["score"])

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_immediate_answer_endpoint_accepts_timeout(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]
        session = create_quiz_session(self.artist, limit=200)
        question_id = session["questions"][0]["id"]
        correct_choice_id = QUIZ_SESSIONS[session["session_id"]]["answer_key"][question_id]

        response = self.app.test_client().post(
            f"/api/quiz/sessions/{session['session_id']}/answer",
            json={
                "question_id": question_id,
                "choice_id": None,
            },
        )

        self.assertEqual(200, response.status_code)
        data = response.get_json()
        self.assertFalse(data["correct"])
        self.assertEqual(correct_choice_id, data["correct_choice_id"])
        self.assertEqual(0, data["score"])

    @patch("app.services.fetch_deezer_artist_top_tracks")
    def test_batch_scoring_reuses_answer_state(self, fetch_tracks):
        fetch_tracks.return_value = [
            {
                "deezer_track_id": index,
                "title": f"Song {index}",
                "preview": f"https://preview/{index}.mp3",
                "album_cover": f"https://cover/{index}.jpg",
                "rank": index,
            }
            for index in range(1, 21)
        ]
        session = create_quiz_session(self.artist, limit=200)
        answer_key = QUIZ_SESSIONS[session["session_id"]]["answer_key"]
        first_question_id = session["questions"][0]["id"]
        validate_quiz_answer(
            session_id=session["session_id"],
            question_id=first_question_id,
            choice_id=answer_key[first_question_id],
        )
        answers = [
            {"question_id": question_id, "choice_id": choice_id}
            for question_id, choice_id in answer_key.items()
        ]

        result = score_quiz_session(session["session_id"], answers)

        self.assertEqual(10, result["score"])
        self.assertEqual(10, len(result["results"]))

    def _insert_tracks(self, count, updated_at=None):
        updated_at = updated_at or utc_now()
        for index in range(1, count + 1):
            db.session.add(Track(
                artist_id=self.artist.id,
                deezer_track_id=index,
                title=f"Song {index}",
                preview=f"https://preview/{index}.mp3",
                album_cover=f"https://cover/{index}.jpg",
                rank=index,
                updated_at=updated_at,
            ))
        db.session.commit()


if __name__ == "__main__":
    unittest.main()
