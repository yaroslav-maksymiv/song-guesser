"use client";

import { useState } from "react";

type StartQuizButtonProps = {
  artistId: number;
  artistName: string;
};

type QuizSessionResponse = {
  session_id: string;
  question_count: number;
};

const API_URL = `${process.env.NEXT_PUBLIC_API_URL}/api/quiz/sessions`;

export const StartQuizButton = ({
  artistId,
  artistName,
}: StartQuizButtonProps) => {
  const [message, setMessage] = useState("");
  const [isLoading, setIsLoading] = useState(false);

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
      const data = await response.json();

      if (!response.ok) {
        setMessage(data.error || "Unable to start quiz right now.");
        return;
      }

      const quizSession = data as QuizSessionResponse;
      setMessage(
        `Quiz ready: ${quizSession.question_count} questions generated.`,
      );
    } catch {
      setMessage("Unable to start quiz right now.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="quiz-start">
      <button
        className="primary-action"
        type="button"
        onClick={startQuiz}
        disabled={isLoading}
      >
        {isLoading ? "Preparing quiz..." : `Start ${artistName} Quiz`}
      </button>
      {message ? <p className="quiz-start-message">{message}</p> : null}
    </div>
  );
};
