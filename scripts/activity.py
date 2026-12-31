"""Draw the GitHub activity card from public data, using only the standard library."""
import datetime as dt
import json
import os
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

USER = "Yacine-BJ"
MONTHS = 24
API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
THEMES = {
    "light": dict(ink="#10161D", mute="#55616D", bar="#0A6C74", edge="#C9D3D8", signal="#FF7A4D"),
    "dark": dict(ink="#E9EFF2", mute="#9AA7B2", bar="#5CC6CB", edge="#2C3A42", signal="#FF8A5C"),
}


def search(kind, query, page=1):
    url = f"{API}/search/{kind}?" + urllib.parse.urlencode({"q": query, "per_page": 100, "page": page})
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "activity-card"})
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def last_months(today):
    index = today.year * 12 + today.month - 1
    return [f"{i // 12}-{i % 12 + 1:02d}" for i in range(index - MONTHS + 1, index + 1)]


def commits_per_month(months):
    query = f"author:{USER} is:public author-date:>={months[0]}-01"
    dates, page = [], 1
    while page <= 10:  # the search API returns at most 1,000 results
        items = search("commits", query, page)["items"]
        dates += [item["commit"]["author"]["date"][:7] for item in items]
        if len(items) < 100:
            break
        page += 1
    counts = Counter(dates)
    return [counts[month] for month in months]


def draw(theme, months, counts, repositories):
    c = THEMES[theme]
    total, top = sum(counts), max(max(counts), 1)
    label = f"{total} public commits in the last {MONTHS} months, {repositories} public repositories"
    font = "font-family=\"Inter,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 220" width="1000" height="220" role="img" aria-label="{label}">',
        f"<title>{label}</title><g {font}>",
    ]
    for y, number, text in ((58, total, f"public commits in {MONTHS} months"), (150, repositories, "public repositories")):
        out.append(f'<text x="0" y="{y}" font-size="46" font-weight="600" fill="{c["ink"]}">{number}</text>')
        out.append(f'<text x="0" y="{y + 28}" font-size="17" fill="{c["mute"]}">{text}</text>')
    left, base, height = 300, 176, 140
    step = (1000 - left) / len(counts)
    out.append(f'<path d="M{left} {base + 1}H1000" stroke="{c["edge"]}" stroke-width="2"/>')
    for i, (month, count) in enumerate(zip(months, counts)):
        x = left + i * step
        if count:
            h = max(count / top * height, 6)
            color = c["signal"] if i == len(counts) - 1 else c["bar"]
            out.append(f'<rect x="{x + 3:.1f}" y="{base - h:.1f}" width="{step - 6:.1f}" height="{h:.1f}" rx="4" fill="{color}"><title>{month}: {count}</title></rect>')
            out.append(f'<text x="{x + step / 2:.1f}" y="{base - h - 7:.1f}" font-size="15" text-anchor="middle" fill="{c["mute"]}">{count}</text>')
        if i % 6 == 0 or i == len(counts) - 1:
            name = dt.date(int(month[:4]), int(month[5:]), 1).strftime("%b %Y")
            anchor = "end" if i == len(counts) - 1 else "start"
            out.append(f'<text x="{1000 if anchor == "end" else x + 3:.1f}" y="{base + 28}" font-size="15" text-anchor="{anchor}" fill="{c["mute"]}">{name}</text>')
    out.append("</g></svg>\n")
    return "".join(out)


def main():
    months = last_months(dt.date.today())
    counts = commits_per_month(months)
    repositories = search("repositories", f"user:{USER} is:public")["total_count"]
    folder = Path(__file__).resolve().parent.parent / "assets"
    for theme in THEMES:
        (folder / f"activity-{theme}.svg").write_text(draw(theme, months, counts, repositories), encoding="utf-8")
    print(sum(counts), "commits,", repositories, "repositories")


if __name__ == "__main__":
    main()
