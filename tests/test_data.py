import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.prepare_data import build  # noqa: E402

films, waiting = build()
PAGES = sorted(p.name for p in (ROOT / "pages").glob("*.py"))


def test_saved_file_is_current():
    saved = pd.read_csv(ROOT / "data/films.csv")
    assert list(saved.Movie_Name) == list(films.Movie_Name)
    assert (saved.Worldwide_Gross_USD.values == films.Worldwide_Gross_USD.values).all()


def test_one_row_per_film():
    assert len(films) >= 39
    assert films.Movie_ID.is_unique and films.Movie_Name.is_unique
    assert not set(films.Movie_Name) & set(waiting.Movie_Name)


def test_nothing_missing_for_the_original_films():
    assert not films.sort_values("Movie_ID").head(38).drop(columns="Second_Weekend_Domestic_USD").isna().any().any()


def test_money_makes_sense():
    known = films.dropna(subset=["Domestic_Gross_USD"])
    assert (known.Domestic_Gross_USD < known.Worldwide_Gross_USD).all()
    known = known.dropna(subset=["Opening_Weekend_Domestic_USD"])
    assert (known.Opening_Weekend_Domestic_USD <= known.Domestic_Gross_USD).all()


def test_scores_in_range():
    assert films[["Critic_Score", "Audience_Score"]].stack().between(0, 100).all()


@pytest.mark.parametrize("page", PAGES)
def test_page_runs(page):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.switch_page(f"pages/{page}").run()
    assert not app.exception
