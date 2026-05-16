import { PopularArtists } from "@/components/PopularArtists";

export default function Home() {
  return (
    <main className="site-shell">
      <section className="home-hero">
        <p className="kicker">Music previews. Quick guesses. Ten rounds.</p>
        <h1>
          Play any <span>song quiz</span>
        </h1>
        <p className="hero-copy">
          Choose a favorite artist and test your music memory with fast
          multiple-choice rounds.
        </p>

        <form className="search-row" role="search">
          <label className="sr-only" htmlFor="artist-search">
            Search for an artist
          </label>
          <input
            id="artist-search"
            name="artist"
            type="search"
            placeholder="Search for an artist..."
          />
          <button type="submit" aria-label="Search">
            <span className="search-icon" aria-hidden="true" />
          </button>
        </form>
      </section>

     <PopularArtists />
    </main>
  );
}
