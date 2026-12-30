import plotly.graph_objects as go

from src.data import POST, PRE, era, finished, join, load_films, returning_series, usd
from src.theme import BLUE, DIM, ERA_COLOUR, ERA_LABEL, INK, RED, chart, header, kpis

films = load_films()
back = returning_series(films)
fell = back[back.Change < 0]
worst, best = back.iloc[0], back.iloc[-1]
before, after = era(films, PRE), era(films, POST)
new_before = before[before.Movie_Type == "New property"].Worldwide_Gross_USD
new_after = after[after.Movie_Type == "New property"].Worldwide_Gross_USD

header(f"{len(fell)} of {len(back)} returning heroes now earn less than before Endgame",
       "The last film in each hero's series before Endgame, set against the latest one. "
       "It is the simplest test of whether audiences stayed with the characters.")
kpis([
    ("Biggest fall", f"{worst.Change:+.0%}", f"{worst.Series}: {usd(worst.Old)} to {usd(worst.New)}", True),
    ("Biggest rise", f"{best.Change:+.0%}", f"{best.Series}: {usd(best.Old)} to {usd(best.New)}", False),
    ("Typical new-hero film", usd(new_after.median()),
     f"{len(new_after)} films since Endgame. It was {usd(new_before.median())} before", False),
])

fig = go.Figure()
for r in back.itertuples():
    fig.add_shape(type="line", x0=r.Old / 1e9, x1=r.New / 1e9, y0=r.Series, y1=r.Series, line=dict(color=DIM, width=3), layer="between")
for field, film, name, colour in (("Old", "Old_Film", "Last film before Endgame", BLUE), ("New", "New_Film", "Latest film", RED)):
    fig.add_scatter(x=back[field] / 1e9, y=back.Series, mode="markers", name=name, marker=dict(size=17, color=colour, line=dict(width=2, color=INK)),
                    customdata=back[[film]], hovertemplate="<b>%{customdata[0]}</b><br>$%{x:.2f}B worldwide<extra></extra>")
for r in back.itertuples():
    fig.add_annotation(x=max(r.Old, r.New) / 1e9, y=r.Series, text=f"{r.Change:+.0%}", showarrow=False,
                       xanchor="left", xshift=16, font=dict(color=INK, size=14))
fig.update_yaxes(categoryorder="array", categoryarray=list(back.Series)[::-1], showgrid=False, tickfont=dict(color=INK, size=14))
fig.update_xaxes(tickprefix="$", ticksuffix="B", range=[0, back[["Old", "New"]].max().max() / 1e9 * 1.13])
risers = list(back[back.Change > 0].Series)
chart(fig, f"Only {join(risers)} grew" if 0 < len(risers) <= 3 else "Then and now, hero by hero", "Worldwide gross. Some series changed their lead actor, including Captain America and Black Panther.", 460, "returning")

order = finished(films).sort_values("Release_Date")
keep = list(back.Series)
grosses = [order[order.Series == name].Worldwide_Gross_USD for name in keep]
shrank = sum(g.iloc[-1] < g.iloc[-2] for g in grosses)
fig = go.Figure()
for name in keep:
    g = order[order.Series == name].reset_index(drop=True)
    star = name == best.Series
    fig.add_scatter(x=g.index + 1, y=g.Worldwide_Gross_USD / 1e9, mode="lines+markers", name=name, showlegend=False,
                    line=dict(color=RED if star else DIM, width=5 if star else 2), marker=dict(size=11 if star else 8, line=dict(width=1.5, color=INK)),
                    customdata=g[["Movie_Name"]], hovertemplate="<b>%{customdata[0]}</b><br>Film %{x}: $%{y:.2f}B<extra></extra>")
g = order[order.Series == best.Series]
fig.add_annotation(x=len(g), y=g.Worldwide_Gross_USD.iloc[-1] / 1e9, text=best.Series, showarrow=False, xanchor="left", xshift=12, font=dict(color=INK, size=15))
fig.update_xaxes(dtick=1, title="Film number in the series", range=[.85, order[order.Series.isin(keep)].groupby("Series").size().max() + .5])
fig.update_yaxes(tickprefix="$", ticksuffix="B", rangemode="tozero")
chart(fig, (f"{best.Series} has grown with every film. " if g.Worldwide_Gross_USD.is_monotonic_increasing else "")
      + f"{shrank} of the {len(back)} series shrank on their latest.",
      "Worldwide gross by film number for the same series. Hover to see which film each point is.", 420, "sequence")
