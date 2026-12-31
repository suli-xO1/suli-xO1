"""Redraw contributions-wide.svg, a 3D skyline of the public GitHub contribution calendar.

Also saves contributions.json, which the interactive version (index.html) reads.
"""
import json
import re
import urllib.request
from datetime import date
from math import log1p, sqrt

URL = "https://github.com/users/suli-xO1/contributions"
STOPS = [(30, 36, 58), (67, 96, 255), (236, 240, 255)]
# Wide sits under the two stats cards side by side, compact matches one card when they stack.
# shown: size in the README. week, day: drawing step from one week or weekday to the next.
WIDE = dict(size=(1200, 420), shown=(824, 288), origin=(40, 288), week=(19.4, -2.6), day=(8.5, 10.5), tallest=118, text=27, notes=(1160, 352))
COMPACT = dict(size=(820, 560), shown=(410, 280), origin=(36, 352), week=(13.2, -2.6), day=(6.6, 9.5), tallest=130, text=28, notes=(784, 484))
PLINTH = 9


def parse(page):
    days = {i: d for d, i in re.findall(r'data-date="([\d-]+)" id="([^"]+)"', page)}
    tips = re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>(No|[\d,]+) contribution', page)
    counts = {
        date.fromisoformat(days[i]): 0 if n == "No" else int(n.replace(",", ""))
        for i, n in tips
        if i in days
    }
    if not 350 < len(counts) < 380 or len(counts) != len(days):
        raise SystemExit(f"Unexpected GitHub data ({len(counts)} of {len(days)} days), keeping the current chart")
    return dict(sorted(counts.items()))


def color(value, shade):
    value = min(max(value, 0), 1) * 2
    i = min(int(value), 1)
    return "#%02x%02x%02x" % tuple(
        round((a + (b - a) * (value - i)) * shade) for a, b in zip(STOPS[i], STOPS[i + 1])
    )


def place(look, week, day):
    return tuple(o + week * w + day * d for o, w, d in zip(look["origin"], look["week"], look["day"]))


def block(look, week, day, count, most):
    tall = 3 + look["tallest"] * sqrt(count / most) if count else 2
    tint = 0.1 + 0.9 * log1p(count) / log1p(most) if count else 0

    def point(w, d, up):
        x, y = place(look, w, d)
        return f"{x:.1f} {y - up:.1f}"

    w0, w1, d0, d1 = week, week + 0.84, day, day + 0.84
    faces = [
        ([(w0, d0, tall), (w0, d1, tall), (w0, d1, -PLINTH), (w0, d0, -PLINTH)], 0.38),
        ([(w0, d1, tall), (w1, d1, tall), (w1, d1, -PLINTH), (w0, d1, -PLINTH)], 0.62),
        ([(w0, d0, tall), (w1, d0, tall), (w1, d1, tall), (w0, d1, tall)], 1),
    ]
    return "".join(
        f'<path fill="{color(tint, shade)}" d="M{"L".join(point(*p) for p in corners)}z"/>' for corners, shade in faces
    )


def draw(counts, look):
    most = max(max(counts.values()), 1)
    first = min(counts)
    start = first.toordinal() - first.isoweekday() % 7  # weeks start on Sunday
    weeks, months = {}, ""
    for day, count in counts.items():
        week, weekday = divmod(day.toordinal() - start, 7)
        weeks.setdefault(week, []).append(block(look, week, weekday, count, most))
        if day.day == 1 and week < 51:
            x, y = place(look, week, 7)
            months += f'<text x="{x:.0f}" y="{y + 38:.0f}">{day:%b}</text>'
    # Far weeks first, so nearer blocks cover them.
    field = "".join("".join(weeks[w]) for w in sorted(weeks, reverse=True))
    best = max(counts, key=counts.get)
    active = sum(c > 0 for c in counts.values())
    (width, height), (right, bottom), left = look["size"], look["notes"], look["origin"][0]
    total = f"{sum(counts.values()):,}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{look["shown"][0]}" height="{look["shown"][1]}" role="img" aria-label="{total} contributions in the last year">
<rect width="{width}" height="{height}" rx="8" fill="#0a0c12"/>
{field}
<g font-family="'Segoe UI','Helvetica Neue',Roboto,Ubuntu,Arial,sans-serif" fill="#a3aabf" font-size="{look["text"]}"><g font-size="22">{months}</g>
<text x="{left}" y="76" font-size="50" font-weight="600" fill="#f2f4ff">{total}</text><text x="{left}" y="114">contributions in the last year</text>
<g text-anchor="end"><text x="{right}" y="{bottom}"><tspan fill="#f2f4ff" font-weight="600">{counts[best]:,}</tspan> on the busiest day, {best:%b} {best.day}</text><text x="{right}" y="{bottom + 36}"><tspan fill="#f2f4ff" font-weight="600">{active}</tspan> active days</text></g></g>
</svg>
"""


if __name__ == "__main__":
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(request, timeout=30).read().decode()
    counts = parse(page)
    charts = {"contributions-wide.svg": draw(counts, WIDE), "contributions-compact.svg": draw(counts, COMPACT)}
    for name, chart in charts.items():
        with open(name, "w", encoding="utf-8", newline="\n") as f:
            f.write(chart)
    with open("contributions.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump({day.isoformat(): count for day, count in counts.items()}, f, indent=0)
