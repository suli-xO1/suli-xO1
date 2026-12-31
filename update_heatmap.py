"""Redraw contributions.svg, a 3D skyline of the public GitHub contribution calendar."""
import re
import urllib.request
from datetime import date
from math import log1p, sqrt

URL = "https://github.com/users/suli-xO1/contributions"
STOPS = [(30, 36, 58), (67, 96, 255), (236, 240, 255)]
WIDTH, HEIGHT = 1200, 420
WEEK = (19.4, -2.6)  # screen step from one week to the next
DAY = (8.5, 10.5)  # screen step from one weekday to the next
ORIGIN = (40, 288)
TALLEST = 118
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


def block(week, day, count, most):
    tall = 3 + TALLEST * sqrt(count / most) if count else 2
    tint = 0.1 + 0.9 * log1p(count) / log1p(most) if count else 0

    def point(w, d, up):
        x = ORIGIN[0] + w * WEEK[0] + d * DAY[0]
        y = ORIGIN[1] + w * WEEK[1] + d * DAY[1] - up
        return f"{x:.1f} {y:.1f}"

    w0, w1, d0, d1 = week, week + 0.84, day, day + 0.84
    faces = [
        ([(w0, d0, tall), (w0, d1, tall), (w0, d1, -PLINTH), (w0, d0, -PLINTH)], 0.38),
        ([(w0, d1, tall), (w1, d1, tall), (w1, d1, -PLINTH), (w0, d1, -PLINTH)], 0.62),
        ([(w0, d0, tall), (w1, d0, tall), (w1, d1, tall), (w0, d1, tall)], 1),
    ]
    return "".join(
        f'<path fill="{color(tint, shade)}" d="M{"L".join(point(*p) for p in corners)}z"/>' for corners, shade in faces
    )


def draw(counts):
    most = max(max(counts.values()), 1)
    first = min(counts)
    start = first.toordinal() - first.isoweekday() % 7  # weeks start on Sunday
    weeks, months = {}, ""
    for day, count in counts.items():
        week, weekday = divmod(day.toordinal() - start, 7)
        weeks.setdefault(week, []).append(block(week, weekday, count, most))
        if day.day == 1 and week < 51:
            x = ORIGIN[0] + week * WEEK[0] + 7 * DAY[0]
            y = ORIGIN[1] + week * WEEK[1] + 7 * DAY[1] + 38
            months += f'<text x="{x:.0f}" y="{y:.0f}">{day:%b}</text>'
    # Far weeks first, so nearer blocks cover them.
    field = "".join("".join(weeks[w]) for w in sorted(weeks, reverse=True))
    best = max(counts, key=counts.get)
    active = sum(c > 0 for c in counts.values())
    total = f"{sum(counts.values()):,}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="{total} contributions in the last year">
<rect width="{WIDTH}" height="{HEIGHT}" rx="14" fill="#0a0c12"/>
{field}
<g font-family="'Segoe UI','Helvetica Neue',Roboto,Ubuntu,Arial,sans-serif" fill="#a3aabf" font-size="27"><g font-size="22">{months}</g>
<text x="40" y="76" font-size="50" font-weight="600" fill="#f2f4ff">{total}</text><text x="40" y="114">contributions in the last year</text>
<g text-anchor="end"><text x="1160" y="352"><tspan fill="#f2f4ff" font-weight="600">{counts[best]:,}</tspan> on the busiest day, {best:%b} {best.day}</text><text x="1160" y="386"><tspan fill="#f2f4ff" font-weight="600">{active}</tspan> active days</text></g></g>
</svg>
'''


if __name__ == "__main__":
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(request, timeout=30).read().decode()
    chart = draw(parse(page))
    with open("contributions.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(chart)
