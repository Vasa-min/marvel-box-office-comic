from textwrap import wrap

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.data import day, load_films, load_table, usd
from src.theme import BLUE, DIM, GOLD, INK, RED, chart, header, kpis

films = load_films()
names = list(films.Movie_Name[::-1])
top = st.container()
name = st.selectbox("Film", names, help="Opens on the newest film. Pick any other to compare.")
d = films[films.Movie_Name == name].iloc[0]


def rank(field, high=True):
    """Position among all films, or None if the figure is missing."""
    return None if pd.isna(d[field]) else int(films[field].rank(ascending=not high, method="min")[d.name])


def place(n):
    if n == 1:
        return "Highest"
    ending = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{ending} highest"


opening, critics, lowest = rank("Opening_Weekend_Domestic_USD"), rank("Critic_Score"), rank("Critic_Score", high=False)
facts = []
if opening and opening <= 3:
    facts.append(f"the {'' if opening == 1 else place(opening).split()[0] + ' '}biggest US opening")
if lowest == 1 or (critics and critics <= 3):
    facts.append("the lowest critic score" if lowest == 1 else f"the {place(critics).lower()} critic score")
with top:
    header(f"{name} had {' and '.join(facts)}" if facts else name,
       f"Released {day(d.Release_Date)} and directed by {d.Director}. Ranks compare it with all {len(films)} films here. "
       + (f"It is still earning. Figures were checked on {day(d.Checked_On)} and will rise." if d.In_Release else ""))

missing = "Not available yet"
second = d.Second_Weekend_Domestic_USD
cards = [("Worldwide so far" if d.In_Release else "Worldwide", usd(d.Worldwide_Gross_USD),
          "Budget not available yet" if pd.isna(d.Multiple) else f"{d.Multiple:.1f}x its {usd(d.Production_Budget_USD)} budget", False)]
if opening:
    cards.append(("Opening weekend, US and Canada", usd(d.Opening_Weekend_Domestic_USD), f"{place(opening)} of {films.Opening_Weekend_Domestic_USD.count()}", opening == 1))
if pd.notna(second) and opening:
    cards.append(("Second weekend", f"{second / d.Opening_Weekend_Domestic_USD - 1:+.0%}", f"Down to {usd(second)}", False))
cards.append(("Critics", "n/a" if critics is None else f"{d.Critic_Score:.0f}%",
              missing if critics is None else "Lowest of all" if lowest == 1 else place(critics), lowest == 1))
known = [f"CinemaScore {d.CinemaScore}" if pd.notna(d.CinemaScore) else ""]
cards.append(("Audiences", "n/a" if pd.isna(d.Audience_Score) else f"{d.Audience_Score:.0f}%", ", ".join(k for k in known if k) or missing, False))
kpis(cards)

ensemble = d.Movie_Type == "Avengers team-up"
team = films[films.Movie_Type.eq("Avengers team-up") if ensemble else films.Series.eq(d.Series) & films.Movie_Type.ne("Avengers team-up")]
if len(team) == 1 or d.Series == "Ensemble" and not ensemble:
    team, group = films[films.Movie_Type == d.Movie_Type].tail(6), "recent films of the same type"
    team = team if name in set(team.Movie_Name) else pd.concat([team.tail(5), films[films.Movie_Name == name]])
else:
    group = "the other Avengers films" if ensemble else f"the other {d.Series} films"
short = team.Movie_Name.str.replace("Avengers: ", "", regex=False).map(lambda n: "<br>".join(wrap(n, 13)))
colours = [RED if n == name else DIM for n in team.Movie_Name]


def bars(values, text):
    fig = go.Figure(go.Bar(x=short, y=values, marker=dict(color=colours), text=text, textposition="outside",
                           textfont=dict(color=INK, size=15), cliponaxis=False, hovertemplate="<b>%{x}</b><br>%{text}<extra></extra>"))
    fig.update_yaxes(visible=False, range=[0, values.max() * 1.15])
    fig.update_xaxes(showgrid=False, tickangle=0, tickfont=dict(color=INK, size=12))
    return fig


left, right = st.columns(2)
with left:
    chart(bars(team.Worldwide_Gross_USD / 1e6, team.Worldwide_Gross_USD.map(usd)), "Worldwide gross", f"Against {group}", 350, "gross")
with right:
    chart(bars(team.Critic_Score, team.Critic_Score.map(lambda v: "" if pd.isna(v) else f"{v:.0f}%")), "Critic score", f"Against {group}, Rotten Tomatoes", 350, "critics")

history = load_table("history.csv", ["Checked_On"]).query("Movie_Name == @name")
if len(history) >= 3:
    fig = go.Figure(go.Scatter(x=history.Checked_On, y=history.Worldwide_Gross_USD / 1e9, mode="lines+markers", line=dict(color=RED, width=3),
                               marker=dict(size=10, line=dict(width=2, color=INK)), hovertemplate="%{x|%d %b %Y}<br>$%{y:.2f}B<extra></extra>"))
    fig.update_yaxes(tickprefix="$", ticksuffix="B")
    chart(fig, "How the total has grown", "Worldwide gross each time the data was refreshed.", 340, "history")

if pd.notna(d.Score_Gap):
    g = films.sort_values("Score_Gap", key=abs).tail(10)
    if name not in set(g.Movie_Name):
        g = pd.concat([films[films.Movie_Name == name], g.tail(9)])
    fig = go.Figure()
    for r in g.itertuples():
        fig.add_shape(type="line", x0=r.Critic_Score, x1=r.Audience_Score, y0=r.Movie_Name, y1=r.Movie_Name,
                      line=dict(color=RED if r.Movie_Name == name else DIM, width=4), layer="between")
        fig.add_annotation(x=max(r.Audience_Score, r.Critic_Score), y=r.Movie_Name, text=f"{abs(r.Score_Gap):.0f} points", showarrow=False, xanchor="left", xshift=14, font_color=INK)
    for field, who, colour in (("Critic_Score", "Critics", BLUE), ("Audience_Score", "Audiences", GOLD)):
        fig.add_scatter(x=g[field], y=g.Movie_Name, mode="markers", name=who, marker=dict(size=15, color=colour, line=dict(width=2, color=INK)),
                        hovertemplate="<b>%{y}</b><br>" + who + " %{x}%<extra></extra>")
    fig.update_xaxes(ticksuffix="%", range=[g[["Critic_Score", "Audience_Score"]].min().min() - 6, 109])
    fig.update_yaxes(showgrid=False, tickfont=dict(color=INK, size=14), categoryorder="array", categoryarray=list(g.Movie_Name))
    widest = films.Score_Gap.abs().max() == abs(d.Score_Gap)
    chart(fig, "The widest split between critics and audiences in the series" if widest else "Where critics and audiences disagree most",
          "The widest gaps on Rotten Tomatoes, with the chosen film in red.", 440, "gap")

claims = load_table("raw/Fact_News.csv").query("Movie_ID == @d.Movie_ID")
if len(claims):
    st.subheader("What has been said about it", anchor=False)
    st.markdown('<div class="sub">Each claim is graded by how well it is supported. Rumour and opinion are not treated as fact.</div>', unsafe_allow_html=True)
    levels = ["Confirmed", "Reported", "Rumour", "Opinion"]
    pick = st.pills("Evidence", levels, selection_mode="multi", default=levels)
    st.dataframe(claims[claims.Evidence_Class.isin(pick)][["Evidence_Class", "Topic", "Claim", "Source_URL"]], hide_index=True, width="stretch", height="content",
                 column_config={"Evidence_Class": st.column_config.TextColumn("Evidence", width="small"), "Topic": st.column_config.TextColumn(width="small"),
                                "Claim": st.column_config.TextColumn(width="large"),
                                "Source_URL": st.column_config.LinkColumn("Source", display_text=r"https?://(?:www\.)?([^/]+)")})

coming = load_table("upcoming.csv", ["Release_Date"])
if len(coming):
    st.subheader("Coming next", anchor=False)
    st.markdown('<div class="sub">Announced films, which join the dashboard once their box office is available. Dates can change.</div>', unsafe_allow_html=True)
    st.dataframe(coming[["Movie_Name", "Release_Date", "Saga", "Director"]], hide_index=True, width="stretch", column_config={
        "Movie_Name": "Film", "Release_Date": st.column_config.DateColumn("Release date", format="D MMM YYYY")})
