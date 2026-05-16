# Song Guesser Agents Guide

## Project Overview

- Song Guesser is a full-stack music quiz app where users guess song titles from short Deezer previews.
- The MVP should stay simple, modular, and easy to extend.
- The game loop is fixed:
  - Play a 5-second song preview.
  - Show 4 multiple-choice song-title answers.
  - Give the user 8 seconds to answer.
  - Run exactly 10 questions per quiz session.
  - Show the final score when the session ends.

## System Architecture

- Backend: Flask API in `backend/`
  - Owns all data access, Deezer API calls, quiz generation, validation, scoring, and session progression.
  - Exposes JSON endpoints consumed by the frontend.
- Frontend: Next.js app in `frontend/`
  - Owns rendering, user interaction, audio playback controls, question timers, and result views.
  - Does not call Deezer directly.
- Database: dbsql / simple SQL database
  - Stores local app data needed for MVP behavior, such as users, artists, cached metadata, quiz sessions, answers, or scores.
  - Keep schema simple until product needs justify more structure.
- External API: Deezer API
  - Source of song previews and metadata.
  - All songs, previews, artists, albums, and answer choices must come from Deezer-derived data.

## Responsibility Split

### Backend Responsibilities

- Fetch song and artist metadata from Deezer.
- Build each quiz session with 10 questions.
- Ensure every question has:
  - One correct song title.
  - Three plausible incorrect song-title options.
  - A valid Deezer preview URL when available.
- Track quiz session state on the server.
- Validate submitted answers.
- Calculate score.
- Enforce session completion after 10 questions.
- Handle Deezer API errors, missing previews, malformed data, and network failures gracefully.
- Persist relevant session, score, and metadata records in the database when needed.

### Frontend Responsibilities

- Display the active question and four answer choices.
- Play only the preview URL returned by the backend.
- Stop or hide playback after the intended 5-second preview window.
- Run the 8-second answer timer for each question.
- Submit selected answers or timeout events to the backend.
- Render loading, error, active-game, and final-score states.
- Keep UI state local when it only affects presentation.
- Do not contain hidden answer logic, scoring rules, Deezer credentials, or hardcoded song data.

## Data Flow

- The user starts a quiz from the Next.js frontend.
- The frontend calls the Flask backend to create a quiz session.
- The backend fetches or reuses Deezer metadata and preview data.
- The backend stores any needed session data in the SQL database.
- The backend returns the first question payload to the frontend.
- The frontend plays the preview, shows choices, and runs the timer.
- The user answers or the timer expires.
- The frontend submits the answer or timeout to the backend.
- The backend validates the answer, updates session state, and returns the next question or final result.
- At the end of 10 questions, the backend returns the final score and completed session state.

## Game Logic

- A session always contains exactly 10 questions.
- Each question has an 8-second answer window from the frontend user's perspective.
- Each preview should be treated as a 5-second clip in the frontend UI.
- The backend is the source of truth for:
  - Current question index.
  - Correct answers.
  - Score.
  - Whether a session is active or completed.
  - Whether an answer should be accepted.
- The frontend may manage timers for UX, but backend validation must not trust frontend-only state.
- A basic scoring rule should be used for MVP:
  - Correct answer: 1 point.
  - Incorrect answer or timeout: 0 points.
- Do not add complex scoring, streaks, leaderboards, or difficulty modes unless requested.

## High-Level API Endpoints

- `GET /health`
  - Health check for the Flask API.
- `POST /quiz/sessions`
  - Create a new 10-question quiz session.
  - Returns session ID and first question.
- `GET /quiz/sessions/<session_id>`
  - Return current session state without exposing correct answers for unanswered questions.
- `GET /quiz/sessions/<session_id>/question`
  - Return the current question payload.
  - Include preview URL and four choices.
  - Exclude internal answer keys.
- `POST /quiz/sessions/<session_id>/answer`
  - Submit an answer for the current question.
  - Accept selected choice ID or timeout marker.
  - Return whether the answer was correct, updated score, and next question or final result.
- `GET /quiz/sessions/<session_id>/result`
  - Return final score for a completed session.
- Admin or seed endpoints may exist for managing local artists or metadata, but quiz gameplay must not depend on hardcoded song lists.

## State Handling

- Store session state server-side.
- Use a stable session ID for frontend requests.
- Track at minimum:
  - Session ID.
  - Current question index.
  - Total question count.
  - Score.
  - Question IDs or serialized question payloads.
  - Submitted answers.
  - Session status: active, completed, expired, or failed.
  - Created and updated timestamps when available.
- Never send correct-answer fields to the frontend before an answer is submitted.
- A completed session should not accept additional answers.
- If a session cannot continue because Deezer data is unavailable, return a clear recoverable error.

## Deezer API Rules

- Do not hardcode songs in backend or frontend code.
- All quiz songs and choices must come from Deezer API data or database records originally sourced from Deezer.
- Prefer backend service modules for Deezer API calls.
- Keep API response parsing isolated from route handlers.
- Handle missing preview URLs by skipping that track or replacing the question.
- Handle Deezer failures with clear errors and fallback behavior where possible.
- Do not expose Deezer credentials or backend-only configuration to the frontend.

## Agent Rules

- Keep the MVP focused on the 10-question guessing flow.
- Keep backend and frontend responsibilities separate.
- Add code in the smallest module that naturally owns the behavior.
- Prefer clear Flask service functions over large route handlers.
- Prefer simple Next.js components and local UI state over broad client-side state libraries.
- Match existing project patterns before introducing new abstractions.
- Update or add tests when changing game logic, scoring, API contracts, or data models.
- Do not bypass the backend by calling Deezer from the frontend.
- Do not add hardcoded songs, hidden frontend answer keys, or frontend-only scoring.
- Preserve graceful loading, empty, timeout, and API-failure states.
- Keep endpoint responses consistent and easy for the frontend to consume.
- Avoid unrelated refactors while implementing gameplay features.

## Current Project Notes

- Backend code currently includes Flask routes, auth/admin support, user and artist models, and a Deezer artist lookup service.
- Frontend code currently uses Next.js and includes its own local `frontend/AGENTS.md`; follow that file for frontend-specific Next.js version guidance.
- Future quiz work should build on the existing Flask service/module structure rather than placing all game behavior directly in route handlers.
