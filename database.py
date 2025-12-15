# database.py

from pymongo import MongoClient
from config import MONGO_URI, DB_NAME


# Connect once, reuse everywhere
client = MongoClient(MONGO_URI)
db = client[DB_NAME]
USERS = db["users"]


def get_user(user_id: int):
    """
    Return user document; create if missing.
    """
    user = USERS.find_one({"user_id": user_id})
    if not user:
        user = {
            "user_id": user_id,
            "watched": [],      # list of TMDB ids already recommended
            "likes": [],        # list of liked TMDB ids
            "ratings": {},      # movie_id -> rating (not used yet, but ready)
        }
        USERS.insert_one(user)
    return user


def has_watched(user_id: int, movie_id: int) -> bool:
    """
    Has this movie already been recommended to this user?
    """
    return USERS.find_one({"user_id": user_id, "watched": movie_id}) is not None


def add_watched(user_id: int, movie_id: int):
    """
    Mark a movie as already shown to this user.
    """
    USERS.update_one(
        {"user_id": user_id},
        {"$addToSet": {"watched": movie_id}},
        upsert=True,
    )


def add_like(user_id: int, movie_id: int):
    """
    Save that the user liked this movie.
    """
    USERS.update_one(
        {"user_id": user_id},
        {"$addToSet": {"likes": movie_id}},
        upsert=True,
    )


def add_rating(user_id: int, movie_id: int, rating: int):
    """
    Optional 1–5 star rating.
    Not used in the bot yet, but you can use it later.
    """
    USERS.update_one(
        {"user_id": user_id},
        {"$set": {f"ratings.{movie_id}": rating}},
        upsert=True,
    )
