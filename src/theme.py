"""The comic look: colours, panels, the page turn and the shared Plotly style."""
from html import escape

import streamlit as st

from src import art

# On black, "ink" is light: it draws the text, outlines and panel borders
BLACK, INK, GOLD = art.INK, art.PAPER, art.GOLD
RED, BLUE = "#e5383b", "#3987e5"  # a little brighter than in the artwork, to read on black
SURFACE, GRID, MUTED, NEUTRAL, DIM = "#15161c", "#2c2e37", "#b9bac4", INK, "#666977"
ERA_COLOUR = {"Pre-Endgame": BLUE, "Endgame": NEUTRAL, "Post-Endgame": RED}
ERA_LABEL = {"Pre-Endgame": "Before Endgame", "Endgame": "Endgame", "Post-Endgame": "After Endgame"}
NAME = '<span style="white-space:nowrap">Spider-Man</span>'
LEAVES = 16  # strips that make the turning page bend

CSS = """
<style>
.block-container {max-width: 1240px; padding-top: 4.6rem; padding-bottom: 3rem;}
[data-testid=stHeader] {background: #0b0b0f; border-bottom: 4px solid #f4f1ea;}
h3 {font-size: 1.7rem !important; font-weight: 400 !important; line-height: 1.12 !important; letter-spacing: .03em; padding: .1rem 0 .15rem !important; text-wrap: balance;}
.sub {color: #b9bac4; font-size: 1rem; line-height: 1.45; max-width: 80ch;}

/* Opening panel */
.splash {position: relative; border: 5px solid #f4f1ea; min-height: 430px; overflow: hidden; display: flex; flex-direction: column;
  justify-content: space-between; align-items: flex-start; gap: 24px; padding: 22px; margin-bottom: 14px;}
.splash img {position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: right center; animation: push 9s ease-out both;}
.splash .title {position: relative; order: 2; font-family: Bangers, Impact, sans-serif; color: #fff; font-size: clamp(2.2rem, 4.2vw, 3.7rem); line-height: 1.02;
  letter-spacing: .025em; max-width: 50%; -webkit-text-stroke: 12px #121218; paint-order: stroke fill; stroke-linejoin: round; text-wrap: balance;
  animation: slam .5s cubic-bezier(.2, 1.3, .4, 1) .55s both;}
.narration {position: relative; background: #ffe27a; border: 3px solid #121218; color: #121218; padding: 10px 14px; font-size: 1.06rem; line-height: 1.45;
  font-weight: 500; max-width: min(47%, 56ch); animation: drop .45s ease-out .75s both;}

/* Number panels with slanted gutters */
.kpis {display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 12px; margin: 0 10px 16px;}
.kpi {background: #15161c; border: 4px solid #f4f1ea; padding: 12px 16px 14px; transform: skewX(-5deg); animation: land .45s cubic-bezier(.2, 1.2, .4, 1) both;}
.kpi > div {transform: skewX(5deg);}
.kpi.hot {background: #ffc914; --c: #121218; --n: #2b2920;}
.kpi .l {font-size: .98rem; font-weight: 600; line-height: 1.25; color: var(--c, #f4f1ea);}
.kpi .v {font-family: Bangers, Impact, sans-serif; font-size: 3.1rem; line-height: 1.1; letter-spacing: .02em; color: var(--c, #ffc914);}
.kpi .n {font-size: .96rem; line-height: 1.3; color: var(--n, #b9bac4);}
.kpi:nth-child(1) {animation-delay: .7s} .kpi:nth-child(2) {animation-delay: .8s} .kpi:nth-child(3) {animation-delay: .9s}
.kpi:nth-child(4) {animation-delay: 1s} .kpi:nth-child(5) {animation-delay: 1.1s}

/* Chart panels */
[class*="st-key-card-"] {background: #15161c; border: 4px solid #f4f1ea !important; padding: 14px 18px 12px;}
[data-testid=stDataFrame] {outline: 3px solid #f4f1ea;}

/* Next page */
.st-key-next {margin-top: 14px; align-items: flex-end;}
.st-key-next a {background: #c51f35; border: 4px solid #f4f1ea; padding: 8px 20px; transition: background .15s;}
.st-key-next a:hover {background: #a8152a;}
.st-key-next a p {font-family: Bangers, Impact, sans-serif; font-size: 1.45rem; letter-spacing: .04em; color: #fff !important;}

/* The page turn: nested strips, each bending a little further than the last */
.turn {position: fixed; inset: 0; z-index: 9999999; pointer-events: none; perspective: 2200px; perspective-origin: 60% 45%; overflow: hidden; animation: gone 0s linear var(--end) forwards;}
.turn .shade {position: absolute; inset: 0; background: #121218; animation: lift var(--time) ease-out var(--wait) both;}
.turn .strip {position: absolute; top: 0; left: 100%; width: 100%; height: 100%; transform-origin: left center; transform-style: preserve-3d;
  background-image: var(--page); background-size: calc(100% * var(--n)) 100%; animation: bend var(--time) cubic-bezier(.45, .05, .5, 1) var(--wait) both;}
.turn > .strip {left: 0; width: calc(100% / var(--n) + 1px); animation-name: hinge;}
.turn .strip::after {content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, rgba(18,18,24,var(--a)), rgba(18,18,24,var(--b))); opacity: 0; animation: gloss var(--time) ease-in-out var(--wait) both;}
@keyframes hinge {0% {transform: rotateY(0)} 100% {transform: rotateY(-112deg)}}
@keyframes bend {0%, 100% {transform: rotateY(0)} 45% {transform: rotateY(-6.5deg)}}
@keyframes gloss {0%, 100% {opacity: 0} 50% {opacity: 1}}
@keyframes lift {0% {opacity: .5} 100% {opacity: 0}}
@keyframes gone {to {visibility: hidden}}
@keyframes push {from {transform: scale(1.07)} to {transform: none}}
@keyframes slam {from {opacity: 0; transform: scale(1.35) rotate(-3deg)} to {opacity: 1; transform: none}}
@keyframes drop {from {opacity: 0; transform: translateY(-16px)} to {opacity: 1; transform: none}}
@keyframes land {from {opacity: 0; transform: skewX(-5deg) translateY(26px)} to {opacity: 1; transform: skewX(-5deg)}}

@media (max-width: 760px) {
  .splash {padding: 0 0 16px; gap: 14px; min-height: 0; background: #121218;}
  .splash img {position: static; order: 0; height: 210px;}
  .splash .title {order: 1; max-width: none; padding: 0 16px; font-size: 2.35rem; -webkit-text-stroke-width: 0;}
  .narration {order: 2; max-width: none; margin: 0 14px;}
  .kpi, .kpi > div {transform: none;} .kpis {margin: 0 0 14px;} .kpi {animation-name: drop;}
}
@media (prefers-reduced-motion: reduce) {
  .turn {display: none;} .splash img, .splash .title, .narration, .kpi {animation: none;}
}
</style>
"""


def shadow(i):
    """Darkest near the spine and at the lifted edge, so the page reads as a curve."""
    return round(.5 * abs(1 - 2 * i / LEAVES) ** 1.5 + .04, 3)


def turn_page(page, scene):
    """Play the page turn once per page change. Other clicks send the same markup, so nothing replays."""
    state = st.session_state
    if state.get("page") != page:
        first = "page" not in state
        image = art.cover() if first else art.leaf(state.scene)
        strips = ""
        for i in reversed(range(LEAVES)):
            strips = f'<div class="strip" style="background-position:{100 * i / (LEAVES - 1):.3f}% 0;--a:{shadow(i)};--b:{shadow(i + 1)}">{strips}</div>'
        state.turn = (f'<div class="turn" data-page="{escape(page)}-{state.get("turns", 0)}" style="--n:{LEAVES};--page:url({image});'
                      f'--time:1.15s;--wait:{"1.3s" if first else ".25s"};--end:{"2.45s" if first else "1.4s"}"><div class="shade"></div>{strips}</div>')
        state.turns = state.get("turns", 0) + 1
        state.page, state.scene = page, scene
    st.html(state.turn)


def header(title, lede):
    """Opening panel, with the artwork chosen for this page in app.py."""
    image = art.scene(st.session_state.get("scene", "city"))
    st.markdown(f'<div class="splash"><img src="{image}" alt=""><div class="title" role="heading" aria-level="1">{title.replace("Spider-Man", NAME)}</div>'
                f'<div class="narration">{lede}</div></div>', unsafe_allow_html=True)


def kpis(cards):
    """cards: (label, value, note, highlighted)"""
    html = "".join(
        f'<div class="kpi{" hot" if hot else ""}"><div><div class="l">{label}</div>'
        f'<div class="v">{value}</div><div class="n">{note}</div></div></div>'
        for label, value, note, hot in cards)
    st.markdown(f'<div class="kpis">{html}</div>', unsafe_allow_html=True)


def chart(fig, title, note, height=420, key=None):
    fig.update_layout(
        height=height, paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
        font=dict(family="Barlow, system-ui, sans-serif", size=14, color=MUTED),
        margin=dict(l=8, r=16, t=36, b=8), bargap=.28,
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", title=None, font_color=INK),
        hoverlabel=dict(bgcolor="#ffe27a", bordercolor=BLACK, font=dict(color=BLACK, size=14)))
    fig.update_traces(marker_line=dict(color=INK, width=2), marker_cornerradius=0, selector=dict(type="bar"))
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=INK, automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=INK, automargin=True, fixedrange=True)
    with st.container(border=True, key=f"card-{key or title}"):
        st.subheader(title, anchor=False)
        st.markdown(f'<div class="sub">{note}</div>', unsafe_allow_html=True)
        st.plotly_chart(fig, width="stretch", theme=None, key=key or title, config={"displayModeBar": False})
