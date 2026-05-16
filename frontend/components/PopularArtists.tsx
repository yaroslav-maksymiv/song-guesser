import Image from "next/image";
import Link from "next/link";

import type { Artist, ArtistsResponse } from "@/types/artist";

const API_URL = `${process.env.NEXT_PUBLIC_API_URL}/api/artists`;

const fetchArtists = async (): Promise<Artist[]> => {
  try {
    const response = await fetch(API_URL, {
      cache: "no-store",
    });

    if (!response.ok) {
      return [];
    }

    const data = (await response.json()) as ArtistsResponse;
    return Array.isArray(data.artists) ? data.artists : [];
  } catch {
    return [];
  }
};

export const PopularArtists = async () => {
  const artists = await fetchArtists();

  return (
    <section className="artist-section" aria-labelledby="popular-artists">
      <div className="section-heading">
        <p className="kicker">Start a quiz</p>
        <h2 id="popular-artists">Popular Artists</h2>
      </div>

      <div className="artist-grid">
        {artists.length > 0 ? (
          artists.map((artist) => (
            <Link
              key={artist.id}
              className="artist-card"
              href={`/artists/${artist.id}`}
            >
              <Image
                className="artist-art"
                src={artist.picture}
                alt={artist.name}
                width={96}
                height={96}
                unoptimized
              />
              <div>
                <h3>{artist.name}</h3>
                <p>10-question music quiz</p>
              </div>
              <span className="play-button" aria-hidden="true" />
            </Link>
          ))
        ) : (
          <p>Unable to load artists right now.</p>
        )}
      </div>
    </section>
  );
};
