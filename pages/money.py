import plotly.graph_objects as go
import streamlit as st

from src.data import POST, PRE, RULE, era, finished, load_films, running_note, usd
from src.theme import ERA_COLOUR, ERA_LABEL, INK, NEUTRAL, chart, header, kpis

films = load_films()
press = st.session_state.get("budget_source") == "Trade press"
column = "Multiple_Press" if press else "Multiple"
budget = "Budget_Press_USD" if press else "Production_Budget_USD"
before, after = era(films, PRE), era(films, POST)

worse = after[column].median() < before[column].median() and after[budget].median() > before[budget].median()
header("Marvel now spends more to earn less back" if worse else "What each film returned on its budget",
       "Worldwide gross divided by production budget shows how hard each dollar worked. "
       f"Around {RULE}x is a rough break-even mark, because cinemas keep part of the gross and marketing is extra.")
st.segmented_control("Budget figures for Age of Ultron and Deadpool & Wolverine", ["Company filings", "Trade press"],
                     default="Company filings", key="budget_source", required=True)
kpis([
    ("Typical return after Endgame", f"{after[column].median():.1f}x", f"It was {before[column].median():.1f}x before", True),
    ("Typical budget after Endgame", usd(after[budget].median()), f"It was {usd(before[budget].median())} before", False),
    (f"Under {RULE}x since Endgame", f"{(after[column] < RULE).sum()} of {after[column].count()}",
     f"It was {(before[column] < RULE).sum()} of {len(before)} before", False),
    ("Earned outside the US and Canada", f"{after.International_Share.median():.0%}",
     f"Typical film. It was {before.International_Share.median():.0%} before", False),
])

d = finished(films).dropna(subset=[column]).sort_values(column)
fig = go.Figure()
for name, colour in ERA_COLOUR.items():
    g = d[d.Endgame_Era == name]
    fig.add_bar(y=g.Movie_Name, x=g[column], orientation="h", name=ERA_LABEL[name], marker=dict(color=colour),
                text=[f"{v:.1f}x" for v in g[column]], textposition="outside", textfont_color=INK, cliponaxis=False,
                customdata=[[usd(a), usd(b)] for a, b in zip(g.Worldwide_Gross_USD, g[budget])],
                hovertemplate="<b>%{y}</b><br>%{x:.2f}x budget<br>%{customdata[0]} gross<br>%{customdata[1]} budget<extra></extra>")
fig.add_vline(x=RULE, line=dict(color=INK, width=1, dash="dot"), layer="below")
fig.update_yaxes(categoryorder="array", categoryarray=list(d.Movie_Name), showgrid=False, tickfont=dict(color=INK, size=13))
fig.update_xaxes(ticksuffix="x", range=[0, d[column].max() * 1.08])
weak = d[d[column] < RULE]
chart(fig, f"{(weak.Endgame_Era == POST).sum()} of the {len(weak)} weakest returns came after Endgame",
      f"Worldwide gross ÷ production budget. The weakest are those under {RULE}x, marked by the dotted line. "
      + running_note(films), 90 + 26 * len(d), "multiples")

fig = go.Figure()
for name, colour in ERA_COLOUR.items():
    g = films[films.Endgame_Era == name]
    fig.add_scatter(x=g[budget] / 1e6, y=g.Worldwide_Gross_USD / 1e9, mode="markers", name=ERA_LABEL[name],
                    marker=dict(size=12, color=colour, line=dict(width=1.5, color=INK)), customdata=g[["Movie_Name"]],
                    hovertemplate="<b>%{customdata[0]}</b><br>$%{x:.0f}M budget<br>$%{y:.2f}B gross<extra></extra>")
top = max(films[budget]) / 1e6
fig.add_scatter(x=[0, top], y=[0, top * RULE / 1000], mode="lines", line=dict(color=NEUTRAL, width=1.5, dash="dot"),
                name=f"{RULE}x budget", hoverinfo="skip")
fig.update_xaxes(tickprefix="$", ticksuffix="M", title="Production budget", range=[100, top * 1.05])
fig.update_yaxes(tickprefix="$", ticksuffix="B", title="Worldwide gross", rangemode="tozero")
rank = finished(films)[[budget, column]].corr("spearman").iloc[0, 1]
chart(fig, "A bigger budget has not bought a better return" if rank < .3 else "Budget against worldwide gross",
      f"Films below the dotted line earned less than {RULE}x their budget. "
      f"The rank correlation between budget and return is {rank:+.2f}, where 0 means no link.", 460, "budget")
