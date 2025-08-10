from flask import Flask, render_template, request
from textblob import TextBlob
import json
import os
import random

app = Flask(__name__)

# --- Robust path to the JSON dataset (same folder as app.py) ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILENAME = "genres_authors.json"
JSON_PATH = os.path.join(BASE_DIR, JSON_FILENAME)

try:
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        genres_data = json.load(f)
except FileNotFoundError:
    print(f"ERROR: {JSON_FILENAME} not found at {JSON_PATH}. Using empty dataset.")
    genres_data = {}

# --- Small, safe mood detection using TextBlob (with light keyword boosts) ---
NEGATIVE_KEYWORDS = ["death", "ghost", "sorrow", "mourning", "grave", "dark"]
POSITIVE_KEYWORDS = ["joy", "love", "smile", "bright", "hope", "sunshine"]

def detect_mood(text: str) -> str:
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    # small keyword boosts to help short snippets
    t = text.lower()
    for w in NEGATIVE_KEYWORDS:
        if w in t:
            polarity -= 0.2
    for w in POSITIVE_KEYWORDS:
        if w in t:
            polarity += 0.2

    if polarity > 0.1:
        return "Positive"
    elif polarity < -0.1:
        return "Negative"
    else:
        return "Neutral"

# --- Keyword-based genre detection (fallbacks to scanning our JSON keys) ---
GENRE_KEYWORDS = {
    "fantasy": ["magic", "dragon", "wizard", "kingdom", "sword", "enchanted", "spell"],
    "mystery": ["detective", "murder", "clue", "investigate", "mystery", "sleuth"],
    "science fiction": ["spaceship", "robot", "alien", "future", "galaxy", "cyborg", "ai"],
    "romance": ["love", "heart", "kiss", "romance", "beloved", "passion"],
    "horror": ["ghost", "haunt", "blood", "scream", "nightmare", "monster"],
    "historical fiction": ["king", "queen", "empire", "war", "ancient", "revolution"],
    "thriller": ["secret", "conspiracy", "chase", "spy", "danger"],
    "poetry": ["verse", "poem", "sonnet", "ode", "stanza", "rhythm"],
    "drama": ["stage", "act", "scene", "play", "theatre", "dramatic"],
    "non-fiction": ["essay", "memoir", "biography", "history", "report", "journalism"]
}

def detect_genre(text: str) -> str:
    text_lower = text.lower()

    # 1) Quick keyword scoring from GENRE_KEYWORDS
    scores = {g: 0 for g in GENRE_KEYWORDS}
    for g, kws in GENRE_KEYWORDS.items():
        for kw in kws:
            if kw in text_lower:
                scores[g] += 1

    best = max(scores, key=scores.get)
    if scores[best] > 0:
        return best

    # 2) Fallback: try to match any genre key from the JSON (case-insensitive)
    for genre_key in genres_data.keys():
        if genre_key.lower() in text_lower:
            return genre_key.lower()

    # 3) No match
    return "general"

# --- Suggest authors and works (random sampling for variety) ---
def suggest_for_genre(genre: str, authors_n: int = 4, works_n: int = 4):
    key = genre.lower()
    if key in genres_data:
        authors = genres_data[key].get("authors", [])
        works = genres_data[key].get("works", [])
        sampled_authors = random.sample(authors, min(authors_n, len(authors))) if authors else []
        sampled_works = random.sample(works, min(works_n, len(works))) if works else []
        return sampled_authors, sampled_works
    return [], []

# --- Routes ---
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")  # empty form

@app.route("/analyze", methods=["POST"])
def analyze():
    # form field name must match index.html
    user_text = request.form.get("user_text", "").strip()
    if not user_text:
        return render_template("index.html", error="Please paste some text to analyze.")

    # compute
    mood = detect_mood(user_text)
    genre = detect_genre(user_text)
    authors, works = suggest_for_genre(genre)

    # render results
    return render_template(
        "result.html",
        text=user_text,
        mood=mood,
        genre=genre,
        authors=authors,
        works=works
    )

if __name__ == "__main__":
    # debug True while developing; set to False in production
    app.run(debug=True, host="0.0.0.0", port=5000)
