"""Loading and the calculations every page shares."""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

PRE, POST = "Pre-Endgame", "Post-Endgame"
STARS = ["Spider-Man", "Deadpool"]
RULE = 2.5  # rough industry break-even multiple


@st.cache_data
def _read(path, changed, dates):
    return pd.read_csv(path, encoding="utf-8-sig", parse_dates=list(dates))


def load_table(name, dates=()):
    folder = os.environ.get("MARVEL_DATA") or Path(__file__).resolve().parents[1] / "data"
    path = Path(folder) / name
    return _read(str(path), path.stat().st_mtime_ns, tuple(dates))  # re-read when the file changes


def load_films():
    films = load_table("films.csv", ["Release_Date", "Checked_On"])
    return films.assign(MCU_Phase=films.MCU_Phase.astype("Int64"))


def day(value):
    return f"{value.day} {value:%B %Y}"


def join(names):
    names = list(names)
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def running_note(films):
    """Sentence naming films still in cinemas, or nothing."""
    names = list(films[films.In_Release].Movie_Name)
    if not names:
        return ""
    return f"{join(names)} {'is' if len(names) == 1 else 'are'} still earning, so left out of the comparisons."


def finished(films):
    """Films with a complete run."""
    return films[~films.In_Release]


def era(films, name):
    return finished(films)[lambda d: d.Endgame_Era == name]


def without_stars(films):
    return films[~films.Series.isin(STARS)]


def usd(value):
    return f"${value / 1e9:.2f}B" if abs(value) >= 1e9 else f"${value / 1e6:,.0f}M"


@st.cache_data
def compare_medians(before, after, runs=10_000, seed=7):
    """Change in median from before to after: 95% bootstrap interval and
    two-sided permutation p-value."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(before, float), np.asarray(after, float)
    a, b = a[~np.isnan(a)], b[~np.isnan(b)]
    observed = np.median(b) / np.median(a) - 1
    boot = (np.median(rng.choice(b, (runs, len(b))), axis=1)
            / np.median(rng.choice(a, (runs, len(a))), axis=1) - 1)
    pool = np.tile(np.concatenate([a, b]), (runs, 1))
    pool = rng.permuted(pool, axis=1)
    gap = np.median(pool[:, len(a):], axis=1) - np.median(pool[:, :len(a)], axis=1)
    p = (np.sum(np.abs(gap) >= abs(np.median(b) - np.median(a)) - 1e-9) + 1) / (runs + 1)
    low, high = np.percentile(boot, [2.5, 97.5])
    return {"before": np.median(a), "after": np.median(b), "change": observed,
            "low": low, "high": high, "p": p, "n_before": len(a), "n_after": len(b)}


def returning_series(films):
    """Last film before Endgame against the latest film, per hero series."""
    rows = []
    done = finished(films).sort_values("Release_Date")
    for name, group in done[done.Series != "Ensemble"].groupby("Series"):
        old, new = group[group.Endgame_Era == PRE], group[group.Endgame_Era == POST]
        if len(old) and len(new):
            o, n = old.iloc[-1], new.iloc[-1]
            rows.append({"Series": name, "Old_Film": o.Movie_Name, "New_Film": n.Movie_Name,
                         "Old": o.Worldwide_Gross_USD, "New": n.Worldwide_Gross_USD})
    out = pd.DataFrame(rows)
    out["Change"] = out.New / out.Old - 1
    return out.sort_values("Change")
