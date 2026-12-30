"""Original comic artwork, drawn as SVG in code. No existing character is used.

Every scene is 1200 x 460. The left half stays quiet so a title can sit on it.
"""
import base64
import random
from functools import lru_cache
from pathlib import Path

INK, RED, BLUE, GOLD, PAPER = "#121218", "#d7263d", "#1f5fbf", "#ffc914", "#f4f1ea"
NIGHT = "#0b0b0f"
W, H = 1200, 460


def dots(y0, y1, colour, big=11, small=1, step=15, up=False, x0=0, x1=W, opacity=1):
    """Halftone fade. Each row of dots is one dashed line with round ends."""
    rows = int((y1 - y0) / (step / 2))
    out = []
    for i in range(rows):
        t = i / max(rows - 1, 1)
        size = small + (big - small) * (1 - t if up else t)
        out.append(f'<path d="M{x0 + (i % 2) * step / 2:.1f},{y0 + i * step / 2:.1f}H{x1}" stroke-width="{size:.1f}"/>')
    return f'<g stroke="{colour}" stroke-linecap="round" stroke-dasharray="0 {step}" opacity="{opacity}">{"".join(out)}</g>'


def rays(cx, cy, colour, n=22, r=1500, opacity=1, turn=.27):
    from math import cos, pi, sin
    d = ""
    for i in range(n):
        a, b = 2 * pi * (i + turn) / n, 2 * pi * (i + turn + .5) / n
        d += f"M{cx},{cy}L{cx + r * cos(a):.0f},{cy + r * sin(a):.0f}L{cx + r * cos(b):.0f},{cy + r * sin(b):.0f}Z"
    return f'<path d="{d}" fill="{colour}" opacity="{opacity}"/>'


def burst(cx, cy, r, fill, points=16, inner=.62, seed=1, stroke=INK, width=5):
    from math import cos, pi, sin
    rnd = random.Random(seed)
    pts = []
    for i in range(points * 2):
        a = pi * i / points
        k = r * (rnd.uniform(.86, 1.12) if i % 2 == 0 else inner)
        pts.append(f"{cx + k * cos(a):.0f},{cy + k * sin(a):.0f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>'


def skyline(seed, base, low, high, fill, windows=None, wmin=38, wmax=86, x0=-10, x1=W + 10):
    rnd, x, out = random.Random(seed), x0, []
    while x < x1:
        w, h = rnd.randint(wmin, wmax), rnd.randint(low, high)
        out.append(f'<rect x="{x}" y="{base - h}" width="{w + 1}" height="{h + 200}" fill="{fill}"/>')
        kind = rnd.random()
        if kind < .22:
            out.append(f'<path d="M{x + w / 2:.0f},{base - h}v-{rnd.randint(18, 46)}" stroke="{fill}" stroke-width="4"/>')
        elif kind < .42:
            out.append(f'<path d="M{x},{base - h + 1}L{x + w * .5:.0f},{base - h - 22}L{x + w},{base - h + 1}Z" fill="{fill}"/>')
        elif kind < .6:
            out.append(f'<rect x="{x + w * .2:.0f}" y="{base - h - 12}" width="{w * .6:.0f}" height="14" fill="{fill}"/>')
        if windows:
            for wy in range(base - h + 14, base + 60, 17):
                for wx in range(x + 9, x + w - 9, 14):
                    if rnd.random() < .3:
                        out.append(f'<rect x="{wx}" y="{wy}" width="6" height="9" fill="{windows}"/>')
        x += w
    return "".join(out)


LEGS = '<path d="M-27,-100L-43,-52L-52,-8L-60,0H-26L-21,-46L0,-86L21,-46L26,0H60L52,-8L43,-52L27,-100Z"/>'
TORSO = '<path d="M-12,-198L-34,-190C-50,-185 -54,-172 -49,-152L-31,-108L-29,-94H29L31,-108L49,-152C54,-172 50,-185 34,-190L12,-198Z"/>'


def limb(points, width=17):
    return f'<polyline points="{points}" fill="none" stroke="currentColor" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'


EASE = 'repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"'


def put(x, y, size, body, flip=False, colour=INK):
    return f'<g transform="translate({x},{y}) scale({-size if flip else size},{size})" fill="{colour}" color="{colour}">{body}</g>'


def bob(body, dx, dy, seconds):
    """Slow floating movement."""
    return (f'<g>{body}<animateTransform attributeName="transform" type="translate" values="0,0;{dx},{dy};0,0" dur="{seconds}s" {EASE}/></g>')


def energy(x, y, r, glow, core="#fff", seed=1):
    """Crackling power around a fist."""
    return (f'<g transform="translate({x},{y})"><g>{burst(0, 0, r, glow, 9, .55, seed, INK, 4)}'
            f'<animateTransform attributeName="transform" type="rotate" values="0;40;0" dur="2.4s" {EASE}/></g>{burst(0, 0, r * .5, core, 8, .6, seed + 1, core, 1)}</g>')


HAIR = '<path d="M-17,-218C-22,-236 -16,-250 -6,-250L-2,-257L6,-250L14,-254L15,-246C22,-240 20,-226 17,-216C17,-204 9,-195 0,-195C-9,-195 -17,-204 -17,-218Z"/>'


def striker(jacket=RED, shade="#8f1226", glow="#35d6e8"):
    """Street hero from behind: short jacket, spiky hair, power in both fists."""
    return (LEGS + limb("-44,-174 -84,-146 -98,-98", 21) + limb("44,-174 84,-146 98,-98", 21)
            + f'<path d="M-14,-199L-36,-192C-54,-186 -60,-172 -56,-152L-42,-112L-46,-88C-18,-80 18,-80 46,-88L42,-112L56,-152C60,-172 54,-186 36,-192L14,-199Z" fill="{jacket}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            + f'<path d="M-52,-160L0,-132L52,-160L48,-140L0,-110L-48,-140Z" fill="{GOLD}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            + f'<path d="M0,-108V-86M-30,-104L-32,-92M30,-104L32,-92" stroke="{shade}" stroke-width="5" stroke-linecap="round"/>'
            + '<path d="M-20,-202L-24,-188H24L20,-202Z"/>' + HAIR
            + f'<path d="M-84,-146L-91,-122M84,-146L91,-122" stroke="{jacket}" stroke-width="13" stroke-linecap="round"/>'
            + energy(-100, -92, 34, glow, seed=4) + energy(100, -92, 34, glow, seed=7))


def leaper():
    """Hero dropping out of the sky, knees tucked, fist drawn back."""
    return (limb("-14,34 -62,54 -40,104", 25) + limb("18,36 58,66 112,64", 25) + '<path d="M-52,96L-22,102L-34,122L-66,116ZM106,50L128,58L122,82L102,78Z"/>'
            + limb("-40,-44 -92,-66 -120,-22", 22) + limb("46,-46 92,-30 128,8", 22)
            + f'<path d="M-24,-70L30,-72C58,-66 62,-44 50,-22L34,40H-26L-46,-20C-60,-46 -48,-64 -24,-70Z" fill="{BLUE}" stroke="{INK}" stroke-width="5"/>'
            + f'<path d="M-44,-34L4,-4L50,-38L44,-14L4,22L-38,-10Z" fill="{GOLD}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            + '<path d="M-14,-92C-20,-112 -12,-126 0,-126L4,-134L12,-127L22,-131L24,-121C32,-112 30,-98 24,-88C18,-76 -6,-74 -14,-92Z"/>'
            + '<path d="M-6,-101L6,-96L-2,-93ZM26,-103L14,-96L22,-93Z" fill="#fff"/>'
            + energy(-122, -20, 38, "#35d6e8", seed=4) + energy(132, 12, 46, "#35d6e8", seed=9))


def team():
    """Five invented heroes on a ridge."""
    eyes = lambda y, c, w=6: f'<path d="M-{w + 3},{y - 2}L-2,{y + 3}L-{w + 1},{y + 4}ZM{w + 3},{y - 2}L2,{y + 3}L{w + 1},{y + 4}Z" fill="{c}"/>'
    head = '<path d="M-16,-222C-16,-242 16,-242 16,-222C16,-206 9,-194 0,-194C-9,-194 -16,-206 -16,-222Z"/>'
    leader = (LEGS + limb("-44,-174 -80,-146 -90,-100", 20) + limb("44,-174 80,-146 90,-100", 20) + TORSO
              + f'<path d="M-36,-190C-54,-184 -58,-170 -54,-152L-40,-112L-44,-88L-12,-84L-8,-150L-16,-197ZM36,-190C54,-184 58,-170 54,-152L40,-112L44,-88L12,-84L8,-150L16,-197Z" fill="#17457f" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
              + f'<path d="M-52,-158L-14,-146M52,-158L14,-146" stroke="{GOLD}" stroke-width="8"/>' + HAIR + eyes(-220, "#fff")
              + energy(-92, -94, 32, "#35d6e8", seed=4) + energy(92, -94, 32, "#35d6e8", seed=7))
    mystic = (f'<path d="M-30,-190L-46,-96L-58,0H58L46,-96L30,-190Z" fill="#5b2a86" stroke="{INK}" stroke-width="5"/><path d="M-10,-186L-16,0H16L10,-186Z"/>'
              '<path d="M-24,-190C-30,-240 -10,-262 4,-264C18,-250 30,-226 24,-190Z"/>' + eyes(-216, "#7fe3ff")
              + '<path d="M-66,0L-66,-268" stroke="currentColor" stroke-width="8" stroke-linecap="round"/>' + limb("-34,-168 -54,-146 -66,-138", 15)
              + '<circle cx="-66" cy="-278" r="17" fill="#7fe3ff" stroke="#121218" stroke-width="5"/>')
    tank = ('<path d="M-40,-96L-64,0H-18L0,-64L18,0H64L40,-96Z"/><path d="M-30,-214L-78,-204C-104,-190 -100,-150 -84,-132L-48,-84H48L84,-132C100,-150 104,-190 78,-204L30,-214Z"/>'
            + limb("-84,-176 -108,-120 -98,-64", 34) + limb("84,-176 108,-120 98,-64", 34)
            + '<path d="M-22,-206L-24,-246L-12,-258H12L24,-246L22,-206Z"/><path d="M-20,-250L-38,-276M20,-250L38,-276" stroke="currentColor" stroke-width="7" stroke-linecap="round"/>'
            + f'<rect x="-15" y="-240" width="30" height="8" fill="#6ee07a"/><path d="M-60,-186L-24,-176L-24,-120L-48,-128ZM60,-186L24,-176L24,-120L48,-128Z" fill="#1c8a6b"/>')
    flyer = (f'<ellipse cy="-128" rx="92" ry="22" fill="none" stroke="{GOLD}" stroke-width="7"/>' + LEGS.replace("-60,0H-26", "-40,6H-22").replace("26,0H60", "22,6H40")
             + limb("-40,-172 -76,-158 -98,-190", 14) + limb("40,-172 76,-158 98,-190", 14) + TORSO + head
             + '<path d="M-16,-226C-22,-262 20,-262 30,-236C44,-232 50,-214 42,-200C34,-216 22,-222 14,-232Z"/>' + eyes(-218, GOLD)
             + f'<path d="M-40,-160L30,-104" stroke="{GOLD}" stroke-width="9"/><circle cx="-100" cy="-198" r="12" fill="{GOLD}"/><circle cx="100" cy="-198" r="12" fill="{GOLD}"/>')
    runner = (LEGS + limb("-43,-172 -62,-138 -30,-146", 15) + limb("43,-172 62,-138 58,-100", 15) + TORSO + head + eyes(-220, "#fff")
              + f'<path d="M-24,-200C-8,-188 10,-188 24,-200L26,-184C10,-174 -10,-174 -26,-184ZM20,-192C60,-204 84,-170 128,-190C96,-156 60,-168 18,-178Z" fill="#ff8a1f" stroke="{INK}" stroke-width="4"/>')
    return (put(630, 418, .9, mystic) + put(1110, 416, .88, runner) + put(752, 424, 1.02, tank)
            + bob(put(1006, 392, .92, flyer), 0, -12, 4) + put(880, 426, 1.2, leader))


def ridge(y=410):
    return f'<path d="M-10,{y + 34}L180,{y + 20}L420,{y + 12}L600,{y}L720,{y + 8}L870,{y - 2}L1010,{y + 8}L1210,{y - 4}V480H-10Z" fill="{INK}"/>'


def coin(x, y, r=1.0):
    return (f'<g transform="translate({x},{y}) scale({r})"><path d="M-62,0V18A62,17 0 0 0 62,18V0" fill="#c98a00" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse rx="62" ry="17" fill="{GOLD}" stroke="{INK}" stroke-width="4"/><ellipse rx="44" ry="10" fill="none" stroke="#c98a00" stroke-width="4"/></g>')


def scene_city():
    return (f'<rect width="{W}" height="{H}" fill="#2a1a5e"/>' + dots(0, 330, RED, 15, 1)
            + f'<circle cx="850" cy="212" r="176" fill="{GOLD}"/>' + dots(190, 392, "#ff8a1f", 13, 1, x0=690, x1=1012)
            + skyline(5, 380, 60, 210, "#4a1c62") + skyline(11, 452, 40, 170, INK, GOLD, x1=690) + skyline(4, 452, 30, 92, INK, GOLD, x0=1010)
            + f'<path d="M690,404H1012V470H690Z" fill="{INK}"/><path d="M676,392H1026V408H676Z" fill="{INK}"/>' + put(850, 394, 1.3, striker()))


def scene_money():
    stacks = "".join(coin(x, 440 - i * 20, 1) for x, n in ((610, 3), (742, 6), (874, 10), (1006, 5), (1138, 2)) for i in range(n))
    return (f'<rect width="{W}" height="{H}" fill="#0b3d3a"/>' + rays(874, 160, "#11574f") + dots(170, 460, "#1c8a6b", 13, 1)
            + stacks + put(874, 244, .8, striker(BLUE, "#123a78", "#ff8a1f")) + coin(690, 130, .5) + coin(1060, 110, .62) + coin(1120, 230, .42))


def scene_heroes():
    return (f'<rect width="{W}" height="{H}" fill="#b3172c"/>' + rays(874, 250, "#d7263d", 26) + dots(210, 460, GOLD, 13, 1, opacity=.9) + ridge() + team())


def scene_versus():
    face = '<path d="M-150,240C-150,150 -92,120 -52,104L-50,70C-86,52 -96,10 -92,-32C-88,-98 -44,-122 6,-120C58,-118 86,-84 84,-40L104,6L84,14L86,40C86,58 74,66 48,62L46,100C100,116 150,150 154,240Z"/>'
    left = put(690, 236, 1.02, face, colour=INK) + f'<path d="M716,196L768,186L760,208Z" fill="#7fe3ff"/>'
    right = put(1090, 236, 1.02, face, True, INK) + f'<path d="M1064,196L1012,186L1020,208Z" fill="{GOLD}"/>'
    bolt = "M930,-10L850,196L906,190L826,470L984,150L920,160L1000,-10Z"
    return (f'<rect width="{W}" height="{H}" fill="{BLUE}"/>' + dots(60, 460, "#123a78", 13, 1)
            + f'<path d="M930,-10L850,196L906,190L826,470H1210V-10Z" fill="{RED}"/>' + dots(60, 460, "#8f1226", 13, 1, x0=990, x1=1205)
            + left + right + f'<path d="{bolt}" fill="#fff" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')


def scene_impact():
    return (f'<rect width="{W}" height="{H}" fill="#101a3d"/>' + rays(860, 214, "#1b2c66", 30) + dots(200, 460, BLUE, 13, 1)
            + skyline(21, 456, 40, 150, INK, GOLD) + burst(860, 206, 214, RED, 18, seed=3) + burst(860, 206, 158, GOLD, 16, seed=8) + burst(860, 206, 98, "#fff", 14, seed=2)
            + bob(put(860, 214, 1.22, leaper()), 0, 10, 3))


def scene_shelf():
    rnd, x, out = random.Random(9), 600, []
    while x < 1190:
        w, h = rnd.randint(22, 46), rnd.randint(210, 300)
        c = rnd.choice([RED, BLUE, GOLD, "#fff", "#1c8a6b"])
        out.append(f'<g><rect x="{x}" y="{396 - h}" width="{w}" height="{h}" fill="{c}" stroke="{INK}" stroke-width="5"/>'
                   f'<path d="M{x + 7},{396 - h + 28}h{w - 14}M{x + 7},{396 - 34}h{w - 14}" stroke="{INK}" stroke-width="5"/></g>')
        x += w
    return (f'<rect width="{W}" height="{H}" fill="#e8a400"/>' + rays(890, 230, GOLD, 24) + dots(230, 460, RED, 12, 1, opacity=.75)
            + "".join(out) + f'<rect x="570" y="396" width="640" height="20" fill="{INK}"/>')


def scene_lab():
    glass = (f'<path d="M1006,320L1110,430" stroke="{INK}" stroke-width="44" stroke-linecap="round"/><path d="M1012,326L1104,424" stroke="{RED}" stroke-width="26" stroke-linecap="round"/>'
             f'<circle cx="880" cy="206" r="164" fill="{PAPER}" stroke="{INK}" stroke-width="22"/>')
    bars = "".join(f'<rect x="{x}" y="{300 - h}" width="42" height="{h}" fill="{c}" stroke="{INK}" stroke-width="6"/>'
                   for x, h, c in ((776, 70, BLUE), (834, 124, BLUE), (892, 178, RED), (950, 96, RED)))
    return (f'<rect width="{W}" height="{H}" fill="#17457f"/>' + rays(880, 206, BLUE, 26) + dots(210, 460, "#0c2a52", 13, 1) + glass + bars
            + f'<path d="M762,302H1006" stroke="{INK}" stroke-width="8"/><path d="M784,118C810,84 850,68 884,70" fill="none" stroke="#fff" stroke-width="14" stroke-linecap="round"/>')


SCENES = {"city": scene_city, "money": scene_money, "heroes": scene_heroes, "versus": scene_versus,
          "impact": scene_impact, "shelf": scene_shelf, "lab": scene_lab}


def uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def drawing(name):
    # Still artwork for people who ask their device for less motion
    calm = "<style>@media (prefers-reduced-motion: reduce){animate,animateTransform{display:none}}</style>"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMaxYMid slice">{calm}{SCENES[name]()}</svg>')


@lru_cache
def scene(name):
    return uri(drawing(name))


@lru_cache
def cover():
    """The front cover, shown once when the dashboard opens."""
    font = base64.b64encode((Path(__file__).resolve().parents[1] / "static/bangers-latin-400-normal.woff2").read_bytes()).decode()
    text = 'font-family="B" text-anchor="middle" stroke-linejoin="round" paint-order="stroke"'
    return uri(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="xMidYMid slice">
<style>@font-face{{font-family:B;src:url(data:font/woff2;base64,{font})}}</style>
<rect width="1600" height="1000" fill="#2a1a5e"/>{rays(800, 640, "#3a2478", 30)}
<g transform="translate(-820,130) scale(1.9)">{dots(40, 330, RED, 15, 1, x0=420, x1=1290)}<circle cx="850" cy="232" r="176" fill="{GOLD}"/>{dots(210, 410, "#ff8a1f", 13, 1, x0=690, x1=1012)}
{skyline(5, 400, 60, 190, "#4a1c62", x0=420, x1=1300)}{skyline(11, 470, 40, 150, INK, GOLD, x0=420, x1=692)}{skyline(4, 470, 30, 130, INK, GOLD, x0=1010, x1=1300)}
<path d="M676,412H1026V428H1012V480H690V428H676Z" fill="{INK}"/>{put(850, 414, 1.24, striker())}</g>
<text x="800" y="190" font-size="190" fill="#fff" stroke="{INK}" stroke-width="26" {text} letter-spacing="4">AFTER ENDGAME</text>
<text x="800" y="262" font-size="54" fill="{GOLD}" stroke="{INK}" stroke-width="12" {text} letter-spacing="3">A BOX OFFICE STORY IN SEVEN PAGES</text>
</svg>''')


@lru_cache
def leaf(name):
    """A page being turned: the last page's artwork on black paper."""
    return uri(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" preserveAspectRatio="none">
<rect width="1600" height="1000" fill="{NIGHT}" stroke="{PAPER}" stroke-width="6"/><svg x="60" y="60" width="1480" height="540" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">{SCENES[name]()}</svg>
<g fill="none" stroke="{PAPER}" stroke-width="7"><rect x="60" y="60" width="1480" height="540"/></g>
<g stroke="{PAPER}" stroke-width="7"><rect x="60" y="630" width="480" height="310" fill="{GOLD}"/><rect x="570" y="630" width="480" height="310" fill="{RED}"/><rect x="1080" y="630" width="460" height="310" fill="{BLUE}"/></g>
{dots(700, 935, "#e8a400", 13, 1, x0=72, x1=532)}{dots(700, 935, "#8f1226", 13, 1, x0=582, x1=1042)}{dots(700, 935, "#123a78", 13, 1, x0=1092, x1=1532)}</svg>''')
