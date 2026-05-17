import Image from "next/image";
import Link from "next/link";

import { StartQuizButton } from "@/components/StartQuizButton";
import { Artist, ArtistResponse } from "@/types/artist";

type ArtistPageProps = {
  params: Promise<{
    id: string;
  }>;
};


const fetchArtists = async (id: string): Promise<Artist | null> => {
  const API_URL = `${process.env.NEXT_PUBLIC_API_URL}/api/artists/${id}`;

  try {
    const response = await fetch(API_URL, {
      cache: "no-store",
    });

    if (!response.ok) {
      return null;
    }

    const data = (await response.json()) as ArtistResponse;
    return data.artist;
  } catch {
    return null;
  }
};

const ArtistPage = async ({ params }: ArtistPageProps) => {
  const { id } = await params;

  const artist = await fetchArtists(id);

  if (!artist) {
    return <p>Artist not found.</p>;
  }

  return (
    <main className="site-shell artist-page">
      <section className="artist-hero">
        <Image
          className="artist-portrait"
          src={artist.picture}
          alt={artist.name}
          width={512}
          height={512}
          unoptimized
        />
        <div className="artist-intro">
          <Link className="back-link" href="/">
            Back to artists
          </Link>
          <h1>{artist.name} Music Quiz</h1>
          <p>
            Test your knowledge with 10 carefully selected tracks. Can you
            guess them all before the timer runs out?
          </p>
          
          <StartQuizButton artistId={artist.id} artistName={artist.name} />
        </div>
      </section>

      <section className="how-to-play">
        <h2>How to Play this music trivia quiz?</h2>
        <p>
          You&apos;ll play through 10 songs, each preview lasting 5 seconds.
          For every round, you get 4 possible answers, but only one is correct.
          Some tracks will be familiar, while others might surprise you.
        </p>
        <p>
          To get a high score, listen carefully and trust your memory. You have
          8 seconds for each answer, and the final result appears after the
          tenth question.
        </p>
      </section>
    </main>
  );
};

export default ArtistPage;
