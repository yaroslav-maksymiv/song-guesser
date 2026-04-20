import requests


def get_artist_data(artist_id) -> dict:
    url = f"https://api.deezer.com/artist/{artist_id}"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        return {
            "artist_id": data.get("id"),
            "name": data.get("name"),
            "picture": data.get("picture_medium")
        }
    return {}