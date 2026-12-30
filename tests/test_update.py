"""Runs the updater against made-up replies from TMDB and OMDb, in a temporary folder.

The 2028 figures below are invented for testing. They never reach the real data.
"""
import shutil
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import prepare_data, update_data  # noqa: E402

PAGES = sorted(p.name for p in (ROOT / "pages").glob("*.py"))


def film(title, day, budget=0, revenue=0, imdb=None, company="Marvel Studios", genre="Action", runtime=140):
    return {"title": title, "release_date": day, "budget": budget, "revenue": revenue, "runtime": runtime, "status": "Released",
            "production_companies": [{"name": company}], "genres": [{"name": genre}], "external_ids": {"imdb_id": imdb},
            "credits": {"crew": [{"job": "Director", "name": "Test Director"}]}}


WORLD = {
    1: film("Avengers: Doomsday", "2026-12-18", 400e6, 2.1e9, "tt21357150"),
    2: film("Avengers: Secret Wars", "2027-12-17", 400e6, 2.4e9, "tt90000002"),
    3: film("The X-Men", "2028-05-12", 0, 0.7e9, "tt90000003"),       # renamed, moved, budget unknown
    4: film("Ghost Rider", "2028-07-28"),
    5: film("Spider-Man: Test Title", "2028-11-10"),                    # never seen before
    6: film("Making of Secret Wars", "2028-01-01", genre="Documentary"),
    7: film("Someone Else's Film", "2028-01-01", company="Another Studio"),
}


@pytest.fixture
def world(tmp_path, monkeypatch):
    data = tmp_path / "data"
    shutil.copytree(ROOT / "data", data)
    monkeypatch.setenv("MARVEL_DATA", str(data))
    monkeypatch.setattr(prepare_data, "DATA", data)

    def tmdb(path, **_):
        if path == "discover/movie":
            return {"results": [{"id": i} for i in WORLD], "total_pages": 1}
        return WORLD[int(path.split("/")[1])]

    monkeypatch.setattr(update_data, "tmdb", tmdb)
    monkeypatch.setattr(update_data, "omdb", lambda _: {
        "Response": "True", "BoxOffice": "N/A", "Ratings": [{"Source": "Rotten Tomatoes", "Value": "70%"}]})
    return data


def test_new_films_arrive(world):
    update_data.update(date(2028, 6, 1))
    films = pd.read_csv(world / "films.csv").set_index("Movie_Name")
    waiting = pd.read_csv(world / "upcoming.csv")
    assert films.loc["Avengers: Doomsday", "Worldwide_Gross_USD"] == 2.1e9
    assert not films.loc["Avengers: Doomsday", "In_Release"]      # run is over, so it joins the comparisons
    assert films.loc["Avengers: Secret Wars", "Saga"] == "Multiverse Saga"
    assert films.loc["The X-Men", "Saga"] == "Mutant Saga"
    assert films.loc["The X-Men", "In_Release"] and pd.isna(films.loc["The X-Men", "Multiple"])
    assert "X-Men" not in films.index and len(films) == 41
    new = waiting.set_index("Movie_Name").loc["Spider-Man: Test Title"]
    assert new.Series == "Spider-Man" and new.Movie_Type == "Sequel"
    assert not {"Making of Secret Wars", "Someone Else's Film"} & set(waiting.Movie_Name)


def test_running_twice_changes_nothing(world):
    update_data.update(date(2028, 6, 1))
    first = (world / "films.csv").read_text()
    assert update_data.update(date(2028, 6, 1)) == []
    assert (world / "films.csv").read_text() == first


def test_lower_or_blank_figures_are_ignored(world, monkeypatch):
    monkeypatch.setitem(WORLD, 1, film("Avengers: Doomsday", "2026-12-18", 0, 5e8, "tt21357150"))
    update_data.update(date(2027, 1, 4))
    row = pd.read_csv(world / "films.csv").set_index("Movie_Name").loc["Avengers: Doomsday"]
    assert row.Worldwide_Gross_USD == 1542781225 and row.Production_Budget_USD == 400e6


def test_failed_update_changes_nothing(world, monkeypatch):
    before = {p.name: p.read_text() for p in world.glob("*.csv")}

    def broken(*_, **__):
        raise RuntimeError("api.themoviedb.org answered with status 401")

    monkeypatch.setattr(update_data, "tmdb", broken)
    with pytest.raises(RuntimeError):
        update_data.update(date(2028, 6, 1))
    assert before == {p.name: p.read_text() for p in world.glob("*.csv")}


@pytest.mark.parametrize("when", [date(2028, 6, 1), date(2028, 12, 1)])
@pytest.mark.parametrize("page", PAGES)
def test_pages_run_with_future_films(world, page, when):
    update_data.update(when)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert "The X-Men" in app.caption[0].value    # really reading the simulated data
    app.switch_page(f"pages/{page}").run()
    assert not app.exception
