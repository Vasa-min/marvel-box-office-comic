import streamlit as st

from src.data import POST, PRE, RULE, day, era, load_films, load_table, running_note
from src.theme import header

films = load_films()
last = films.iloc[-1]
header("Where the numbers come from", f"{len(films)} Marvel Cinematic Universe films, from Iron Man (2008) to {last.Movie_Name} "
       f"({last.Release_Date.year}). Figures checked {day(films.Checked_On.max())}.")
st.subheader("Choices that affect the results", anchor=False)
st.markdown(f"""
- **Before and after Endgame.** *Avengers: Endgame* belongs to neither side, so one giant film doesn't tilt the comparison.
- **Medians, not averages.** A few billion-dollar films pull the average up. The median shows the typical film.
- **Films still earning are left out of comparisons** for their first 120 days. {running_note(films)}
- **Gross is not profit.** Cinemas keep a share, and marketing isn't in the budget. The {RULE}x mark is a rule of thumb.
- **No inflation adjustment.** Ticket prices have risen since 2008, so the real fall is larger than shown.
- **Budgets are estimates.** Public filings exist for only some films. For the two used here, they show far higher costs than the press reported.
- **Small groups.** {len(era(films, PRE))} completed films before and {len(era(films, POST))} after. The ranges on the Overview page show the uncertainty.
""")
st.subheader("How new films arrive", anchor=False)
st.markdown("""
Each week a script asks TMDB for new Marvel Cinematic Universe films and refreshes the ones still earning. OMDb adds critic scores
and US and Canada grosses. Opening weekends, audience scores and CinemaScore grades have no free source, so they are added by hand.
Films up to *Brand New Day* are frozen at their checked figures. TMDB figures are entered by volunteers, so new totals can lag or differ from Box Office Mojo.
""")
wanted = {"Production_Budget_USD": "budget", "Opening_Weekend_Domestic_USD": "opening weekend", "Domestic_Gross_USD": "US and Canada gross",
          "Critic_Score": "critic score", "Audience_Score": "audience score", "CinemaScore": "CinemaScore"}
gaps = [f"- **{f['Movie_Name']}:** {', '.join(n for c, n in wanted.items() if c in blank)}"
        for f in films.to_dict("records") if (blank := {c for c in wanted if f[c] != f[c]})]
if gaps:
    st.markdown("Still missing:\n" + "\n".join(gaps))
st.subheader("Corrections made to the raw data", anchor=False)
st.dataframe(load_table("corrections.csv"), hide_index=True, width="stretch", column_config={
    "Movie_ID": "Film ID", "New_Value": st.column_config.NumberColumn("Value used", format="dollar"), "Source_URL": st.column_config.LinkColumn("Source", display_text=r"https?://(?:www\.)?([^/]+)", width="small"),
    "Reason": st.column_config.TextColumn(width=620), "Checked_On": "Checked"})
st.subheader("Sources", anchor=False)
st.dataframe(load_table("raw/Dim_Source.csv")[["Source_Name", "URL", "Collected_On", "Evidence_Class"]], hide_index=True, width="stretch",
             column_config={"Source_Name": "Source", "URL": st.column_config.LinkColumn("Link", display_text=r"https?://(?:www\.)?([^/]+)", width="small"), "Collected_On": "Collected", "Evidence_Class": "Quality note"})
st.markdown("Critic scores were checked against the [official Rotten Tomatoes ranking]"
            "(https://editorial.rottentomatoes.com/guide/all-marvel-cinematic-universe-movies-ranked/) on 29 December 2026. All 39 films released by then matched. "
            "Audience scores have not been checked there.")
st.caption("This product uses the TMDB API but is not endorsed or certified by TMDB.")
st.caption("Independent student project. Not affiliated with Marvel or Disney.")
