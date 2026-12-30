"""Find new MCU films and refresh the figures of films still earning.

TMDB finds the films and gives dates, budgets and worldwide gross.
OMDb gives the critic score and US/Canada gross.
Films older than Doomsday are finished and are never touched.

Needs TMDB_API_KEY and OMDB_API_KEY, from the environment or a .env file.
Run:  python scripts/update_data.py
"""
import os
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import prepare_data  # noqa: E402

MCU_KEYWORD = 180547      # TMDB's "Marvel Cinematic Universe" keyword
START = "2026-12-01"      # earlier films have finished their run
NOT_CINEMA = {"Documentary", "TV Movie"}
FIELDS = ["TMDB_ID", "IMDb_ID", "Movie_Name", "Release_Date", "Director", "Runtime_Min", "Production_Budget_USD",
          "Worldwide_Gross_USD", "Domestic_Gross_USD", "Critic_Score", "Checked_On"]


def load_keys():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if value.strip() and not name.strip().startswith("#"):
                os.environ.setdefault(name.strip(), value.strip().strip("\"'"))
    missing = [k for k in ("TMDB_API_KEY", "OMDB_API_KEY") if not os.environ.get(k)]
    if missing:
        sys.exit("Missing " + " and ".join(missing) + ". Add them to a .env file or to GitHub secrets.")


def get(url, params, headers=None):
    """GET as JSON. Errors never show the address, because it contains the key."""
    site = url.split("/")[2]
    try:
        reply = requests.get(url, params=params, headers=headers, timeout=30)
    except requests.RequestException as error:
        raise RuntimeError(f"Could not reach {site} ({type(error).__name__})") from None
    if reply.status_code != 200:
        raise RuntimeError(f"{site} answered with status {reply.status_code}")
    return reply.json()


def tmdb(path, **params):
    key = os.environ["TMDB_API_KEY"]
    headers = {"Authorization": f"Bearer {key}"} if key.startswith("eyJ") else None
    if headers is None:
        params["api_key"] = key
    return get(f"https://api.themoviedb.org/3/{path}", params, headers)


def omdb(imdb_id):
    return get("https://www.omdbapi.com/", {"i": imdb_id, "apikey": os.environ["OMDB_API_KEY"]})


def number(text):
    digits = re.sub(r"[^\d.]", "", str(text or ""))
    return float(digits) if digits else None


def discover():
    page, found = 1, []
    while True:
        reply = tmdb("discover/movie", with_keywords=MCU_KEYWORD, sort_by="primary_release_date.asc", page=page,
                     **{"primary_release_date.gte": START})
        found += [film["id"] for film in reply["results"]]
        if page >= reply["total_pages"]:
            return found
        page += 1


def fetch(film_id, today):
    """One film as a row, or None if it is not a Marvel Studios cinema film."""
    d = tmdb(f"movie/{film_id}", append_to_response="credits,external_ids")
    made_by = {c["name"] for c in d.get("production_companies", [])}
    genres = {g["name"] for g in d.get("genres", [])}
    if "Marvel Studios" not in made_by or genres & NOT_CINEMA or d.get("status") == "Canceled" or not d.get("release_date"):
        return None
    if 0 < (d.get("runtime") or 0) < 60:
        return None
    imdb_id = d.get("external_ids", {}).get("imdb_id") or d.get("imdb_id")
    row = {
        "TMDB_ID": film_id, "IMDb_ID": imdb_id, "Movie_Name": d["title"], "Release_Date": d["release_date"],
        "Director": " and ".join(c["name"] for c in d.get("credits", {}).get("crew", []) if c["job"] == "Director") or None,
        "Runtime_Min": d.get("runtime") or None,
        # TMDB uses 0 for unknown, and small numbers are placeholders
        "Production_Budget_USD": d["budget"] if d.get("budget", 0) >= 10e6 else None,
        "Worldwide_Gross_USD": d["revenue"] if d.get("revenue", 0) >= 10e6 else None,
        "Checked_On": today.isoformat(),
    }
    if imdb_id and d["release_date"] <= today.isoformat():
        extra = omdb(imdb_id)
        if extra.get("Response") == "True":
            scores = {r["Source"]: r["Value"] for r in extra.get("Ratings", [])}
            row["Critic_Score"] = number(scores.get("Rotten Tomatoes"))
            row["Domestic_Gross_USD"] = number(extra.get("BoxOffice"))
    return row


def words(title):
    return set(re.findall(r"[a-z0-9]+", title.lower())) - {"untitled", "the", "film", "movie", "project", "marvel"}


def find_match(row, table):
    """The saved row for this film. Titles and dates of unreleased films can change."""
    for field in ("TMDB_ID", "IMDb_ID"):
        if pd.notna(row.get(field)):
            hit = table.index[table[field].astype(str) == str(row[field])]
            if len(hit):
                return hit[0]
    for i, old in table[table.TMDB_ID.isna()].iterrows():
        a, b = words(old.Movie_Name), words(row["Movie_Name"])
        if a and b and (a <= b or b <= a):
            return i
    return None


def merge(old, new):
    """Newer values win, but a blank never replaces a figure and a gross never goes down."""
    out = dict(old)
    for field, value in new.items():
        if value is None or pd.isna(value):
            continue
        if field.endswith("Gross_USD") and pd.notna(old.get(field)) and value < old[field]:
            continue
        out[field] = value
    return out


def guess(title, known):
    """First guess for a new film. Edit data/manual.csv if it is wrong."""
    if title.startswith("Avengers"):
        return "Ensemble", "Avengers team-up"
    for series in sorted(known, key=len, reverse=True):
        if series.lower() in title.lower():
            return series, "Sequel"
    return title.split(":")[0], "New property"


def update(today=None):
    today = today or date.today()
    data = prepare_data.DATA
    auto = pd.read_csv(data / "auto.csv", dtype={"TMDB_ID": "Int64"}).astype(object)
    manual = pd.read_csv(data / "manual.csv").astype(object)
    history = pd.read_csv(data / "history.csv")
    known = set(prepare_data.build()[0].Series) - {"Ensemble"}
    notes = []

    # Fetch everything before saving anything, so a failed run changes nothing
    rows = [row for row in (fetch(i, today) for i in discover()) if row]
    for row in rows:
        i = find_match(row, auto)
        if i is None:
            auto.loc[len(auto)] = {f: row.get(f) for f in FIELDS}
            series, kind = guess(row["Movie_Name"], known)
            manual.loc[len(manual)] = {"Movie_Name": row["Movie_Name"], "Series": series, "Movie_Type": kind}
            notes.append(f"New film: {row['Movie_Name']} ({row['Release_Date']})")
        else:
            old = auto.loc[i].to_dict()
            new = merge(old, row)
            if new["Movie_Name"] != old["Movie_Name"]:
                manual.loc[manual.Movie_Name == old["Movie_Name"], "Movie_Name"] = new["Movie_Name"]
                notes.append(f"Renamed: {old['Movie_Name']} is now {new['Movie_Name']}")
            if new["Release_Date"] != old["Release_Date"]:
                notes.append(f"New date: {new['Movie_Name']} moves to {new['Release_Date']}")
            auto.loc[i] = [new.get(f) for f in FIELDS]

    for r in auto[auto.Worldwide_Gross_USD.notna()].itertuples():
        past = history[history.Movie_Name == r.Movie_Name].Worldwide_Gross_USD
        if past.empty or r.Worldwide_Gross_USD > past.max():
            history.loc[len(history)] = [today.isoformat(), r.Movie_Name, int(r.Worldwide_Gross_USD)]
            notes.append(f"{r.Movie_Name}: ${r.Worldwide_Gross_USD / 1e6:,.0f}M worldwide")

    auto.sort_values("Release_Date").to_csv(data / "auto.csv", index=False)
    manual.to_csv(data / "manual.csv", index=False)
    history.to_csv(data / "history.csv", index=False)
    prepare_data.save()
    return notes


if __name__ == "__main__":
    load_keys()
    try:
        changes = update()
    except RuntimeError as error:
        sys.exit(f"Update stopped, nothing was changed. {error}")
    print("\n".join(changes) or "Checked. No new figures.")
