from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "top50MusicFrom2010-2019.csv"
INTERACTIONS_FILE = BASE_DIR / "storage" / "simulated_interactions.csv"

FEATURES = [
    "BPM",
    "Energy",
    "Danceability",
    "Loudness",
    "Liveness",
    "Valence",
    "Length",
    "Acousticness",
    "Speechiness",
    "Popularity",
]

COLUMN_RENAMES = {
    "title": "Title",
    "artist": "Artist",
    "the genre of the track": "Genre",
    "year": "Year",
    "Beats.Per.Minute -The tempo of the song": "BPM",
    "Energy- The energy of a song - the higher the value, the more energtic": "Energy",
    "Danceability - The higher the value, the easier it is to dance to this song": "Danceability",
    "Loudness/dB - The higher the value, the louder the song": "Loudness",
    "Liveness - The higher the value, the more likely the song is a live recording": "Liveness",
    "Valence - The higher the value, the more positive mood for the song": "Valence",
    "Length - The duration of the song": "Length",
    "Acousticness - The higher the value the more acoustic the song is": "Acousticness",
    "Speechiness - The higher the value the more spoken word the song contains": "Speechiness",
    "Popularity- The higher the value the more popular the song is": "Popularity",
}
