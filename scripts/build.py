#!/usr/bin/env python3
"""
Builds the whole observatory profile from profile.toml:

  assets/hero.svg              plate I   — your name, drawn as a constellation
  assets/chart.svg             plate II  — a rotating planisphere of your toolkit
  assets/obj-NN.svg            plate III — one photographic plate per project
  assets/footer.svg            horizon + observatory dome + sign-off
  assets/{dark,light}/sec-*.svg  section headers (follow GitHub's theme)
  assets/{dark,light}/link-*.svg clickable plate-tags
  assets/sky.svg               plate V   — written by scripts/sky.py (demo data if absent)
  README.md

usage:  python3 scripts/build.py
"""
from __future__ import annotations

import hashlib
import math
import random
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from skylib import *  # noqa: E402,F403
import skylib as K    # noqa: E402

ROOT = K.ROOT
A = ROOT / "assets"


def seed_of(s: str) -> int:
    return int(hashlib.sha1(s.encode()).hexdigest()[:8], 16)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "x"


ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII"]


# ═══════════════════════════════════════════════════════════════ PLATE I ══
def hero(cfg):
    idn = cfg["identity"]
    W, H = 1200, 540
    rng = random.Random(seed_of(idn["name"]))
    svg = Svg(W, H, f"{idn['name']} — {idn['tagline']}")
    base_defs(svg)
    sky_background(svg, rng, band=((-60, 0.95), (1.06, 0.05)))

    # name constellation geometry
    stars, lines, uw = text_constellation(idn["constellation"], rng)
    scale = min(24, 1020 / max(uw, 1))
    gh = 6 * scale
    ox = (W - uw * scale) / 2
    oy = 130 + (150 - gh) / 2
    P = [(ox + x * scale, oy + y * scale, wgt) for x, y, wgt in stars]

    def near_name(x, y):
        return ox - 30 < x < ox + uw * scale + 30 and oy - 30 < y < oy + gh + 30

    field_stars(svg, rng, 520, avoid=near_name)
    plate_frame(svg)

    # header strip
    svg.text(44, 52, "PLATE I — THE OBSERVER", "m", 11, DIM, ls=3)
    svg.text(W - 44, 52, f"{idn['coords']} · {idn['location'].upper()}", "m", 11, DIM, "end", ls=2)

    # constellation lines, drawn left→right
    for i, idxs in enumerate(lines):
        pts = [(P[j][0], P[j][1]) for j in idxs]
        x_first = pts[0][0]
        constellation_line(svg, pts, delay=0.3 + (x_first - ox) / (uw * scale) * 2.2,
                           color=GOLD, width=1.1, opacity=0.6)
    # stars
    order = sorted(range(len(P)), key=lambda i: P[i][0])
    weights = [p[2] for p in P]
    for i in order:
        x, y, wgt = P[i]
        mag = min(1, 0.35 + 0.25 * wgt + rng.random() * 0.3)
        star(svg, x, y, mag=mag, delay=0.2 + (x - ox) / (uw * scale) * 2.2)
    # Bayer letters on the brightest few
    bright = sorted(range(len(P)), key=lambda i: (-weights[i], P[i][0]))[:6]
    for k, i in enumerate(sorted(bright, key=lambda i: P[i][0])):
        svg.text(P[i][0] + 9, P[i][1] - 9, K.GREEK[k], "m", 12, GOLD, opacity=0.85,
                 cls="pop", extra=f'style="animation-delay:{2.6 + k*0.1:.1f}s"')

    # crosshair "now" status on a field star in the upper right
    rx, ry = W - 120, 104
    svg.add(f'<circle cx="{rx}" cy="{ry}" r="1.8" fill="#fff"/>')
    status = idn.get("status", "")
    status = [status] if isinstance(status, str) else status
    reticle(svg, rx, ry, 13, GOLD, None)
    if status:
        svg.add(f'<path d="M{rx-21} {ry}l-6 -14h-8" stroke="{GOLD}" stroke-width=".6" fill="none"/>')
        for k, ln in enumerate(status):
            svg.text(rx - 40, ry - 10 + (k - 0.5) * 15, ln.upper(), "m", 10.5 if k else 11,
                     GOLD if k == 0 else INK, "end", ls=1.6, opacity=1 if k == 0 else 0.75)

    # tagline + tags
    ty = oy + gh + 92
    size = fit_size(idn["tagline"], "si", 1000, 44)
    svg.text(W / 2, ty, idn["tagline"], "si", size, INK, "middle", cls="pop",
             extra='style="animation-delay:1.4s"')
    tags = idn.get("tags", [])
    if tags:
        sep = "   ·   "
        line = sep.join(tags)
        ts = fit_size(line, "m", 1040, 12, 9, ls=2.6)
        svg.text(W / 2, ty + 46, line, "m", ts, DIM, "middle", ls=2.6)

    # legend + figure caption
    lx = 44
    svg.text(lx, H - 40, "MAG", "m", 10, DIM, ls=2)
    for k, r in enumerate([3.6, 2.8, 2.0, 1.3, 0.8]):
        svg.add(f'<circle cx="{lx + 46 + k*16}" cy="{H-44}" r="{r}" fill="#fff" opacity="{1 - k*0.15:.2f}"/>')
    svg.text(W - 44, H - 40, f"fig. 1 — {idn['name'].lower()}, as seen from {idn['location'].split(',')[0].lower()}",
             "si", 15, DIM, "end")

    shooting_star(svg, (980, 40), (760, 170), delay=3.5, period=12)
    shooting_star(svg, (300, 60), (150, 150), delay=9.5, period=17)
    return svg.save(A / "hero.svg")


# ══════════════════════════════════════════════════════════════ PLATE II ══
def chart(cfg):
    groups = cfg["constellations"]
    rows = sum(len(g["skills"]) for g in groups)
    W, H = 1200, max(780, int(250 + len(groups) * 50 + rows * 19))
    rng = random.Random(7)
    svg = Svg(W, H, "Star chart of skills: " + "; ".join(
        f"{g['name']} ({g['gloss']}): " + ", ".join(s[0] for s in g["skills"]) for g in groups))
    base_defs(svg)
    sky_background(svg, rng, milky=False)
    field_stars(svg, rng, 300, twinkle=0.1, avoid=lambda x, y: x > 770 and 90 < y < H - 60)
    plate_frame(svg)
    svg.text(44, 52, "PLATE II — STAR CHART OF THE TOOLKIT", "m", 11, DIM, ls=3)

    cx, cy, R = 400, H / 2 + 20, 292
    svg.add(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#05070f" opacity=".85"/>')
    svg.add(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{INK}" stroke-width="1" opacity=".55"/>')

    # rotating graduated ring
    ring = [f'<g class="spin" style="transform-origin:{cx}px {cy}px">']
    ticks = []
    for d10 in range(0, 3600, 25):
        d = d10 / 10
        a = math.radians(d)
        L = 14 if d % 15 == 0 else 8 if d % 5 == 0 else 4
        x0, y0 = cx + R * math.cos(a), cy + R * math.sin(a)
        x1, y1 = cx + (R + L) * math.cos(a), cy + (R + L) * math.sin(a)
        ticks.append(f"M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}")
    ring.append(f'<path d="{"".join(ticks)}" stroke="{INK}" stroke-width=".7" opacity=".5"/>')
    ring.append(f'<circle cx="{cx}" cy="{cy}" r="{R+18}" fill="none" stroke="{INK}" stroke-width=".5" opacity=".3"/>')
    svg.body.append("".join(ring))
    for h in range(24):
        a = math.radians(h * 15 - 90)
        x, y = cx + (R + 32) * math.cos(a), cy + (R + 32) * math.sin(a) + 3.5
        svg.text(x, y, f"{h}h", "m", 9.5, DIM, "middle")
    svg.add("</g>")

    # grid: declination circles, hour spokes, ecliptic
    grid = []
    for r in (R / 3, 2 * R / 3):
        grid.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.0f}" fill="none" stroke="{ICE}" stroke-width=".5" '
                    f'stroke-dasharray="2 5" opacity=".35"/>')
    for k in range(12):
        a = math.radians(k * 30)
        grid.append(f'<path d="M{cx + 10*math.cos(a):.1f} {cy + 10*math.sin(a):.1f}L{cx + R*math.cos(a):.1f} '
                    f'{cy + R*math.sin(a):.1f}" stroke="{ICE}" stroke-width=".4" opacity=".22"/>')
    grid.append(f'<ellipse cx="{cx+40}" cy="{cy-30}" rx="{R*0.86:.0f}" ry="{R*0.5:.0f}" transform="rotate(-23.4 {cx+40} {cy-30})" '
                f'fill="none" stroke="{GOLD}" stroke-width=".7" stroke-dasharray="6 6" opacity=".35"/>')
    grid.append(f'<path d="M{cx-6} {cy}h12M{cx} {cy-6}v12" stroke="{INK}" stroke-width=".8" opacity=".6"/>')
    svg.add("".join(grid))
    svg.text(cx + 215, cy - 252, "ECLIPTIC", "m", 8.5, GOLD, opacity=0.6, ls=2)

    # place constellations in sectors, with real label-collision checks
    n = len(groups)
    placed_all, boxes = [], []

    def overlaps(b):
        return any(b[0] < o[2] and b[2] > o[0] and b[1] < o[3] and b[3] > o[1] for o in boxes)

    def inside(b):
        return all(math.dist((x, y), (cx, cy)) < R - 8 for x in (b[0], b[2]) for y in (b[1], b[3]))

    for gi, g in enumerate(groups):
        mid = 2 * math.pi * (gi + 0.5) / n - math.pi / 2
        lx, ly = cx + R * 0.80 * math.cos(mid), cy + R * 0.80 * math.sin(mid)
        hw = max(measure(g["name"], "si", 26), measure(g["gloss"].upper(), "m", 8.5, 2)) / 2 + 8
        boxes.append((lx - hw, ly - 24, lx + hw, ly + 24))

    for gi, g in enumerate(groups):
        tint = K.TINTS[gi % len(K.TINTS)]
        a0 = 2 * math.pi * gi / n - math.pi / 2
        a1 = 2 * math.pi * (gi + 1) / n - math.pi / 2
        pad = 0.12
        grng = random.Random(seed_of(g["name"]))
        pts, labels = [], []
        for name, lvl in g["skills"]:
            tw = measure(name, "m", 10.5)
            best = None
            for attempt in range(1500):
                a = grng.uniform(a0 + pad, a1 - pad)
                r = grng.uniform(R * 0.14, R * 0.74)
                p = (cx + r * math.cos(a), cy + r * math.sin(a))
                if any(math.dist(p, q) < 44 for q in pts + placed_all):
                    continue
                for right in ((True, False) if p[0] < cx + R * 0.3 else (False, True)):
                    lb = (p[0] + 6, p[1] - 9, p[0] + 14 + tw, p[1] + 7) if right else \
                         (p[0] - 14 - tw, p[1] - 9, p[0] - 6, p[1] + 7)
                    sb = (p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7)
                    if inside(lb) and not overlaps(lb) and not overlaps(sb):
                        best = (p, right, lb, sb)
                        break
                if best:
                    break
            if not best:  # give up gracefully
                best = (p, True, (p[0], p[1], p[0], p[1]), (p[0], p[1], p[0], p[1]))
            p, right, lb, sb = best
            boxes += [lb, sb]
            pts.append(p)
            labels.append(right)
        placed_all += pts
        for k, (i, j) in enumerate(mst(pts)):
            constellation_line(svg, [pts[i], pts[j]], delay=0.4 + gi * 0.5 + k * 0.12,
                               color=tint, width=0.9, opacity=0.55, dur=1.2)
        for (name, lvl), (x, y), right in zip(g["skills"], pts, labels):
            star(svg, x, y, mag=(lvl - 1) / 4, tint=tint, delay=0.2 + gi * 0.5, halo=lvl >= 3,
                 spikes=lvl >= 4)
            svg.text(x + (10 if right else -10), y + 4, name, "m", 10.5, INK, "start" if right else "end",
                     opacity=0.85)
        mid = 2 * math.pi * (gi + 0.5) / n - math.pi / 2
        lab = (cx + R * 0.80 * math.cos(mid), cy + R * 0.80 * math.sin(mid))
        svg.text(lab[0], lab[1], g["name"], "si", 26, tint, "middle", opacity=0.95)
        svg.text(lab[0], lab[1] + 16, g["gloss"].upper(), "m", 8.5, DIM, "middle", ls=2)

    # index stellarum
    x0, x1 = 790, 1156
    svg.text(x0, 112, "INDEX STELLARUM", "m", 11, INK, ls=3)
    svg.text(x0, 132, "lower magnitude = brighter = more fluent", "si", 14, DIM)
    avail = H - 70 - 160
    rh = min(21, (H - 90 - 176 - len(groups) * 28) / max(rows + len(groups), 1))
    y = 176
    for gi, g in enumerate(groups):
        tint = K.TINTS[gi % len(K.TINTS)]
        svg.add(f'<path d="{star4(x0 + 6, y - 7, 6)}" fill="{tint}"/>')
        svg.text(x0 + 20, y, g["name"], "si", 22, tint)
        svg.text(x1, y, g["gloss"].upper(), "m", 8.5, DIM, "end", ls=2)
        y += rh + 6
        for k, (name, lvl) in enumerate(sorted(g["skills"], key=lambda s: -s[1])):
            mag = 6.0 - lvl * 1.1
            svg.text(x0 + 20, y, K.GREEK[k], "m", 11, tint, opacity=0.85)
            svg.text(x0 + 40, y, name, "m", 11.5, INK)
            nw = measure(name, "m", 11.5)
            svg.add(f'<path d="M{x0 + 46 + nw:.0f} {y-3}H{x1 - 40}" stroke="{DIM}" stroke-width="1" '
                    f'stroke-dasharray="1 4" opacity=".6"/>')
            svg.text(x1, y, f"{mag:.1f}", "m", 11.5, DIM, "end")
            y += rh
        y += 22
    svg.text(W - 44, H - 40, "fig. 2 — the toolkit, projected", "si", 15, DIM, "end")
    return svg.save(A / "chart.svg")


# ═════════════════════════════════════════════════════════════ PLATE III ══
def project_plate(p, idx):
    W, H = 600, 360
    rng = random.Random(seed_of(p["name"]))
    svg = Svg(W, H, f"{p['name']}: {p['description']} {p.get('metric','')}", rounded=14)
    base_defs(svg)
    sky_background(svg, rng, band=((-40, 0.2), (1.1, 1.0)))
    field_stars(svg, rng, 130, twinkle=0.12, avoid=lambda x, y: x < 420 and 90 < y < 330)
    plate_frame(svg, inset=12)

    svg.text(32, 44, f"OBJ {idx:03d} · {p.get('kind','').upper()}", "m", 10, DIM, ls=2.5)
    svg.text(W - 32, 44, p.get("tag", ""), "m", 10, GOLD, "end", ls=2.5)

    # a constellation unique to this project, in the right third
    pts = []
    for _ in range(rng.randint(6, 8)):
        for _ in range(200):
            q = (rng.uniform(445, 565), rng.uniform(75, 250))
            if all(math.dist(q, o) > 30 for o in pts):
                break
        pts.append(q)
    for k, (i, j) in enumerate(mst(pts)):
        constellation_line(svg, [pts[i], pts[j]], delay=0.2 + k * 0.15, dur=1.0, opacity=0.5)
    for k, (x, y) in enumerate(pts):
        star(svg, x, y, mag=0.15 + 0.6 * rng.random() ** 1.5, delay=0.1 + k * 0.1)

    title = p["name"]
    svg.text(32, 112, title, "si", fit_size(title, "si", 390, 48, 22), INK)
    lines = wrap(p.get("description", ""), "s", 18, 390, 3)
    for k, ln in enumerate(lines):
        svg.text(32, 148 + k * 24, ln, "s", 18, INK, opacity=0.8)
    metric = (p.get("metric") or "").strip()
    if metric:
        my = 148 + len(lines) * 24 + 26
        svg.add(f'<path d="{star4(38, my - 5, 7)}" fill="{GOLD}"/>')
        svg.text(54, my, metric.upper(), "mb", fit_size(metric.upper(), "mb", 500, 13, 9, 1.2), GOLD, ls=1.2)
    tech = "  ·  ".join(t.upper() for t in p.get("tech", []))
    ts = fit_size(tech, "m", 440, 10, 7.5, ls=1.2)
    svg.text(32, H - 32, tech, "m", ts, INK, ls=1.2, opacity=0.6)
    svg.text(W - 32, H - 32, "REPO ↗", "m", 10, INK, "end", ls=2)
    return svg.save(A / f"obj-{idx:02d}.svg")


# ══════════════════════════════════════════════════════ section headers ══
def section(num, title, subtitle, theme):
    ink = INK if theme == "dark" else LIGHT_INK
    dim = DIM if theme == "dark" else LIGHT_DIM
    acc = GOLD if theme == "dark" else "#b4801a"
    W, H = 1200, 112
    svg = Svg(W, H, f"{ROMAN[num]} — {title}", rounded=0)
    base_defs(svg)
    svg.text(8, 84, ROMAN[num], "si", 76, acc)
    tx = 22 + measure(ROMAN[num], "si", 76) + 18
    svg.text(tx, 58, title.upper(), "m", 16, ink, ls=6)
    svg.text(tx, 90, subtitle, "si", 21, dim)
    lx = tx + measure(title.upper(), "m", 16, 6) + 26
    t = "".join(f"M{x:.0f} 53v{6 if (x - lx) % 60 < 5 else 3}" for x in range(int(lx), W - 90, 12))
    svg.add(f'<path d="M{lx:.0f} 53H{W-90}{t}" stroke="{dim}" stroke-width=".8" opacity=".6"/>')
    rng = random.Random(num * 31)
    pts = [(W - 76 + rng.uniform(-6, 6), 30 + rng.uniform(-6, 6)), (W - 48, 54 + rng.uniform(-8, 4)),
           (W - 22 + rng.uniform(-4, 4), 26 + rng.uniform(-6, 6)), (W - 36, 84 + rng.uniform(-6, 6))]
    constellation_line(svg, pts[:3], color=acc, opacity=0.7)
    constellation_line(svg, [pts[1], pts[3]], color=acc, opacity=0.7, delay=0.4)
    for k, (x, y) in enumerate(pts):
        r = [3.4, 2.2, 2.8, 1.8][k]
        svg.add(f'<path d="{star4(round(x,1), round(y,1), r*2.2)}" fill="{acc}"/>')
    svg.add(f'<circle cx="{lx:.0f}" cy="53" r="2.5" fill="{acc}"/>')
    return svg.save(A / theme / f"sec-{num}.svg")


def link_tag(label, theme):
    ink = INK if theme == "dark" else LIGHT_INK
    acc = GOLD if theme == "dark" else "#b4801a"
    text = label.upper() + " ↗"
    tw = measure(text, "m", 12, 2.5)
    W, H = int(tw + 58), 40
    svg = Svg(W, H, label, rounded=0)
    svg.add(f'<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="3" fill="none" stroke="{ink}" '
            f'stroke-width="1" opacity=".45"/>')
    svg.add(f'<path d="M4 .75v6M.75 4h6M{W-4} {H-.75}v-6M{W-.75} {H-4}h-6" stroke="{acc}" stroke-width="1.2"/>')
    svg.add(f'<path d="{star4(22, 20, 7)}" fill="{acc}"/>')
    svg.text(38, 24.5, text, "m", 12, ink, ls=2.5)
    return svg.save(A / theme / f"link-{slug(label)}.svg")


# ═══════════════════════════════════════════════════════════════ footer ══
def footer(cfg):
    idn = cfg["identity"]
    W, H = 1200, 300
    rng = random.Random(99)
    svg = Svg(W, H, f"{idn['signoff']} — {idn['name']}")
    base_defs(svg)
    svg.defs.append(f'<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BG0}"/>'
                    f'<stop offset=".7" stop-color="#0d1430"/><stop offset="1" stop-color="#2a2140"/></linearGradient>'
                    f'<linearGradient id="beam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{GOLD}" stop-opacity=".35"/>'
                    f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>')
    svg.add(f'<rect width="{W}" height="{H}" fill="url(#dusk)"/>')
    field_stars(svg, rng, 260, box=(0, 0, W, H * 0.75), twinkle=0.25)

    # glow on the horizon
    svg.add(f'<ellipse cx="{W*0.62}" cy="{H}" rx="520" ry="80" fill="#c07a4a" opacity=".22" filter="url(#blur40)"/>')
    # two mountain ridges from layered sines
    def ridge(base, amp, seed, step=8):
        r = random.Random(seed)
        ph = [r.uniform(0, 6.28) for _ in range(4)]
        pts = []
        for x in range(0, W + step, step):
            y = base - amp * (0.55 * math.sin(x / 170 + ph[0]) + 0.3 * math.sin(x / 61 + ph[1])
                              + 0.15 * math.sin(x / 23 + ph[2]))
            pts.append((x, y))
        return pts
    back = ridge(236, 26, 1)
    svg.add('<path d="M0 {h}L'.format(h=H) + "L".join(f"{x} {y:.1f}" for x, y in back) +
            f'L{W} {H}Z" fill="#0b0f1e"/>')
    front = ridge(262, 18, 2)
    # observatory sits on the front ridge
    ox = 930
    oy = min(y for x, y in front if abs(x - ox) < 40) - 2
    # telescope beam toward a star
    tx, ty = 1080, 40
    svg.add(f'<path d="M{ox} {oy-26}L{tx-14} {ty}L{tx+14} {ty+6}Z" fill="url(#beam)" opacity=".55"/>')
    star(svg, tx, ty, mag=0.9, delay=0.5)
    svg.add('<path d="M0 {h}L'.format(h=H) + "L".join(f"{x} {y:.1f}" for x, y in front) +
            f'L{W} {H}Z" fill="#04060c"/>')
    # dome: base, cap, open slit
    svg.add(f'<g fill="#04060c"><rect x="{ox-30}" y="{oy-22}" width="60" height="26"/>'
            f'<path d="M{ox-34} {oy-22}A34 34 0 0 1 {ox+34} {oy-22}Z"/></g>'
            f'<path d="M{ox-3} {oy-54}L{ox+5} {oy-55}L{ox+4} {oy-24}L{ox-4} {oy-24}Z" fill="{GOLD}" opacity=".55"/>'
            f'<rect x="{ox-14}" y="{oy-12}" width="6" height="8" fill="{GOLD}" opacity=".7"/>')

    svg.text(70, 128, idn.get("signoff", "clear skies,"), "si", 54, INK, cls="pop")
    svg.text(74, 166, f"— {idn['name'].lower()} · signing off from {idn['location'].split(',')[0].lower()}",
             "si", 19, DIM)
    svg.text(74, 200, "THANKS FOR LOOKING UP", "m", 10, GOLD, ls=4, opacity=0.8)
    shooting_star(svg, (640, 30), (470, 120), delay=2, period=9)
    return svg.save(A / "footer.svg")


# ═══════════════════════════════════════════════════════════════ README ══
def picture(name, alt, width="100%"):
    return (f'<picture><source media="(prefers-color-scheme: light)" srcset="assets/light/{name}">'
            f'<img src="assets/dark/{name}" alt="{alt}" width="{width}"></picture>')


def readme(cfg, sections):
    idn = cfg["identity"]
    out = []
    w = out.append
    w('<div align="center">\n')
    w(f'<img src="assets/hero.svg" width="100%" alt="{idn["name"]} — {idn["tagline"]}">\n')
    if cfg.get("links"):
        tags = []
        for l in cfg["links"]:
            s = slug(l["label"])
            tags.append(f'<a href="{l["url"]}"><picture><source media="(prefers-color-scheme: light)" '
                        f'srcset="assets/light/link-{s}.svg"><img src="assets/dark/link-{s}.svg" '
                        f'alt="{l["label"]}" height="34"></picture></a>')
        w("<p>\n" + "&nbsp;\n".join(tags) + "\n</p>\n")
    w("</div>\n")

    def sec(n):
        num, title, sub = sections[n]
        w(f"\n<br>\n\n{picture(f'sec-{num}.svg', f'{ROMAN[num]} — {title}')}\n\n")

    sec(0)
    w(cfg["about"]["text"].strip() + "\n")
    if cfg.get("logbook"):
        meta = cfg.get("logbook_meta", {})
        repo = meta.get("repo", "")
        w("\n```diff\n")
        for k, e in enumerate(cfg["logbook"]):
            head = f"{e.get('repo', repo)}#{e['pr']}" if e.get("pr") else e.get("where", "")
            w(("\n" if k else "") + f"# {head}\n- {e['before']}\n+ {e['after']}\n")
        w("```\n")
        def ref(e):
            r = e.get("repo", repo)
            label = f"#{e['pr']}" if r == repo else f"{r.split('/')[-1]}#{e['pr']}"
            return f"[{label}](https://github.com/{r}/pull/{e['pr']})"
        refs = [ref(e) for e in cfg["logbook"] if e.get("pr")]
        if refs:
            url = meta.get("url") or f"https://github.com/{repo}/pulls?q=is%3Apr+author%3A{idn['handle']}+is%3Amerged"
            more = (f" — [{meta['total']}]({url})"
                    if meta.get("total") else "")
            w("\n<sub>" + " · ".join(refs) + more + "</sub>\n")

    sec(1)
    w('<img src="assets/chart.svg" width="100%" alt="Star chart of my toolkit">\n')

    sec(2)
    projects = cfg.get("projects", [])
    w('<p align="center">\n')
    for i, p in enumerate(projects, 1):
        url = p.get("repo") or p.get("url", "#")
        w(f'<a href="{url}"><img src="assets/obj-{i:02d}.svg" width="49%" alt="{p["name"]}: {p["description"]}"></a>\n')
    w("</p>\n")
    lives = [f'<a href="{p["live"]}">{p["name"]}</a>' for p in projects if p.get("live")]
    if lives:
        w('<p align="center"><sub>try them live → ' + " &nbsp;·&nbsp; ".join(lives) + "</sub></p>\n")

    sec(3)
    for e in cfg.get("experience", []):
        w(f'\n<img src="assets/dark/orbit.svg" height="12" alt="">&nbsp; **{e["role"]}**, {e["org"]} '
          + (f'&nbsp;<sub><code>{e["when"]}</code></sub>' if e.get("when") else "") + f'  \n{e["text"]}\n')

    if cfg.get("sky", {}).get("enabled", True):
        sec(4)
        w('<img src="assets/sky.svg" width="100%" alt="My contributions this year, drawn as a night sky">\n')

    w('\n<br>\n\n<img src="assets/footer.svg" width="100%" alt="clear skies">\n')
    w(f'\n<p align="center"><sub><i>every image here is hand-rolled SVG · generated by '
      f'<code>scripts/build.py</code> · the sky redraws itself nightly</i></sub></p>\n')
    (ROOT / "README.md").write_text("".join(out), encoding="utf-8")


def orbit_bullet():
    for theme, col in (("dark", GOLD), ("light", "#b4801a")):
        svg = Svg(24, 24, "", rounded=0)
        svg.add(f'<ellipse cx="12" cy="12" rx="11" ry="4.5" fill="none" stroke="{col}" stroke-width="1.2" '
                f'transform="rotate(-25 12 12)" opacity=".8"/><circle cx="12" cy="12" r="3.6" fill="{col}"/>')
        svg.save(A / theme / "orbit.svg")


def main():
    cfg = tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
    for sub in ("dark", "light"):
        (A / sub).mkdir(parents=True, exist_ok=True)
    sections = [
        (1, "Field notes", "who's behind the telescope"),
        (2, "Star chart", "the toolkit, mapped by brightness"),
        (3, "Catalogue of objects", "things I've built — click a plate"),
        (4, "Orbits", "where I've spent my time"),
        (5, "The sky this year", "every star is a day I shipped something"),
    ]
    hero(cfg)
    chart(cfg)
    for i, p in enumerate(cfg.get("projects", []), 1):
        project_plate(p, i)
    for num, title, sub in sections:
        for theme in ("dark", "light"):
            section(num, title, sub, theme)
    for l in cfg.get("links", []):
        for theme in ("dark", "light"):
            link_tag(l["label"], theme)
    orbit_bullet()
    footer(cfg)
    if not (A / "sky.svg").exists():
        import sky
        sky.render(sky.demo_calendar(), A / "sky.svg", demo=True)
    readme(cfg, sections)
    total = sum(f.stat().st_size for f in A.rglob("*.svg"))
    print(f"built {len(list(A.rglob('*.svg')))} svgs ({total/1024:.0f} KB) + README.md")


if __name__ == "__main__":
    main()
