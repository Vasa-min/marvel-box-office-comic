"""Build data/films.csv and data/upcoming.csv.

Films up to Doomsday come from data/raw, which is never edited. Changes to them
are listed in data/corrections.csv with a reason and a source.
Later films come from data/auto.csv (written by update_data.py) and
data/manual.csv (figures no free service offers, typed in by hand).

Run:  python scripts/prepare_data.py
"""
import os
from pathlib import Path

import pandas as pd

DATA = Path(os.environ.get("MARVEL_DATA") or Path(__file__).resolve().parents[1] / "data")
RUN_DAYS = 120  # a film counts as finished once its figures are checked this long after release
SERIES = {"Shuri": "Black Panther", "Deadpool and Wolverine": "Deadpool"}


def read(name):
    return pd.read_csv(DATA / "raw" / name, encoding="utf-8-sig")


def build():
    films = read("Dim_Movie.csv").drop(columns=["Franchise", "Genre", "Runtime_Min", "Missing_Reason"])
    money = read("Fact_Performance.csv").drop(columns=["Source_ID", "Conflict_Flag", "Note"])
    ratings = read("Fact_Ratings.csv")

    films = films.merge(money, on="Movie_ID", validate="1:1")
    films = films.merge(pd.read_csv(DATA / "runtimes.csv")[["Movie_ID", "Runtime_Min"]], on="Movie_ID", validate="1:1")

    scores = ratings.assign(key=ratings.Rating_Source + "|" + ratings.Rating_Type).pivot(
        index="Movie_ID", columns="key", values="Score_0_100")
    films["Critic_Score"] = films.Movie_ID.map(scores["Rotten Tomatoes|Critic"])
    films["Audience_Score"] = films.Movie_ID.map(scores["Rotten Tomatoes|Audience"])
    grades = ratings[ratings.Rating_Source == "CinemaScore"].set_index("Movie_ID").Grade
    films["CinemaScore"] = films.Movie_ID.map(grades)

    films = films.set_index("Movie_ID")
    # Trade-press budgets, kept so the dashboard can show how much the choice matters
    films["Budget_Press_USD"] = films.Budget_Alt_USD.fillna(films.Production_Budget_USD)
    for fix in pd.read_csv(DATA / "corrections.csv").itertuples():
        films.loc[fix.Movie_ID, fix.Field] = fix.New_Value
    films = films.reset_index()

    films["Series"] = films.Lead_Character.replace(SERIES)
    films, waiting = add_later_films(films)

    films["In_Release"] = (films.Checked_On - films.Release_Date).dt.days < RUN_DAYS
    films["Multiple"] = films.Worldwide_Gross_USD / films.Production_Budget_USD
    films["Multiple_Press"] = films.Worldwide_Gross_USD / films.Budget_Press_USD
    films["Score_Gap"] = films.Audience_Score - films.Critic_Score
    films["International_Share"] = 1 - films.Domestic_Gross_USD / films.Worldwide_Gross_USD
    films["Saga"] = saga_of(films.Release_Date)
    waiting["Saga"] = saga_of(waiting.Release_Date)
    keep = [c for c in films if "_Alt_" not in c and c not in ("Lead_Character", "Release_Year")]
    return films[keep].sort_values("Release_Date"), waiting


def saga_of(dates):
    sagas = pd.read_csv(DATA / "sagas.csv", parse_dates=["First_Release"]).sort_values("First_Release")
    return [sagas[sagas.First_Release <= d].Saga.iloc[-1] for d in dates]


def add_later_films(films):
    """Refresh films in auto.csv, add new ones, and set aside those with no box office yet."""
    films["Release_Date"] = pd.to_datetime(films.Release_Date)
    films["Checked_On"] = pd.to_datetime("2026-12-29")
    films["Second_Weekend_Domestic_USD"] = float("nan")
    later = pd.read_csv(DATA / "auto.csv", parse_dates=["Release_Date", "Checked_On"]).merge(
        pd.read_csv(DATA / "manual.csv"), on="Movie_Name", how="left", validate="1:1")
    later["Budget_Press_USD"] = later.Production_Budget_USD
    later["Endgame_Era"], later["COVID_Flag"] = "Post-Endgame", "No"

    out = later.Worldwide_Gross_USD.notna()
    ready, waiting = later[out].copy(), later[~out].copy()
    films = films.set_index("IMDb_ID")
    same = ready.IMDb_ID.isin(films.index)
    shared = [c for c in films if c in ready]
    for row in ready[same].to_dict("records"):
        for field in shared:
            if pd.notna(row[field]):
                films.loc[row["IMDb_ID"], field] = row[field]
    films = films.reset_index()
    new = ready[~same].sort_values("Release_Date").copy()
    new["Movie_ID"] = [f"M{len(films) + n:02}" for n in range(1, len(new) + 1)]
    if len(new):
        films = pd.concat([films, new[[c for c in films if c in new]]], ignore_index=True)
    waiting = waiting[["Movie_Name", "Release_Date", "Director", "MCU_Phase", "Series", "Movie_Type", "Checked_On"]]
    return films, waiting.sort_values("Release_Date").reset_index(drop=True)


def save():
    films, waiting = build()
    films.to_csv(DATA / "films.csv", index=False)
    waiting.to_csv(DATA / "upcoming.csv", index=False)
    return films, waiting


if __name__ == "__main__":
    films, waiting = save()
    print(f"Wrote {len(films)} films and {len(waiting)} upcoming")
