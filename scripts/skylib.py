"""
skylib — the tiny rendering kit behind the observatory profile.

Everything here produces plain SVG strings. Fonts are subset to only the
glyphs each file uses and embedded as base64 WOFF2, so the images look the
same on every machine and GitHub never has to fetch anything.
"""
from __future__ import annotations

import base64
import io
import math
import random
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT / "fonts"

# ── palette ────────────────────────────────────────────────────────────────
INK = "#ece6d6"        # warm plate-white
DIM = "#8a8f9e"
FAINT = "#3a4050"
GOLD = "#f2c66d"
ICE = "#9cc4ff"
ROSE = "#ff9a8b"
MINT = "#9fe3c1"
LILAC = "#c9a7ff"
TINTS = [GOLD, ICE, ROSE, MINT, LILAC]
BG0, BG1 = "#03040a", "#0a0f1f"

LIGHT_INK = "#1b1f2a"
LIGHT_DIM = "#5b6272"

FONTS = {
    "si": ("serif-italic.ttf", "Georgia, 'Times New Roman', serif", "italic"),
    "s": ("serif.ttf", "Georgia, 'Times New Roman', serif", "normal"),
    "m": ("mono.ttf", "ui-monospace, Menlo, Consolas, monospace", "normal"),
    "mb": ("mono-bold.ttf", "ui-monospace, Menlo, Consolas, monospace", "normal"),
}

GREEK = "αβγδεζηθικλμνξοπρστυφχψω"


# ── fonts ──────────────────────────────────────────────────────────────────
@lru_cache(None)
def _ttfont(key):
    from fontTools.ttLib import TTFont
    return TTFont(FONT_DIR / FONTS[key][0])


@lru_cache(None)
def _metrics(key):
    f = _ttfont(key)
    return f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm


def measure(text: str, font: str = "m", size: float = 12, ls: float = 0) -> float:
    """Real advance width of `text` in px, read from the font's own metrics."""
    cmap, hmtx, upem = _metrics(font)
    w = 0
    for ch in text:
        g = cmap.get(ord(ch))
        w += hmtx[g][0] if g else upem * 0.5
    return w / upem * size + ls * max(len(text) - 1, 0)


def fit_size(text, font, max_w, start, minimum=8, ls=0):
    s = start
    while s > minimum and measure(text, font, s, ls) > max_w:
        s -= 0.5
    return s


def wrap(text: str, font: str, size: float, max_w: float, max_lines: int = 99):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if measure(trial, font, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines[-1] and measure(lines[-1] + "…", font, size) > max_w:
            lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1].rstrip(" ,.;") + "…"
    return lines


def _font_face(key, chars):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = True
    f = TTFont(FONT_DIR / FONTS[key][0])
    s = subset.Subsetter(opts)
    s.populate(text="".join(sorted(chars)) + " ")
    s.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    fam, fallback, style = key, FONTS[key][1], FONTS[key][2]
    return (f"@font-face{{font-family:'{fam}x';src:url(data:font/woff2;base64,{b64}) format('woff2');}}"
            f".{key}{{font-family:'{fam}x',{fallback};font-style:normal;}}")


# ── svg document ───────────────────────────────────────────────────────────
class Svg:
    def __init__(self, w, h, title="", rounded=18):
        self.w, self.h, self.title, self.rounded = w, h, title, rounded
        self.defs: list[str] = []
        self.css: list[str] = []
        self.body: list[str] = []
        self.chars = {k: set() for k in FONTS}

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, font="m", size=12, fill=INK, anchor="start", ls=0,
             opacity=1.0, cls="", extra=""):
        self.chars[font].update(str(s))
        attrs = f'x="{x:.1f}" y="{y:.1f}" class="{(font + " " + cls).strip()}" font-size="{size}" fill="{fill}"'
        if anchor != "start":
            attrs += f' text-anchor="{anchor}"'
        if ls:
            attrs += f' letter-spacing="{ls}"'
        if opacity != 1:
            attrs += f' opacity="{opacity:.2f}"'
        if extra:
            attrs += " " + extra
        self.add(f"<text {attrs}>{escape(str(s))}</text>")

    def render(self):
        faces = "".join(_font_face(k, v) for k, v in self.chars.items() if v)
        css = faces + "".join(self.css) + (
            "@media (prefers-reduced-motion: reduce){*{animation:none!important}}")
        clip = ""
        if self.rounded:
            self.defs.append(f'<clipPath id="plate"><rect width="{self.w}" height="{self.h}" rx="{self.rounded}"/></clipPath>')
            clip = ' clip-path="url(#plate)"'
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img" aria-label="{escape(self.title)}">'
            f"<title>{escape(self.title)}</title>"
            f"<defs><style>{css}</style>{''.join(self.defs)}</defs>"
            f"<g{clip}>{''.join(self.body)}</g></svg>"
        )

    def save(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(self.render(), encoding="utf-8")
        return path


# ── shared motion ──────────────────────────────────────────────────────────
BASE_CSS = """
.tw{animation:tw 4s ease-in-out infinite}
@keyframes tw{0%,100%{opacity:1}50%{opacity:.25}}
.ln{stroke-dasharray:1;stroke-dashoffset:0;animation:draw 2.6s cubic-bezier(.6,0,.2,1) both}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
.pop{animation:pop .9s ease-out both}
@keyframes pop{from{opacity:0}to{opacity:1}}
.spin{transform-box:view-box;animation:spin 240s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.shoot{animation:shoot 11s linear infinite}
@keyframes shoot{0%{opacity:0;transform:var(--a)}1%{opacity:1}7%{opacity:0;transform:var(--b)}100%{opacity:0;transform:var(--b)}}
"""


def base_defs(svg: Svg):
    svg.css.append(BASE_CSS)
    svg.defs.append(
        f'<radialGradient id="halo"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        f'<stop offset=".25" stop-color="{GOLD}" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="haloIce"><stop offset="0" stop-color="#fff" stop-opacity=".9"/>'
        f'<stop offset=".25" stop-color="{ICE}" stop-opacity=".3"/>'
        f'<stop offset="1" stop-color="{ICE}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="tail" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="150" y2="0">'
        f'<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
        f'<filter id="blur40" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>'
        f'<filter id="blur8" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter>'
    )


def sky_background(svg: Svg, rng: random.Random, milky=True, band=((-80, 0.9), (1.08, 0.12))):
    w, h = svg.w, svg.h
    svg.defs.append(
        f'<radialGradient id="sky" cx=".3" cy=".15" r="1.1"><stop offset="0" stop-color="{BG1}"/>'
        f'<stop offset="1" stop-color="{BG0}"/></radialGradient>')
    svg.add(f'<rect width="{w}" height="{h}" fill="url(#sky)"/>')
    if milky:
        (x0f, y0f), (x1f, y1f) = band
        x0, y0, x1, y1 = x0f, y0f * h, x1f * w, y1f * h
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        L = math.hypot(x1 - x0, y1 - y0)
        svg.add(f'<g transform="translate({cx:.0f} {cy:.0f}) rotate({ang:.1f})" filter="url(#blur40)">'
                f'<ellipse rx="{L*0.48:.0f}" ry="{h*0.16:.0f}" fill="#3b4a7a" opacity=".22"/>'
                f'<ellipse cx="{-L*0.1:.0f}" rx="{L*0.25:.0f}" ry="{h*0.07:.0f}" fill="{GOLD}" opacity=".06"/>'
                f'<ellipse cx="{L*0.18:.0f}" cy="8" rx="{L*0.2:.0f}" ry="{h*0.05:.0f}" fill="#7a5c9e" opacity=".12"/></g>')
        dust = []
        for _ in range(int(w * 0.75)):
            t = rng.random()
            off = rng.gauss(0, h * 0.075)
            px = x0 + (x1 - x0) * t - math.sin(math.radians(ang)) * off
            py = y0 + (y1 - y0) * t + math.cos(math.radians(ang)) * off
            dust.append(f"M{px:.1f} {py:.1f}h.01")
        svg.add(f'<path d="{"".join(dust)}" stroke="#cfd6ff" stroke-width="1.1" stroke-linecap="round" opacity=".28"/>')


def field_stars(svg: Svg, rng, n, box=None, twinkle=0.18, avoid=None):
    x0, y0, x1, y1 = box or (0, 0, svg.w, svg.h)
    out = []
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if avoid and avoid(x, y):
            continue
        m = rng.random() ** 3          # most stars faint, few bright
        r = 0.35 + m * 1.5
        op = 0.25 + m * 0.75
        col = rng.choice(["#ffffff", "#ffffff", "#ffffff", "#dfe8ff", "#fff1d6", "#ffd9c9"])
        if rng.random() < twinkle:
            out.append(f'<circle class="tw" cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{col}" opacity="{op:.2f}" '
                       f'style="animation-delay:-{rng.uniform(0,6):.1f}s;animation-duration:{rng.uniform(2.5,6):.1f}s"/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{col}" opacity="{op:.2f}"/>')
    svg.add("".join(out))


def star(svg: Svg, x, y, mag=1.0, tint=GOLD, delay=0.0, twinkle=True, halo=True, spikes=None):
    """A catalogued star. mag in 0..1 (1 = brightest)."""
    r = 1.3 + mag * 2.6
    spikes = mag > 0.6 if spikes is None else spikes
    g = [f'<g class="pop" style="animation-delay:{delay:.2f}s">']
    if halo:
        hid = "haloIce" if tint == ICE else "halo"
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*5.5:.1f}" fill="url(#{hid})" opacity="{0.35+mag*0.45:.2f}"/>')
    inner = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="#fff"/>'
    if spikes:
        L = r * 4.2
        inner += (f'<path d="M{x-L:.1f} {y:.1f}H{x+L:.1f}M{x:.1f} {y-L:.1f}V{y+L:.1f}" stroke="#fff" '
                  f'stroke-width=".6" opacity=".7"/>')
    if twinkle:
        inner = (f'<g class="tw" style="animation-delay:-{(x*7+y*3)%5:.1f}s;'
                 f'animation-duration:{3+(x+y)%3:.1f}s">{inner}</g>')
    g.append(inner + "</g>")
    svg.add("".join(g))


def constellation_line(svg: Svg, pts, delay=0.0, color=GOLD, width=1.0, opacity=0.55, dur=None, dash=None):
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    style = f"animation-delay:{delay:.2f}s" + (f";animation-duration:{dur}s" if dur else "")
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    cls = "" if dash else ' class="ln" pathLength="1"'
    svg.add(f'<path{cls} d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}" style="{style}"{extra}/>')


def plate_frame(svg: Svg, inset=16, numbers=True, color=DIM):
    """Thin border with ruler ticks, like the edge of a photographic sky plate."""
    w, h, i = svg.w, svg.h, inset
    p = [f'<rect x="{i}" y="{i}" width="{w-2*i}" height="{h-2*i}" rx="6" fill="none" stroke="{color}" '
         f'stroke-width=".6" opacity=".55"/>']
    ticks = []
    for x in range(i + 10, w - i, 10):
        L = 7 if (x - i) % 100 == 0 else 4 if (x - i) % 50 == 0 else 2
        ticks.append(f"M{x} {i}v{L}M{x} {h-i}v{-L}")
    for y in range(i + 10, h - i, 10):
        L = 7 if (y - i) % 100 == 0 else 4 if (y - i) % 50 == 0 else 2
        ticks.append(f"M{i} {y}h{L}M{w-i} {y}h{-L}")
    p.append(f'<path d="{"".join(ticks)}" stroke="{color}" stroke-width=".6" opacity=".45"/>')
    for cx, cy in ((i, i), (w - i, i), (i, h - i), (w - i, h - i)):
        p.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="none" stroke="{color}" stroke-width=".6" opacity=".6"/>')
    svg.add("".join(p))


def star4(x, y, r, thin=0.22):
    """Four-point sparkle path (used instead of a ✦ glyph, which fonts lack)."""
    t = r * thin
    return (f"M{x} {y-r}Q{x+t} {y-t} {x+r} {y}Q{x+t} {y+t} {x} {y+r}"
            f"Q{x-t} {y+t} {x-r} {y}Q{x-t} {y-t} {x} {y-r}Z")


def mst(points):
    """Minimum spanning tree edges (Prim). Real constellations look like this."""
    if len(points) < 2:
        return []
    seen, edges = {0}, []
    while len(seen) < len(points):
        best = None
        for i in seen:
            for j in range(len(points)):
                if j in seen:
                    continue
                d = math.dist(points[i], points[j])
                if best is None or d < best[0]:
                    best = (d, i, j)
        edges.append((best[1], best[2]))
        seen.add(best[2])
    return edges


def reticle(svg: Svg, x, y, r=16, color=GOLD, label=None, side="right"):
    g = (f'<g opacity=".9"><circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{color}" stroke-width=".8" '
         f'stroke-dasharray="3 4"/><path d="M{x-r-8} {y}h8M{x+r} {y}h8M{x} {y-r-8}v8M{x} {y+r}v8" '
         f'stroke="{color}" stroke-width=".8"/></g>')
    svg.add(g)
    if label:
        lx = x + r + 14 if side == "right" else x - r - 14
        anchor = "start" if side == "right" else "end"
        svg.add(f'<path d="M{x + (r if side=="right" else -r) + 8:.0f} {y}l6 -14" stroke="{color}" stroke-width=".6" fill="none"/>')
        svg.text(lx, y - 17, label, "m", 10.5, color, anchor, ls=1.5)


def shooting_star(svg: Svg, start, end, delay=2.0, period=11):
    ang = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    a = f"translate({start[0]}px,{start[1]}px) rotate({ang:.1f}deg)"
    b = f"translate({end[0]}px,{end[1]}px) rotate({ang:.1f}deg)"
    svg.add(f'<g class="shoot" style="--a:{a};--b:{b};animation-delay:{delay}s;animation-duration:{period}s;opacity:0">'
            f'<line x1="-150" y1="0" x2="0" y2="0" stroke="url(#tail)" stroke-width="1.4" transform="translate(150 0)"/>'
            f'<circle cx="150" r="1.6" fill="#fff"/></g>')


# ── constellation alphabet ─────────────────────────────────────────────────
# Each glyph is a set of polylines on a 4×6 grid; every vertex becomes a star.
GLYPHS = {
    "A": [[(0, 6), (1, 3), (2, 0), (3, 3), (4, 6)], [(1, 3), (3, 3)]],
    "B": [[(0, 6), (0, 3), (0, 0), (3, 0), (4, 1.5), (3, 3), (0, 3)], [(3, 3), (4, 4.5), (3, 6), (0, 6)]],
    "C": [[(4, 0.6), (2, 0), (0, 1.6), (0, 4.4), (2, 6), (4, 5.4)]],
    "D": [[(0, 0), (0, 6), (2.6, 6), (4, 4.2), (4, 1.8), (2.6, 0), (0, 0)]],
    "E": [[(4, 0), (0, 0), (0, 3), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 3), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 0.8), (2, 0), (0, 1.6), (0, 4.4), (2, 6), (4, 5), (4, 3.4), (2.4, 3.4)]],
    "H": [[(0, 0), (0, 3), (0, 6)], [(4, 0), (4, 3), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(1, 0), (2, 0), (3, 0)], [(2, 0), (2, 6)], [(1, 6), (2, 6), (3, 6)]],
    "J": [[(4, 0), (4, 4.4), (2.6, 6), (1.2, 6), (0, 4.6)]],
    "K": [[(0, 0), (0, 3.6), (0, 6)], [(4, 0), (1.6, 2.1), (0, 3.6)], [(1.6, 2.1), (4, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3.2), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(2, 0), (0, 1.6), (0, 4.4), (2, 6), (4, 4.4), (4, 1.6), (2, 0)]],
    "P": [[(0, 6), (0, 3), (0, 0), (3, 0), (4, 1.5), (3, 3), (0, 3)]],
    "Q": [[(2, 0), (0, 1.6), (0, 4.4), (2, 6), (4, 4.4), (4, 1.6), (2, 0)], [(2.6, 4.4), (4.3, 6.4)]],
    "R": [[(0, 6), (0, 3), (0, 0), (3, 0), (4, 1.5), (3, 3), (0, 3)], [(3, 3), (4, 6)]],
    "S": [[(4, 0.8), (2.4, 0), (0.4, 0.6), (0, 2), (4, 4), (3.6, 5.4), (1.6, 6), (0, 5.2)]],
    "T": [[(0, 0), (2, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.4), (2, 6), (4, 4.4), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (1, 6), (2, 2.4), (3, 6), (4, 0)]],
    "X": [[(0, 0), (2, 3), (4, 6)], [(4, 0), (2, 3), (0, 6)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    "0": [[(2, 0), (0, 1.6), (0, 4.4), (2, 6), (4, 4.4), (4, 1.6), (2, 0)]],
    "1": [[(0.8, 1.2), (2, 0), (2, 6)]],
    "2": [[(0, 1.2), (1.6, 0), (3.4, 0.4), (4, 2), (0, 6), (4, 6)]],
    "3": [[(0, 0.6), (3, 0), (4, 1.4), (2, 3)], [(2, 3), (4, 4.4), (3, 6), (0, 5.4)]],
    "4": [[(3, 6), (3, 0), (0, 4), (4, 4)]],
    "5": [[(4, 0), (0.4, 0), (0, 2.8), (3, 2.6), (4, 4.2), (3, 6), (0, 5.6)]],
    "6": [[(3.6, 0), (1, 1.4), (0, 4.4), (2, 6), (4, 4.6), (3, 3), (0, 3.4)]],
    "7": [[(0, 0), (4, 0), (1.6, 6)]],
    "8": [[(2, 3), (0.4, 1.4), (2, 0), (3.6, 1.4), (2, 3), (0, 4.6), (2, 6), (4, 4.6), (2, 3)]],
    "9": [[(4, 2.6), (1, 3), (0, 1.4), (2, 0), (4, 1.4), (3, 4.6), (0.4, 6)]],
    "-": [[(0.6, 3), (3.4, 3)]],
    ".": [[(2, 6)]],
}
GLYPH_W, GLYPH_GAP, SPACE_W = 4, 2.3, 3.2


def text_constellation(text: str, rng: random.Random, jitter=0.13):
    """Returns (stars, lines) in glyph units. stars: [(x,y,weight)]; lines: [[idx,...]]."""
    stars, index, lines = [], {}, []
    cx = 0.0
    for ch in text.upper():
        if ch == " ":
            cx += SPACE_W
            continue
        strokes = GLYPHS.get(ch)
        if not strokes:
            cx += SPACE_W
            continue
        for stroke in strokes:
            idxs = []
            for (gx, gy) in stroke:
                key = (round(cx + gx, 2), round(gy, 2))
                if key not in index:
                    index[key] = len(stars)
                    stars.append([key[0] + rng.uniform(-jitter, jitter),
                                  key[1] + rng.uniform(-jitter, jitter), 0])
                stars[index[key]][2] += 1
                idxs.append(index[key])
            lines.append(idxs)
        cx += GLYPH_W + GLYPH_GAP
    width = cx - GLYPH_GAP if text.strip() else 0
    return stars, lines, width
