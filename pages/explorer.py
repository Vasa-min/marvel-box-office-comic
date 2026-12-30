import streamlit as st

from src.data import load_films
from src.theme import ERA_LABEL, header

films = load_films()
header("Every film, side by side", "Filter the list, sort any column, or download what you see.")
a, b, c, e = st.columns(4)
eras = a.multiselect("Era", list(ERA_LABEL.values()), placeholder="All eras")
series = b.multiselect("Hero", sorted(films.Series.unique()), placeholder="All heroes")
phases = c.multiselect("Phase", sorted(films.MCU_Phase.dropna().unique()), placeholder="All phases")
sagas = e.multiselect("Saga", list(films.Saga.unique()), placeholder="All sagas")

d = films.assign(Era=films.Endgame_Era.map(ERA_LABEL))
if eras:
    d = d[d.Era.isin(eras)]
if series:
    d = d[d.Series.isin(series)]
if phases:
    d = d[d.MCU_Phase.isin(phases)]
if sagas:
    d = d[d.Saga.isin(sagas)]
view = d.assign(Gross=d.Worldwide_Gross_USD / 1e6, Budget=d.Production_Budget_USD / 1e6)[
    ["Movie_Name", "Release_Date", "MCU_Phase", "Series", "Director", "Gross", "Budget", "Multiple",
     "Critic_Score", "Audience_Score", "CinemaScore", "Runtime_Min"]].sort_values("Release_Date", ascending=False)
if view.empty:
    st.info("No films match those filters. Remove one to see results.")
else:
    st.caption(f"{len(view)} of {len(films)} films")
    cfg = st.column_config
    st.dataframe(view, hide_index=True, width="stretch", height=min(640, 38 + 35 * len(view)), column_config={
        "Movie_Name": cfg.TextColumn("Film", pinned=True, width=290),
        "Release_Date": cfg.DateColumn("Released", format="D MMM YYYY"), "MCU_Phase": "Phase", "Series": "Hero",
        "Gross": cfg.ProgressColumn("Worldwide gross", format="$%.0fM", min_value=0, max_value=films.Worldwide_Gross_USD.max() / 1e6),
        "Budget": cfg.NumberColumn(format="$%.0fM"), "Multiple": cfg.NumberColumn("Gross ÷ budget", format="%.1fx"),
        "Critic_Score": cfg.NumberColumn("Critics", format="%d%%"), "Audience_Score": cfg.NumberColumn("Audience", format="%d%%"),
        "Runtime_Min": cfg.NumberColumn("Runtime", format="%d min")})
    st.download_button("Download as CSV", view.to_csv(index=False), "marvel_films.csv", "text/csv", icon=":material/download:")
