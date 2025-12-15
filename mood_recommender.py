#!/usr/bin/env python3
"""
Mood-Based Music Recommender (Local Version)

Requirements:
 - Python 3.7+
 - A local CSV file named `songs.csv` in same folder, with columns:
     filename,title,artist,moods
   where `filename` is a path to the audio file (relative or absolute)
   and `moods` is a semicolon-separated list like "happy;energetic"

Usage:
  python mood_recommender.py
"""

import csv
import os
import sys
import platform
from difflib import get_close_matches

# ---- Configuration: common mood keywords and synonyms ----
MOOD_SYNONYMS = {
    "happy": ["happy", "joyful", "glad", "cheerful", "excited", "elated"],
    "sad": ["sad", "down", "blue", "depressed", "melancholy", "lonely"],
    "energetic": ["energetic", "energetic", "amped", "active", "peppy", "excited"],
    "calm": ["calm", "relaxed", "chill", "peaceful", "soothing"],
    "romantic": ["romantic", "love", "loving", "romance", "passionate"],
    "angry": ["angry", "mad", "furious", "annoyed", "irritated"],
    "nostalgic": ["nostalgic", "nostalgia", "reminiscent"],
    "study": ["study", "focus", "concentrate", "productive", "instrumental"],
    "party": ["party", "dance", "club", "turnup"],
    "sleep": ["sleep", "sleepy", "rest", "bedtime", "drowse"],
}

# Inverse mapping for fast lookup
KEYWORD_TO_MOOD = {}
for mood, keys in MOOD_SYNONYMS.items():
    for k in keys:
        KEYWORD_TO_MOOD[k.lower()] = mood

# ---- Helpers ----
def normalize_text(s: str) -> str:
    return s.strip().lower()

def detect_moods_from_text(text: str, max_matches: int = 2):
    """
    Very simple keyword + fuzzy matching to detect one or multiple moods
    from user-provided text.
    Returns list of detected mood keys (from MOOD_SYNONYMS keys).
    """
    text = normalize_text(text)
    words = [w.strip(".,!?;:()[]'\"") for w in text.split()]
    found = []
    # direct keyword matches
    for w in words:
        if w in KEYWORD_TO_MOOD:
            mood = KEYWORD_TO_MOOD[w]
            if mood not in found:
                found.append(mood)
    # if nothing found, try fuzzy match against keywords
    if not found:
        candidates = set(KEYWORD_TO_MOOD.keys())
        combined = " ".join(words)
        # try get_close_matches based on whole input
        close = get_close_matches(combined, candidates, n=max_matches, cutoff=0.6)
        for c in close:
            mood = KEYWORD_TO_MOOD[c]
            if mood not in found:
                found.append(mood)
    # fallback: try fuzzy for individual words
    if not found:
        for w in words:
            close = get_close_matches(w, list(KEYWORD_TO_MOOD.keys()), n=1, cutoff=0.7)
            if close:
                mood = KEYWORD_TO_MOOD[close[0]]
                if mood not in found:
                    found.append(mood)
            if len(found) >= max_matches:
                break
    # final fallback: include 'calm' as neutral if still nothing
    if not found:
        found = ["calm"]
    return found

def load_songs(csv_path="songs.csv"):
    """
    Load songs CSV with columns: filename,title,artist,moods
    moods should be semicolon separated values (e.g. "happy;energetic")
    Returns a list of dictionaries.
    """
    songs = []
    if not os.path.exists(csv_path):
        print(f"ERROR: {csv_path} not found. Create a songs.csv (see README).")
        return songs

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            file_path = row.get("filename", "").strip()
            title = row.get("title", "").strip() or os.path.basename(file_path)
            artist = row.get("artist", "").strip()
            moods_field = row.get("moods", "").strip().lower()
            moods = [m.strip() for m in moods_field.replace(",", ";").split(";") if m.strip()]
            songs.append({
                "filename": file_path,
                "title": title,
                "artist": artist,
                "moods": moods
            })
    return songs

def recommend_songs_for_moods(songs, moods, limit=10):
    """
    Rank songs by how many mood-tags match (simple scoring),
    then return up to `limit` songs.
    """
    scored = []
    moods_set = set(moods)
    for s in songs:
        song_moods = set(s.get("moods", []))
        score = len(song_moods & moods_set)
        # small bonus if any mood equals exactly the first detected mood
        if moods and moods[0] in song_moods:
            score += 0.1
        if score > 0:
            scored.append((score, s))
    # sort by score desc, then title
    scored.sort(key=lambda x: (-x[0], x[1]["title"].lower()))
    return [s for _, s in scored[:limit]]

def open_file_with_default_app(path):
    """
    Opens a file using the OS default application (cross-platform).
    """
    if not os.path.exists(path):
        print("File not found:", path)
        return False
    try:
        if platform.system() == "Windows":
            os.startfile(os.path.abspath(path))
        elif platform.system() == "Darwin":  # macOS
            import subprocess
            subprocess.run(["open", os.path.abspath(path)])
        else:  # linux variants
            import subprocess
            subprocess.run(["xdg-open", os.path.abspath(path)])
        return True
    except Exception as e:
        print("Failed to open file:", e)
        return False

def pretty_print_recommendations(recs):
    if not recs:
        print("\nNo matching songs found for that mood.\n")
        return
    print("\nRecommended songs:")
    print("------------------")
    for i, s in enumerate(recs, start=1):
        title = s["title"]
        artist = s["artist"] or "Unknown Artist"
        moods = ", ".join(s["moods"]) or "None"
        print(f"{i}. {title} — {artist}  [{moods}]")
    print()

# ---- Main CLI ----
def main():
    print("=== Mood-Based Music Recommender (Local) ===")
    songs = load_songs()
    if not songs:
        print("\nNo songs loaded. Please create `songs.csv` in this folder and add at least a few entries.")
        print("See README or sample below. Exiting.")
        return

    while True:
        print("\nChoose input mode:")
        print("  1) Type how you feel (recommended)")
        print("  2) Enter mood keyword directly (e.g. happy, sad, calm)")
        print("  3) List available song moods")
        print("  4) Quit")
        choice = input("Your choice [1-4]: ").strip()

        if choice == "4":
            print("Bye 👋")
            break
        if choice == "3":
            all_moods = set(m for s in songs for m in s.get("moods", []))
            if all_moods:
                print("\nAll moods in your library:")
                print(", ".join(sorted(all_moods)))
            else:
                print("\nNo moods tagged in your songs yet.")
            continue

        if choice == "2":
            user_m = input("Enter mood keyword (single): ").strip()
            detected = detect_moods_from_text(user_m, max_matches=1)
        else:
            user_text = input("Tell me how you feel (a sentence or words):\n> ")
            detected = detect_moods_from_text(user_text, max_matches=2)

        print(f"\nDetected mood(s): {', '.join(detected)}")

        recs = recommend_songs_for_moods(songs, detected, limit=10)
        pretty_print_recommendations(recs)

        if not recs:
            again = input("Try again? (y/n): ").strip().lower()
            if again != "y":
                break
            else:
                continue

        # Play or open a selection
        while True:
            sel = input("Enter song number to open/play (or 'a' to open all, 'b' go back): ").strip().lower()
            if sel == "b":
                break
            if sel == "a":
                for s in recs:
                    path = s["filename"]
                    print("Opening:", path)
                    open_file_with_default_app(path)
                continue
            if sel.isdigit():
                idx = int(sel) - 1
                if 0 <= idx < len(recs):
                    path = recs[idx]["filename"]
                    print("Opening:", path)
                    open_file_with_default_app(path)
                else:
                    print("Invalid number.")
            else:
                print("Invalid input. Type a number, 'a', or 'b'.")

        cont = input("Do you want another recommendation? (y/n): ").strip().lower()
        if cont != "y":
            print("See you later 🎧")
            break

if __name__ == "__main__":
    main()
