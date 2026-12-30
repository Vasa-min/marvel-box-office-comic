import plotly.graph_objects as go
import streamlit as st

from src.data import POST, PRE, RULE, STARS, compare_medians, day, era, finished, load_films, running_note, usd, without_stars
from src.theme import DIM, ERA_COLOUR, ERA_LABEL, GOLD, INK, RED, SURFACE, chart, header, kpis

films = load_films()
before, after = era(films, PRE), era(films, POST)
everyone = compare_medians(before.Worldwide_Gross_USD, after.Worldwide_Gross_USD)
rest = compare_medians(without_stars(before).Worldwide_Gross_USD, without_stars(after).Worldwide_Gross_USD)
stars = after[after.Series.isin(STARS)]
share = stars.Worldwide_Gross_USD.sum() / after.Worldwide_Gross_USD.sum()

returns = compare_medians(before.Multiple, after.Multiple)
# Headlines are only shown while the data still supports them
dependent = share >= .4 and rest["change"] < -.2
header("Marvel didn't collapse. It came to depend on Spider-Man and Deadpool." if dependent
       else "How Marvel's box office has changed since Endgame",
       f"Since <i>Avengers: Endgame</i>, {len(stars)} Spider-Man and Deadpool films have earned "
       f"{share:.0%} of the money from {len(after)} completed releases. "
       + ("Take them out and the typical Marvel film earns far less than it used to." if dependent else
          f"Without them, the typical film's gross has changed by {rest['change']:+.0%}."))
st.caption(f"{len(films)} films, up to {films.Movie_Name.iloc[-1]}. Figures checked {day(films.Checked_On.max())}.")

kpis([
    ("Typical film after Endgame", usd(everyone["after"]),
     f"{everyone['change']:+.0%} against {usd(everyone['before'])} before", False),
    ("Without Spider-Man and Deadpool", usd(rest["after"]),
     f"{rest['change']:+.0%} against {usd(rest['before'])} before", True),
    ("Share earned by those two heroes", f"{share:.0%}",
     f"{len(stars)} of {len(after)} films since Endgame", False),
    (f"Films earning under {RULE}x their budget", f"{(after.Multiple < RULE).sum()} of {after.Multiple.count()}",
     f"It was {(before.Multiple < RULE).sum()} of {len(before)} before Endgame", False),
])

hide = st.toggle("Fade Spider-Man and Deadpool", help="Dims those films and redraws the typical-film lines without them.")
fig = go.Figure()
label = {"M06": "top center", "M19": "top center", "M22": "top center", "M27": "top center", "M34": "bottom center",
         "M38": "top left", "M39": "middle left", "M33": "bottom center", "M18": "top left"}
for later in films.Movie_ID[films.Release_Date > "2026-12-18"]:
    label[later] = "middle left"
short = {"M38": "Brand New Day", "M27": "No Way Home", "M19": "Infinity War", "M39": "Doomsday",
         "M22": "Endgame"}
for name, colour in ERA_COLOUR.items():
    d = films[films.Endgame_Era == name].sort_values("Series", key=lambda s: s.isin(STARS), kind="stable")  # legend takes the first colour
    faded = d.Series.isin(STARS) & hide
    fig.add_scatter(
        x=d.Release_Date, y=d.Worldwide_Gross_USD / 1e9, mode="markers+text", name=ERA_LABEL[name],
        marker=dict(size=13, color=[SURFACE if r else DIM if f else colour for r, f in zip(d.In_Release, faded)],
                    line=dict(width=[3 if r else 1.5 for r in d.In_Release], color=[colour if r else INK for r in d.In_Release])),
        text=[short.get(m, n) + (" (so far)" if r else "") if m in label else ""
              for m, n, r in zip(d.Movie_ID, d.Movie_Name, d.In_Release)],
        textposition=[label.get(m, "top center") for m in d.Movie_ID], textfont=dict(color=INK, size=13),
        customdata=d[["Movie_Name", "Multiple"]],
        hovertemplate="<b>%{customdata[0]}</b><br>$%{y:.2f}B worldwide<br>%{customdata[1]:.1f}x budget<extra></extra>")
shown = rest if hide else everyone
for group, key, colour in ((before, "before", ERA_COLOUR[PRE]), (after, "after", RED)):
    fig.add_shape(type="line", x0=group.Release_Date.min(), x1=group.Release_Date.max(),
                  y0=shown[key] / 1e9, y1=shown[key] / 1e9, line=dict(color=colour, width=2, dash="dot"))
    fig.add_annotation(x=group.Release_Date.min(), y=shown[key] / 1e9, text=f"Typical: {usd(shown[key])}",
                       showarrow=False, xanchor="left", yanchor="bottom", font=dict(color=INK, size=13),
                       bgcolor=SURFACE)
fig.update_yaxes(tickprefix="$", ticksuffix="B", range=[0, films.Worldwide_Gross_USD.max() / 1e9 * 1.12])
fig.update_layout(legend_itemclick=False, legend_itemdoubleclick=False)
big = after.Worldwide_Gross_USD.nlargest(3).median() >= before.Worldwide_Gross_USD.nlargest(3).median()
chart(fig, "The hits are as big as ever. The middle has dropped." if big and everyone["change"] < -.05 else "Every film by worldwide gross",
      "Worldwide gross by release date. Dotted lines are the median film in each era. "
      + ("Hollow dots are films still earning. " + running_note(films) if films.In_Release.any() else ""), 500, "timeline")

saga = finished(films).groupby("Saga", sort=False).agg(
    Films=("Movie_ID", "size"), Gross=("Worldwide_Gross_USD", "median"), Return=("Multiple", "median"))
for column, field, style, title, note in zip(
        st.columns(2), ("Gross", "Return"), (usd, "{:.1f}x".format),
        ("Typical gross by saga", "Typical return by saga"), ("Median worldwide gross", "Median gross ÷ budget")):
    part = saga.dropna(subset=[field])
    names = [f"{n}<br>{c} film{'s' if c > 1 else ''}" for n, c in zip(part.index, part.Films)]
    bars = go.Figure(go.Bar(x=names, y=part[field], text=part[field].map(style), textposition="outside", cliponaxis=False, width=.45,
                            marker=dict(color=GOLD), textfont=dict(color=INK, size=16),
                            hovertemplate="%{x}<br>%{text}<extra></extra>"))
    bars.update_yaxes(visible=False, range=[0, part[field].max() * 1.18])
    bars.update_xaxes(showgrid=False, tickfont=dict(color=INK, size=14))
    with column:
        chart(bars, title, note + ". Completed films only.", 300, f"saga-{field}")

tests = [("All completed films", everyone), ("Without Spider-Man and Deadpool", rest)]
no_covid = after[after.COVID_Flag == "No"]
tests.insert(1, ("Without 2021 pandemic releases", compare_medians(before.Worldwide_Gross_USD, no_covid.Worldwide_Gross_USD)))
tests.append(("Return on budget, all films", returns))
fig = go.Figure()
names = [n for n, _ in tests]
fig.add_scatter(x=[t["change"] for _, t in tests], y=names, mode="markers+text",
                marker=dict(size=14, color=RED, line=dict(width=2, color=INK)), text=[f"{t['change']:+.0%}" for _, t in tests],
                textposition="top center", textfont=dict(color=INK, size=14), showlegend=False,
                error_x=dict(type="data", symmetric=False, color=RED, thickness=2, width=0,
                             array=[t["high"] - t["change"] for _, t in tests],
                             arrayminus=[t["change"] - t["low"] for _, t in tests]),
                customdata=[[t["low"], t["high"], t["p"], t["n_before"], t["n_after"]] for _, t in tests],
                hovertemplate="<b>%{y}</b><br>Change %{x:+.0%}<br>95% range %{customdata[0]:+.0%} to %{customdata[1]:+.0%}"
                              "<br>p = %{customdata[2]:.3f}<br>%{customdata[3]} films before, %{customdata[4]} after<extra></extra>")
fig.add_vline(x=0, line=dict(color=INK, width=1))
fig.update_xaxes(tickformat="+.0%", title="Change in the median film after Endgame")
fig.update_yaxes(range=[len(tests) - .5, -.7], showgrid=False, tickfont_color=INK)
chart(fig, "The drop in gross could be chance. The drop in returns is harder to dismiss."
      if everyone["low"] < 0 < everyone["high"] and returns["high"] < 0 else "How sure can we be about the change?",
      "Each dot is the change in the median film. The line is its 95% bootstrap range, and a line crossing zero means "
      "no change can't be ruled out. The first three rows compare worldwide gross, the last compares gross ÷ budget. "
      f"Permutation p-values: {everyone['p']:.2f} for gross, {rest['p']:.3f} without the two heroes, {returns['p']:.3f} for returns. "
      "The groups are small, and the two heroes were set apart after seeing the data, so treat this as evidence and not proof.",
      370, "certainty")
