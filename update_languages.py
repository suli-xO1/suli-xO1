"""Redraw languages.svg from the public WakaTime chart."""
import re
import urllib.request

URL = "https://wakatime.com/share/@Suli_mAn/bf7c38fc-559a-45fc-82ff-19a4c17ebe75.svg"
COLORS = ["#5b78ff", "#f2f4ff", "#9fb0ff", "#3a4fc4", "#c3c8d8", "#7a86ad", "#59618a", "#343b56"]


def parse(chart):
    # Chart labels look like "TypeScript (33.63%)".
    found = [(n, float(v)) for n, v in re.findall(r">([^<>]+?) \(([\d.]+)%\)<", chart)]
    total = sum(v for _, v in found)
    if not 98 < total < 102:
        raise SystemExit(f"Unexpected WakaTime data (total {total}%), keeping the current card")
    rows = sorted((r for r in found if r[0] != "Other"), key=lambda r: -r[1])[:7]
    return rows + [("Other", max(0, 100 - sum(v for _, v in rows)))]


def draw(rows):
    bar = legend = ""
    x = 30.0
    for i, ((name, share), color) in enumerate(zip(rows, COLORS)):
        width = 435 * share / 100
        bar += f'<rect x="{x:.1f}" y="62" width="{max(width - 2, 2):.1f}" height="14" rx="2" fill="{color}"/>'
        x += width
        left, top = 30 + i % 2 * 232, 94 + i // 2 * 23
        legend += (
            f'<rect x="{left}" y="{top}" width="12" height="12" rx="2" fill="{color}"/>'
            f'<text x="{left + 20}" y="{top + 11}" fill="#c3c8d8">{name}</text>'
            f'<text x="{left + 203}" y="{top + 11}" text-anchor="end" fill="#f2f4ff">{share:.1f}%</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 495 195" width="495" height="195" role="img" aria-label="Languages by coding time">
<rect width="495" height="195" rx="4.5" fill="#0a0c12"/><g font-family="'Segoe UI','Helvetica Neue',Roboto,Ubuntu,Arial,sans-serif"><text x="30" y="42" font-size="18" font-weight="600" fill="#f2f4ff">Languages</text><text x="465" y="42" text-anchor="end" font-size="13" fill="#8f96ab">All time, WakaTime</text>{bar}<g font-size="14">{legend}</g></g>
</svg>
'''


if __name__ == "__main__":
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
    chart = urllib.request.urlopen(request, timeout=30).read().decode()
    card = draw(parse(chart))
    with open("languages.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(card)
