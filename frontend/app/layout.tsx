import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Song Guesser",
  description: "Guess song titles from short music previews.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          <Link className="logo" href="/" aria-label="Song Guesser home">
            <span className="logo-mark" aria-hidden="true" />
            <span>Song Guesser</span>
          </Link>
          <nav aria-label="Primary navigation">
            <Link href="/">Home</Link>
            <Link href="/#popular-artists">Popular</Link>
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
