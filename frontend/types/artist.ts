export type Artist = {
  artist_id: number;
  id: number;
  name: string;
  picture: string;
};

export type ArtistsResponse = {
  artists: Artist[];
};

export type ArtistResponse = {
  artist: Artist;
};