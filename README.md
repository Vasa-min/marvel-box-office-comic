# After Endgame: a Marvel box office story

An interactive Python dashboard, designed as a comic book, on how the Marvel Cinematic Universe films have performed since *Iron Man* (2008). It finds new films and updates itself every week.

**The question:** is superhero fatigue real?

**The short answer:** Marvel's biggest films are as big as ever, but the typical film returns less on its budget. Since *Endgame*, four Spider-Man and Deadpool films have earned 51% of the money from 16 completed releases.

![Turning the pages](docs/page-turn.gif)

## Findings

As of 29 December 2026, with 39 films:

| Median film | Before Endgame (21) | After Endgame (16) | Change |
|---|---|---|---|
| Worldwide gross | $771M | $641M | -17% |
| Gross without Spider-Man and Deadpool | $743M | $454M | -39% |
| Gross ÷ budget | 4.3x | 2.9x | -32% |

- The fall in return on budget is the strongest result (95% bootstrap range -50% to -11%, permutation p = 0.03).
- The fall in gross alone could be chance (p = 0.58).
- 6 of 8 returning hero series earned less on their latest film than on their last one before *Endgame*.
- *Doomsday* had a record $365M domestic opening and the lowest critic score of all 39 films (39%).

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

Needs Python 3.11 or newer.

## How it stays up to date

`scripts/update_data.py` asks TMDB for new Marvel Cinematic Universe films and OMDb for their scores. GitHub Actions runs it every Monday, tests the result, and saves it only if the tests pass.

1. Get free keys from [TMDB](https://www.themoviedb.org/settings/api) and [OMDb](https://www.omdbapi.com/apikey.aspx).
2. On your PC, copy `.env.example` to `.env`, add the keys and run `python scripts/update_data.py`.
3. On GitHub, add the same two names under Settings > Secrets and variables > Actions.

Opening weekend, second weekend, audience score and CinemaScore have no free source. Type them into `data/manual.csv`. Everything else works without them. A new saga is one line in `data/sagas.csv`.

## How it is built

| Path | What it does |
|---|---|
| `app.py`, `pages/` | The Streamlit app, one file per page |
| `src/` | Shared calculations, statistics and chart styling |
| `src/art.py` | The comic artwork, drawn in code |
| `data/raw/` | Collected data, never edited |
| `data/corrections.csv` | Every change to the raw data, with a reason and a source |
| `scripts/update_data.py` | Finds new films and refreshes recent ones, into `data/auto.csv` |
| `data/manual.csv` | Details typed in by hand for new films |
| `scripts/prepare_data.py` | Builds `data/films.csv` from the files above |
| `tests/` | Checks the data and that every page runs (`pip install pytest`, then `pytest`) |

## Limits

- Gross is not profit and is not adjusted for inflation.
- Budgets are estimates. The Money page lets you switch between company filings and trade-press figures for the two films where they disagree.
- Rotten Tomatoes changed its main audience score in 2019, so audience scores before and after *Endgame* are not directly comparable.
- A film is left out of comparisons until its figures are checked at least 120 days after release.
- TMDB figures are entered by volunteers, so new totals can lag or differ from Box Office Mojo.
- The groups are small, so the results are evidence and not proof.

All characters and artwork are original. Independent student project. Not affiliated with Marvel or Disney.

This product uses the TMDB API but is not endorsed or certified by TMDB.

## Copyright

Copyright (c) 2026 Vasanth. All rights reserved. You are welcome to view this project, but please ask before reusing the code, design or artwork. See [LICENSE](LICENSE).

This is a non-commercial student project.
