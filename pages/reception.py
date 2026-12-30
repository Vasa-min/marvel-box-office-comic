import plotly.graph_objects as go

from src.data import POST, PRE, era, finished, load_films
from src.theme import BLUE, DIM, ERA_COLOUR, ERA_LABEL, INK, RED, SURFACE, chart, header, kpis

films = load_films()
done = finished(films)
before, after = era(films, PRE), era(films, POST)
low = 60

recent = films[films.Endgame_Era == POST].Critic_Score
swings = recent.max() - recent.min() > before.Critic_Score.max() - before.Critic_Score.min()
header("Critics used to be a safe bet. Now they swing." if swings else "What critics and audiences thought",
       "Before Endgame no Marvel film scored below "
       f"{before.Critic_Score.min():.0f}% with critics. Since then the range runs from "
       f"{recent.min():.0f}% to {recent.max():.0f}%.")
rotten = films[films.Critic_Score < low]
kpis([
    ("Average critic score after Endgame", f"{after.Critic_Score.mean():.0f}%", f"It was {before.Critic_Score.mean():.0f}% before", False),
    ("Films at 90% or more since Endgame", f"{(after.Critic_Score >= 90).sum()} of {after.Critic_Score.count()}",
     f"It was {(before.Critic_Score >= 90).sum()} of {len(before)} before", False),
    (f"Films under {low}% with critics", f"{len(rotten)}", "All released after Endgame", True),
])

fig = go.Figure()
side = {"M39": "middle left", "M31": "middle left", "M35": "bottom center", "M26": "bottom right", "M21": "middle left", "M18": "bottom center", "M33": "top left"}
short = {"M39": "Doomsday", "M31": "Quantumania", "M35": "Brave New World"}
for name, colour in ERA_COLOUR.items():
    g = films[films.Endgame_Era == name]
    fig.add_scatter(x=g.Critic_Score, y=g.Audience_Score, mode="markers+text", name=ERA_LABEL[name],
                    marker=dict(size=13, color=colour, line=dict(width=1.5, color=INK)),
                    text=[short.get(m, n) if m in side else "" for m, n in zip(g.Movie_ID, g.Movie_Name)],
                    textposition=[side.get(m, "top center") for m in g.Movie_ID], textfont=dict(color=INK, size=13),
                    customdata=g[["Movie_Name"]], hovertemplate="<b>%{customdata[0]}</b><br>Critics %{x}%<br>Audience %{y}%<extra></extra>")
fig.add_shape(type="line", x0=35, y0=35, x1=100, y1=100, line=dict(color=DIM, dash="dot"), layer="below")
fig.add_annotation(x=60, y=60, text="Critics and audiences agree", textangle=0, showarrow=False, yshift=-16, xanchor="left", font_color="#b9bac4")
fig.update_xaxes(title="Critic score", ticksuffix="%", range=[28, 101])
fig.update_yaxes(title="Audience score", ticksuffix="%", range=[38, 102])
chart(fig, "Audiences score the recent films well above critics" if after.Score_Gap.median() > 5 else "Critics against audiences",
      "Rotten Tomatoes scores. <b>Handle with care:</b> in 2019 the site moved to verified ticket buyers for its main audience score, "
      "so audience scores before and after Endgame are not measured the same way. The critic scores are comparable.", 520, "scatter")

pairs = [("Critic score", "Critic_Score"), ("Audience score", "Audience_Score"),
         ("Runtime", "Runtime_Min"), ("Production budget", "Production_Budget_USD")]
rho = sorted(((n, done[[c, "Multiple"]].corr("spearman").iloc[0, 1]) for n, c in pairs), key=lambda t: t[1])
fig = go.Figure(go.Bar(x=[v for _, v in rho], y=[n for n, _ in rho], orientation="h", marker=dict(color=BLUE),
                       text=[f"{v:+.2f}" for _, v in rho], textposition="outside", textfont_color=INK, cliponaxis=False,
                       hovertemplate="%{y}: %{x:+.2f}<extra></extra>"))
budget_rho = dict(rho)["Production budget"]
fig.update_xaxes(range=[min(0, rho[0][1] - .1), .8], title="Rank correlation with gross ÷ budget")
fig.update_yaxes(showgrid=False, tickfont=dict(color=INK, size=14))
chart(fig, "Better-reviewed films earn more per dollar. Bigger budgets don't."
      if budget_rho < .3 < dict(rho)["Critic score"] else "What moves with return on budget",
      f"Spearman correlation across {len(done)} completed films. 0 means no link and 1 means a perfect one. "
      "This shows what moves together, not what causes what.", 340, "corr")
