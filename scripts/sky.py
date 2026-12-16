#!/usr/bin/env python3
"""
Plate V — your GitHub contribution calendar, re-projected as an arc of sky.

Each day of the last year becomes a star, with brightness set by how much you
shipped that day. Your nine brightest days are joined into this year's
constellation.

  GITHUB_TOKEN=... python3 scripts/sky.py <github-username>
  python3 scripts/sky.py --demo
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import random
import sys
import tomllib
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from skylib import *  # noqa: E402,F403
import skylib as K    # noqa: E402

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "observatory-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]] for w in weeks]


def demo_calendar():
    rng = random.Random(2026)
    end = dt.date(2026, 12, 16)
    start = end - dt.timedelta(days=end.weekday() + 1 + 52 * 7)
    weeks, d = [], start
    while d <= end:
        wk = []
        for _ in range(7):
            if d > end:
                break
            burst = 1 + 2.5 * max(0, math.sin(d.toordinal() / 19)) ** 3
            c = 0 if rng.random() < 0.28 else int(rng.expovariate(1 / (4 * burst)))
            wk.append((d.isoformat(), c))
            d += dt.timedelta(days=1)
        weeks.append(wk)
    return weeks


def render(weeks, out, demo=False, year_label=None):
    W, H = 1200, 470
    rng = random.Random(5)
    svg = Svg(W, H, "Contribution calendar drawn as a night sky")
    base_defs(svg)
    sky_background(svg, rng, milky=False)
    field_stars(svg, rng, 160, twinkle=0.08)
    plate_frame(svg)

    days = [d for w in weeks for d in w]
    counts = [c for _, c in days]
    total, mx = sum(counts), max(counts + [1])
    active = sum(1 for c in counts if c)
    streak = best = 0
    for c in counts:
        streak = streak + 1 if c else 0
        best = max(best, streak)
    last = dt.date.fromisoformat(days[-1][0])
    year_label = year_label or str(last.year)

    # arc projection: week → azimuth, weekday → altitude band
    cx, cy = 600, 1080
    nW = len(weeks)
    th0, th1 = math.radians(122), math.radians(58)
    pos = {}
    for wi, wk in enumerate(weeks):
        th = th0 + (th1 - th0) * wi / max(nW - 1, 1)
        for date, c in wk:
            wd = (dt.date.fromisoformat(date).weekday() + 1) % 7
            r = 860 + wd * 19 + rng.uniform(-4, 4)
            t = th + rng.uniform(-0.004, 0.004)
            pos[date] = (cx + r * math.cos(t), cy - r * math.sin(t), c)

    # faint arc guides + month labels
    for r in (850, 860 + 6 * 19 + 10):
        x0, y0 = cx + r * math.cos(th0), cy - r * math.sin(th0)
        x1, y1 = cx + r * math.cos(th1), cy - r * math.sin(th1)
        svg.add(f'<path d="M{x0:.1f} {y0:.1f}A{r} {r} 0 0 1 {x1:.1f} {y1:.1f}" fill="none" stroke="{ICE}" '
                f'stroke-width=".5" stroke-dasharray="2 6" opacity=".35"/>')
    seen = set()
    for wi, wk in enumerate(weeks):
        d0 = dt.date.fromisoformat(wk[0][0])
        if d0.day <= 7 and (d0.year, d0.month) not in seen:
            seen.add((d0.year, d0.month))
            th = th0 + (th1 - th0) * wi / max(nW - 1, 1)
            r = 860 + 6 * 19 + 30
            x, y = cx + r * math.cos(th), cy - r * math.sin(th)
            rot = 90 - math.degrees(th)
            svg.add(f'<g transform="translate({x:.1f} {y:.1f}) rotate({rot:.1f})">')
            svg.text(0, 0, MONTHS[d0.month - 1], "m", 9, DIM, "middle", ls=2)
            svg.add("</g>")

    dust, lit = [], []
    for date, (x, y, c) in pos.items():
        if c == 0:
            dust.append(f"M{x:.1f} {y:.1f}h.01")
        else:
            lit.append((c, x, y, date))
    svg.add(f'<path d="{"".join(dust)}" stroke="#8fa0c8" stroke-width="1.6" stroke-linecap="round" opacity=".25"/>')
    lit.sort()
    q95 = lit[int(len(lit) * 0.95)][0] if lit else 1
    for c, x, y, date in lit:
        m = math.sqrt(c / mx)
        if c >= q95:
            star(svg, x, y, mag=0.45 + 0.55 * m, delay=0.2 + (x / W) * 1.6)
        else:
            col = "#fff4dc" if m > 0.5 else "#dfe8ff"
            cls = ' class="tw"' if rng.random() < 0.12 else ""
            svg.add(f'<circle{cls} cx="{x:.1f}" cy="{y:.1f}" r="{0.8 + 2.4*m:.2f}" fill="{col}" '
                    f'opacity="{0.45 + 0.55*m:.2f}" style="animation-delay:-{rng.uniform(0,5):.1f}s"/>')

    # the year's constellation: nine brightest days, in date order
    top = sorted(sorted(lit, key=lambda t: -t[0])[:9], key=lambda t: t[3])
    if len(top) >= 2:
        constellation_line(svg, [(x, y) for _, x, y, _ in top], delay=1.6, width=1.1, opacity=0.7,
                           dur=3.2)
        for k, (c, x, y, date) in enumerate(top):
            svg.text(x + 8, y - 9, K.GREEK[k], "m", 11, GOLD, opacity=0.9, cls="pop",
                     extra=f'style="animation-delay:{2 + k*0.2:.1f}s"')
        svg.text(600, 300, f"Opus {roman(int(year_label))}", "si", 40, GOLD, "middle",
                 cls="pop", extra='style="animation-delay:3.2s"')
        svg.text(600, 326, "THIS YEAR'S CONSTELLATION · MY NINE BRIGHTEST DAYS", "m", 9.5, DIM, "middle", ls=2.5)

    brightest = max(days, key=lambda d: d[1])
    bd = dt.date.fromisoformat(brightest[0])
    svg.text(44, 52, f"PLATE V — THE SKY OF {year_label}", "m", 11, DIM, ls=3)
    svg.text(W - 44, 52, f"{total:,} CONTRIBUTIONS · {active} LIT NIGHTS", "m", 11, DIM, "end", ls=2)
    stats = [("BRIGHTEST NIGHT", f"{bd.strftime('%b %d').upper()} · {brightest[1]}"),
             ("LONGEST CLEAR STRETCH", f"{best} NIGHTS"),
             ("SKY COVERAGE", f"{active*100//max(len(days),1)}%")]
    x = 44
    for label, val in stats:
        svg.text(x, H - 62, label, "m", 9, DIM, ls=2)
        svg.text(x, H - 40, val, "mb", 14, INK, ls=1.5)
        x += 250
    note = "demo sky — the action draws your real one" if demo else f"redrawn {dt.date.today():%d %b %Y}".lower()
    svg.text(W - 44, H - 40, f"fig. 5 — {note}", "si", 15, DIM, "end")
    return svg.save(out)


def roman(n):
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
            (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    s = ""
    for v, r in vals:
        while n >= v:
            s, n = s + r, n - v
    return s


if __name__ == "__main__":
    out = K.ROOT / "assets" / "sky.svg"
    if "--demo" in sys.argv:
        render(demo_calendar(), out, demo=True)
    else:
        login = sys.argv[1] if len(sys.argv) > 1 else tomllib.loads(
            (K.ROOT / "profile.toml").read_text())["identity"]["handle"]
        render(fetch(login, os.environ["GITHUB_TOKEN"]), out)
    print("wrote", out)
