"use client";

import Image from "next/image";
import { useCallback, useEffect, useRef, useState } from "react";

export type QuizChoice = {
  id: string;
  title: string;
};

export type QuizQuestion = {
  id: string;
  preview: string;
  album_cover?: string | null;
  choices: QuizChoice[];
};

export type QuizSession = {
  session_id: string;
  question_count: number;
  questions: QuizQuestion[];
};

type QuizProps = {
  artistName: string;
  quizSession: QuizSession;
};

type AnswerResult = {
  correct: boolean;
  correct_choice_id: string;
  score: number;
  question_id: string;
  is_last_question: boolean;
};

type QuizPhase = "playing" | "revealing" | "finished";

type ErrorResponse = {
  error?: string;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5000";
const ANSWER_SECONDS = 8;
const REVEAL_SECONDS = 3;

export const Quiz = ({ artistName, quizSession }: QuizProps) => {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [phase, setPhase] = useState<QuizPhase>("playing");
  const [timeLeft, setTimeLeft] = useState(ANSWER_SECONDS);
  const [revealTimeLeft, setRevealTimeLeft] = useState(REVEAL_SECONDS);
  const [selectedChoiceId, setSelectedChoiceId] = useState<string | null>(null);
  const [answerResult, setAnswerResult] = useState<AnswerResult | null>(null);
  const [score, setScore] = useState(0);
  const [audioError, setAudioError] = useState("");
  const [submitError, setSubmitError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const audioRef = useRef<HTMLAudioElement | null>(null);
  const audioUnlockedRef = useRef(false);
  const countdownIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const revealIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const revealTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const submittedQuestionRef = useRef<string | null>(null);

  const currentQuestion = quizSession.questions[currentIndex];
  const totalQuestions = quizSession.questions.length;

  const clearTimers = useCallback(() => {
    if (countdownIntervalRef.current) {
      clearInterval(countdownIntervalRef.current);
      countdownIntervalRef.current = null;
    }

    if (revealIntervalRef.current) {
      clearInterval(revealIntervalRef.current);
      revealIntervalRef.current = null;
    }

    if (revealTimeoutRef.current) {
      clearTimeout(revealTimeoutRef.current);
      revealTimeoutRef.current = null;
    }
  }, []);

  const resetQuestionState = useCallback(() => {
    submittedQuestionRef.current = null;
    setTimeLeft(ANSWER_SECONDS);
    setRevealTimeLeft(REVEAL_SECONDS);
    setSelectedChoiceId(null);
    setAnswerResult(null);
    setAudioError("");
    setSubmitError("");
    setIsSubmitting(false);
  }, []);

  const stopAudio = useCallback(() => {
    const audio = audioRef.current;
    if (!audio) {
      return;
    }

    audio.pause();
    audio.currentTime = 0;
  }, []);

  const getAudio = useCallback(() => {
    if (!audioRef.current) {
      audioRef.current = new Audio();
    }

    return audioRef.current;
  }, []);

  const playPreview = useCallback(
    (previewUrl: string) => {
      const audio = getAudio();

      audio.pause();
      audio.src = previewUrl;
      audio.currentTime = 0;
      audio.play().catch(() => {
        setAudioError("Audio playback was blocked. You can still answer.");
        // console.error("Audio play failed:", error);
        // console.error("name:", error?.name);
        // console.error("message:", error?.message);

        // setAudioError(
        //   `${error?.name || "PlaybackError"}: ${error?.message || "Unable to play preview."}`,
        // );
      });
    },
    [getAudio],
  );

  const unlockAudio = useCallback(() => {
    if (audioUnlockedRef.current) {
      return;
    }

    const audio = getAudio();

    audio.play().catch(() => {
      setAudioError("Audio playback was blocked. You can still answer.");
    });
    audio.pause();
    audio.currentTime = 0;
    audioUnlockedRef.current = true;
  }, [getAudio]);

  const submitAnswer = useCallback(
    async (choiceId: string | null) => {
      if (!currentQuestion || phase !== "playing") {
        return;
      }

      if (submittedQuestionRef.current === currentQuestion.id) {
        return;
      }

      submittedQuestionRef.current = currentQuestion.id;
      setSelectedChoiceId(choiceId);
      setIsSubmitting(true);
      setSubmitError("");
      clearTimers();

      try {
        const response = await fetch(
          `${API_BASE_URL}/api/quiz/sessions/${quizSession.session_id}/answer`,
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json",
            },
            body: JSON.stringify({
              question_id: currentQuestion.id,
              choice_id: choiceId,
            }),
          },
        );
        const data = (await response.json()) as AnswerResult & ErrorResponse;

        if (!response.ok) {
          throw new Error(data.error || "Unable to check answer.");
        }

        setAnswerResult(data);
        setScore(data.score);
        setRevealTimeLeft(REVEAL_SECONDS);
        setPhase("revealing");
      } catch (error) {
        submittedQuestionRef.current = null;
        setSubmitError(
          error instanceof Error
            ? error.message
            : "Unable to check answer.",
        );
      } finally {
        setIsSubmitting(false);
      }
    },
    [
      clearTimers,
      currentQuestion,
      phase,
      quizSession.session_id,
    ],
  );

  useEffect(() => {
    if (!currentQuestion) {
      return;
    }

    playPreview(currentQuestion.preview);

    countdownIntervalRef.current = setInterval(() => {
      setTimeLeft((currentTimeLeft) => {
        if (currentTimeLeft <= 1) {
          return 0;
        }

        return currentTimeLeft - 1;
      });
    }, 1000);

    return () => {
      clearTimers();
      stopAudio();
    };
  }, [clearTimers, currentIndex, currentQuestion, playPreview, stopAudio]);

  useEffect(() => {
    if (phase === "playing" && timeLeft === 0) {
      const timeoutId = setTimeout(() => {
        void submitAnswer(null);
      }, 0);

      return () => clearTimeout(timeoutId);
    }
  }, [phase, submitAnswer, timeLeft]);

  useEffect(() => {
    if (phase !== "revealing" || !answerResult) {
      return;
    }

    revealIntervalRef.current = setInterval(() => {
      setRevealTimeLeft((currentTimeLeft) => {
        if (currentTimeLeft <= 1) {
          return 0;
        }

        return currentTimeLeft - 1;
      });
    }, 1000);

    revealTimeoutRef.current = setTimeout(() => {
      if (answerResult.is_last_question || currentIndex >= totalQuestions - 1) {
        setPhase("finished");
        return;
      }

      resetQuestionState();
      setCurrentIndex((index) => index + 1);
      setPhase("playing");
    }, REVEAL_SECONDS * 1000);

    return () => {
      if (revealIntervalRef.current) {
        clearInterval(revealIntervalRef.current);
        revealIntervalRef.current = null;
      }

      if (revealTimeoutRef.current) {
        clearTimeout(revealTimeoutRef.current);
        revealTimeoutRef.current = null;
      }
    };
  }, [answerResult, currentIndex, phase, resetQuestionState, totalQuestions]);

  useEffect(() => {
    if (phase === "finished") {
      stopAudio();
    }
  }, [phase, stopAudio]);

  useEffect(() => {
    return () => {
      clearTimers();
      stopAudio();
    };
  }, [clearTimers, stopAudio]);

  if (phase === "finished") {
    return (
      <div className="quiz-shell quiz-finished">
        <p className="kicker">Final score</p>
        <h2>
          {score}/{totalQuestions}
        </h2>
        <p>You completed the {artistName} quiz.</p>
      </div>
    );
  }

  if (!currentQuestion) {
    return (
      <div className="quiz-shell">
        <p>Unable to load quiz questions.</p>
      </div>
    );
  }

  const isRevealing = phase === "revealing";

  return (
    <div className="quiz-shell">
      <div className="quiz-status">
        <span>
          Question {currentIndex + 1}/{totalQuestions}
        </span>
        <span>Score {score}</span>
        <span>{timeLeft}s</span>
      </div>

      <div className="quiz-artwork">
        {isRevealing && currentQuestion.album_cover ? (
          <Image
            src={currentQuestion.album_cover}
            alt={`${artistName} album cover`}
            width={220}
            height={220}
            unoptimized
          />
        ) : (
          <span>?</span>
        )}
      </div>

      <div className="quiz-copy">
        <p className="kicker">{artistName} quiz</p>
        <h2>Guess the song title</h2>
        {audioError ? <p className="quiz-error">{audioError}</p> : null}
        {submitError ? <p className="quiz-error">{submitError}</p> : null}
      </div>

      <div className="quiz-choices">
        {currentQuestion.choices.map((choice) => {
          const isSelected = selectedChoiceId === choice.id;
          const isCorrect = answerResult?.correct_choice_id === choice.id;
          const choiceClassName = [
            "quiz-choice",
            isSelected ? "is-selected" : "",
            isRevealing && isCorrect ? "is-correct" : "",
            isRevealing && isSelected && !answerResult?.correct
              ? "is-wrong"
              : "",
          ]
            .filter(Boolean)
            .join(" ");

          return (
            <button
              className={choiceClassName}
              disabled={phase !== "playing" || isSubmitting}
              key={choice.id}
              onClick={() => {
                const wasAudioUnlocked = audioUnlockedRef.current;
                unlockAudio();
                if (!wasAudioUnlocked) {
                  playPreview(currentQuestion.preview);
                }
                void submitAnswer(choice.id);
              }}
              type="button"
            >
              {choice.title}
            </button>
          );
        })}
      </div>

      {isRevealing && answerResult ? (
        <p className="quiz-feedback">
          {answerResult.correct ? "Correct." : "Not quite."} Next question in{" "}
          {revealTimeLeft} {revealTimeLeft === 1 ? "second" : "seconds"}.
        </p>
      ) : null}
    </div>
  );
};
