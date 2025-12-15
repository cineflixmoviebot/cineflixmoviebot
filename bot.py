# bot.py

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)
from config import TELEGRAM_BOT_TOKEN
from database import get_user, add_watched, add_like
from recommender import recommend_movie


# ====== OPTIONS ====== #

CATEGORIES = [
    ("🎬 Movies", "movie"),
    ("📺 Series", "series"),
    ("🎌 Anime", "anime"), # treated as TV in recommender
]

LANGUAGES = [
    "English", "Hindi", "Tamil", "Telugu", "Malayalam",
    "Kannada", "Japanese", "Korean", "Chinese", "Spanish",
    "French", "German", "Italian", "Russian", "Arabic",
    "Turkish", "Portuguese", "Thai", "Indonesian", "Filipino",
]

GENRES = [
    "Action", "Adventure", "Comedy", "Drama", "Horror",
    "Thriller", "Romance", "Sci-Fi", "Fantasy", "Mystery",
    "Crime", "Documentary", "Family", "Anime", "K-Drama",
    "Supernatural", "Time Travel", "Heist", "Psychological",
    "Historical",
]


# ====== HELPER ====== #

async def send_recommendation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Use current category/language/genre in user_data
    and send one recommendation with poster + buttons.
    """
    user = update.effective_user
    chat = update.effective_chat

    category = context.user_data.get("category")
    language = context.user_data.get("language")
    genre = context.user_data.get("genre")

    if not (category and language and genre):
        await chat.send_message("Please start again with /start.")
        return

    movie = recommend_movie(user.id, category, language, genre)

    if not movie:
        await chat.send_message("❌ No results found. Try again with another filter.")
        return

    movie_id = movie.get("id")
    title = movie.get("title") or movie.get("name") or "Unknown title"
    overview = movie.get("overview") or "No description available."
    rating = movie.get("vote_average", "N/A")

    year = "Unknown"
    if movie.get("release_date"):
        year = movie["release_date"][:4]
    elif movie.get("first_air_date"):
        year = movie["first_air_date"][:4]

    dub_text = movie.get("dub_status", "")
    poster_url = movie.get("poster_url")

    # Style A text
    caption = (
        f"🎬 **{title} ({year})**\n"
        f"⭐ Rating: {rating}/10\n"
        f"🌍 Language: {language}\n"
        f"🎭 Genre: {genre}\n"
    )
    if dub_text:
        caption += f"{dub_text}\n"
    caption += f"\n📖 {overview}"

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("❤️ Like", callback_data=f"like:{movie_id}"),
                InlineKeyboardButton("⏭ Next", callback_data=f"skip:{movie_id}"),
                InlineKeyboardButton("✔️ Watched", callback_data=f"watched:{movie_id}"),
            ]
        ]
    )

    if poster_url:
        await chat.send_photo(
            photo=poster_url,
            caption=caption,
            reply_markup=keyboard,
            parse_mode="Markdown",
        )
    else:
        await chat.send_message(
            text=caption,
            reply_markup=keyboard,
            parse_mode="Markdown",
        )

    # remember as already recommended
    add_watched(user.id, movie_id)


# ====== COMMAND HANDLERS ====== #

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Entry point: ask for category first."""
    user_id = update.effective_user.id
    get_user(user_id) # ensure user exists in DB

    keyboard = [
        [InlineKeyboardButton(label, callback_data=f"cat:{value}")]
        for (label, value) in CATEGORIES
    ]

    await update.message.reply_text(
        "👋 Welcome to CineFlix AI!\n\nWhat would you like to explore?",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ====== CALLBACK HANDLERS ====== #

async def handle_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    category_value = query.data.split(":", 1)[1] # movie / series / anime
    context.user_data["category"] = category_value

    # show language buttons (2 per row)
    rows = []
    for i in range(0, len(LANGUAGES), 2):
        row = [InlineKeyboardButton(LANGUAGES[i], callback_data=f"lang:{LANGUAGES[i]}")]
        if i + 1 < len(LANGUAGES):
            row.append(
                InlineKeyboardButton(
                    LANGUAGES[i + 1], callback_data=f"lang:{LANGUAGES[i + 1]}"
                )
            )
        rows.append(row)

    await query.edit_message_text(
        f"📌 Category selected: *{category_value.title()}*\n\nNow choose a language:",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode="Markdown",
    )


async def handle_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    language = query.data.split(":", 1)[1]
    context.user_data["language"] = language

    rows = []
    for i in range(0, len(GENRES), 2):
        row = [InlineKeyboardButton(GENRES[i], callback_data=f"genre:{GENRES[i]}")]
        if i + 1 < len(GENRES):
            row.append(
                InlineKeyboardButton(
                    GENRES[i + 1], callback_data=f"genre:{GENRES[i + 1]}"
                )
            )
        rows.append(row)

    await query.edit_message_text(
        f"🗣 Language selected: *{language}*\n\nNow choose a genre:",
        reply_markup=InlineKeyboardMarkup(rows),
        parse_mode="Markdown",
    )


async def handle_genre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    genre = query.data.split(":", 1)[1]
    context.user_data["genre"] = genre

    await query.edit_message_text("⏳ Fetching recommendation...")
    await send_recommendation(update, context)


async def handle_like(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = update.effective_user.id
    movie_id = int(query.data.split(":", 1)[1])

    add_like(user_id, movie_id)
    await query.answer("❤️ Saved to your likes!", show_alert=False)


async def handle_watched(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer("✔️ Marked as watched!", show_alert=False)


async def handle_skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await send_recommendation(update, context)


# ====== MAIN ====== #

def main():
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.add_handler(CallbackQueryHandler(handle_category, pattern=r"^cat:"))
    app.add_handler(CallbackQueryHandler(handle_language, pattern=r"^lang:"))
    app.add_handler(CallbackQueryHandler(handle_genre, pattern=r"^genre:"))
    app.add_handler(CallbackQueryHandler(handle_like, pattern=r"^like:"))
    app.add_handler(CallbackQueryHandler(handle_skip, pattern=r"^skip:"))
    app.add_handler(CallbackQueryHandler(handle_watched, pattern=r"^watched:"))

    print("🚀 CineFlix AI running...")
    app.run_polling()


if __name__ == "__main__":
    main()
