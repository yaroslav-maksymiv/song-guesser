"use client";

import { useState } from "react";

import { Popup } from "@/components/Popup";
import { Quiz, type QuizSession } from "@/components/Quiz";

type StartQuizButtonProps = {
  artistId: number;
  artistName: string;
};

type ErrorResponse = {
  error?: string;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5000";
const API_URL = `${API_BASE_URL}/api/quiz/sessions`;

export const StartQuizButton = ({
  artistId,
  artistName,
}: StartQuizButtonProps) => {
  const [message, setMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isPopupOpen, setIsPopupOpen] = useState(false);
  const [quizSession, setQuizSession] = useState<QuizSession | null>(null);

  const startQuiz = async () => {
    setIsLoading(true);
    setMessage("");

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          artist_id: artistId,
          limit: 200,
        }),
      });
      const data = (await response.json()) as QuizSession & ErrorResponse;

      if (!response.ok) {
        setMessage(data.error || "Unable to start quiz right now.");
        return;
      }

      setQuizSession(data);
    } catch (error) {
      setMessage(
        error instanceof Error
          ? `Unable to start quiz: ${error.message}`
          : "Unable to start quiz right now.",
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="quiz-start">
      <button
        className="primary-action"
        type="button"
        onClick={() => setIsPopupOpen(true)}
      >
        Start {artistName} Quiz
      </button>

      <Popup
        isOpen={isPopupOpen}
        onClose={() => {
          setIsPopupOpen(false);
          setMessage("");
          setQuizSession(null);
        }}
      >
        {quizSession ? (
          <Quiz artistName={artistName} quizSession={quizSession} />
        ) : (
          <div className="quiz-start-popup">
            <h2>Play the {artistName} 10 tracks song quiz</h2>

            <div className="quiz-rules-card">
              <h3>The rules:</h3>
              <ol>
                <li>
                  <span>Listen to a <strong>5-second preview</strong> of each song</span>
                </li>
                <li>
                  <span>Choose the correct song title from <strong>4 options</strong></span>
                </li>
                <li>
                  <span>You have <strong>8 seconds</strong> to make your choice</span>
                </li>
                <li>
                  <span>Complete all <strong>10 songs</strong> to see your final score</span>
                </li>
              </ol>
            </div>

            <button
              className="primary-action quiz-start-action"
              type="button"
              onClick={startQuiz}
              disabled={isLoading}
            >
              {isLoading ? "Preparing Quiz..." : "Start Mini Quiz"}
            </button>
            {message ? <p className="quiz-start-message">{message}</p> : null}
          </div>
        )}
      </Popup>
    </div>
  );
};
