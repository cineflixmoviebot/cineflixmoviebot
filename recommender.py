# recommender.py

import random
import requests
from config import TMDB_API_KEY
from database import has_watched

TMDB_BASE = "https://api.themoviedb.org/3"

# 20 genres
GENRE_MAP = {
    "Action": 28,
    "Adventure": 12,
    "Comedy": 35,
    "Drama": 18,
    "Horror": 27,
    "Thriller": 53,
    "Romance": 10749,
    "Sci-Fi": 878,
    "Fantasy": 14,
    "Mystery": 9648,
    "Crime": 80,
    "Documentary": 99,
    "Family": 10751,
    "Anime": 16,
    "K-Drama": 18,
    "Supernatural": 14,
    "Time Travel": 878,
    "Heist": 80,
    "Psychological": 9648,
    "Historical": 36,
}

# 20 languages
LANG_CODE = {
    "English": "en",
    "Hindi": "hi",
    "Tamil": "ta",
    "Telugu": "te",
    "Malayalam": "ml",
    "Kannada": "kn",
    "Japanese": "ja",
    "Korean": "ko",
    "Chinese": "zh",
    "Spanish": "es",
    "French": "fr",
    "German": "de",
    "Italian": "it",
    "Russian": "ru",
    "Arabic": "ar",
    "Turkish": "tr",
    "Portuguese": "pt",
    "Thai": "th",
    "Indonesian": "id",
    "Filipino": "tl",
}


def _discover(category: str, language: str, genre: str):
    """
    Flexible TMDB search:
      1) language + genre
      2) genre-only
      3) language-only
      4) global popular
    """

    # Movies → discover/movie
    # Series/Anime → discover/tv
    endpoint = "discover/movie"
    if category.lower().startswith("series") or category.lower().startswith("anime"):
        endpoint = "discover/tv"

    base_params = {
        "api_key": TMDB_API_KEY,
        "sort_by": "popularity.desc",
        "vote_count.gte": 50,
    }

    queries = []

    # 1. language + genre
    params = base_params.copy()
    if language in LANG_CODE:
        params["with_original_language"] = LANG_CODE[language]
    if genre in GENRE_MAP:
        params["with_genres"] = GENRE_MAP[genre]
    queries.append(params)

    # 2. genre only
    params2 = base_params.copy()
    if genre in GENRE_MAP:
        params2["with_genres"] = GENRE_MAP[genre]
    queries.append(params2)

    # 3. language only
    params3 = base_params.copy()
    if language in LANG_CODE:
        params3["with_original_language"] = LANG_CODE[language]
    queries.append(params3)

    # 4. global popular
    queries.append(base_params.copy())

    url = f"{TMDB_BASE}/{endpoint}"

    for q in queries:
        try:
            resp = requests.get(url, params=q, timeout=10)
        except Exception:
            continue

        if resp.status_code != 200:
            continue

        results = resp.json().get("results", [])
        if results:
            return results

    return []


def _dub_status(movie: dict, language: str) -> str:
    """Very simple dub/sub guess based on original language."""
    original = movie.get("original_language")
    desired = LANG_CODE.get(language)

    if not desired:
        return "Unknown"

    if original == desired:
        return f"🔊 Original {language}"
    else:
        return "🎧 Dub/Sub likely available"


def recommend_movie(user_id: int, category: str, language: str, genre: str):
    """
    Return one movie/series that the user hasn't seen yet.
    """
    results = _discover(category, language, genre)
    random.shuffle(results)

    for movie in results:
        movie_id = movie.get("id")
        if not movie_id:
            continue

        # skip already shown titles
        if has_watched(user_id, movie_id):
            continue

        # attach dub info
        movie["dub_status"] = _dub_status(movie, language)

        # attach poster url
        poster_path = movie.get("poster_path")
        movie["poster_url"] = (
            f"https://image.tmdb.org/t/p/w500{poster_path}"
            if poster_path
            else None
        )

        return movie

    return None
