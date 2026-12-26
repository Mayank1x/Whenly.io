"""Build extra event records from the dated Wikipedia tables in .cache/new-sources."""

from pathlib import Path
import sys
expanded = "--extended" in sys.argv
from bs4 import BeautifulSoup, SoupStrainer
from collections import Counter
import hashlib, csv, re, json

root = Path(__file__).resolve().parents[1]
out = []
seen = set()


def normalized(s):
    return re.sub(r"[^a-z0-9]", "", s.casefold())


for name in [
    "history.json",
    "milestones.json",
    "tables.json",
    "incidents.csv",
    "annual.csv",
    "highlights.csv",
]:
    with (root / "data" / name).open(encoding="utf-8-sig") as f:
        for row in (json.load(f) if name.endswith("json") else csv.DictReader(f)):
            seen.add(
                (int(row["year"]), int(row["category"]), normalized(row["subject"]))
            )


def add(year, k, subject, body, level=2):
    if (
        not 1900 <= year <= 2025
        or len(body) > 144
        or re.search(r"\b(?:19|20)\d\d\b|\[|\]|https?:", body)
        or not normalized(subject)
    ):
        return
    key = (year, k, normalized(subject))
    if key in seen:
        return
    seen.add(key)
    out.append(
        dict(
            id="Extra-" + hashlib.sha256(repr(key).encode()).hexdigest()[:20],
            year=year,
            category=k,
            subject=subject,
            event=body,
            verified=True,
            difficulty=level,
            source="https://en.wikipedia.org/wiki/" + slug,
            notes="Year and participants from dated table",
            region="International",
        )
    )


def clean(s):
    return re.sub(r"\s+([,.!?:])", r"\1", " ".join(s.split())).strip(" †‡*")


def team(s):
    return clean(s.split("(")[0])


for path in sorted((root / ".cache/new-sources").glob("*.html")):
    slug = path.stem
    html = path.read_bytes()
    # Only the first tables contain chart/box office entries.
    if "_in_film" in slug or "Billboard" in slug:
        html = html[:240000]
    soup = BeautifulSoup(html, "html.parser", parse_only=SoupStrainer("table"))
    for sub in soup.select(
        "sup,.reference,.sortkey,.sorttext,.noprint,.bday,.mw-editsection"
    ):
        sub.decompose()
    for i, table in enumerate(soup.select("table.wikitable")[:3]):
        rows = [
            [
                clean(c.get_text(" ", strip=True))
                for c in row.find_all(["th", "td"], recursive=False)
            ]
            for row in table.select("tr")
        ]
        if not rows:
            continue
        header = " ".join(rows[0]).lower()
        for r in rows[1:]:
            if len(r) < 3:
                continue
            if (
                slug.endswith("_in_film")
                and i == 0
                and "gross" in header
                and "title" in header
                and r[0].isdigit()
                and 1 <= int(r[0]) <= 10
            ):
                title = r[1].strip(' "†‡*')
                if "$" in title or len(title) < 2 or title.isdigit():
                    continue
                add(
                    int(slug[:4]),
                    3,
                    title,
                    f"“{title}” is among the year’s biggest box office hits.",
                    1 if int(r[0]) <= 5 else 2,
                )
            elif (
                slug.startswith("Billboard")
                and i == 0
                and r[0].isdigit()
                and 1 <= int(r[0]) <= (55 if expanded else 12)
            ):
                title = r[1].strip('" “”')
                if not title or not r[2] or len(r[2]) > 52:
                    continue
                add(
                    int(slug[-4:]),
                    4,
                    title,
                    f"“{title}” by {r[2]} ranks No. {r[0]} on Billboard’s year-end Hot 100.",
                    1 if int(r[0]) <= 5 else 2,
                )
            elif (
                "NBA" in slug
                and i == 1
                and len(r) >= 5
                and r[0].isdigit()
                and re.fullmatch(r"[0-4][–-][0-4]", r[3])
                and int(r[0]) >= 1950
            ):
                win, lose = (1, 4) if r[3][0] == "4" else (4, 1)
                add(
                    int(r[0]),
                    2,
                    "NBA Finals",
                    f"The {team(r[win])} beat the {team(r[lose])} in the NBA Finals.",
                )
            elif (
                "Super_Bowl" in slug
                and i == 1
                and len(r) > 5
                and r[3].isdigit()
                and r[5].isdigit()
            ):
                year = re.search(r"\b(19|20)\d\d\b", r[1])
                if year:
                    teams = [re.sub(" [anAN]$", "", team(r[j])) for j in [2, 4]]
                    add(
                        int(year[0]),
                        2,
                        "Super Bowl",
                        f"The {teams[0]} beat the {teams[1]} {r[3]}–{r[5]} in the Super Bowl.",
                    )
            elif (
                "English_football" in slug
                and i == 0
                and len(r) >= 5
                and re.fullmatch(r"\d{4}–\d\d", r[1])
            ):
                year = int(r[1][:4]) + 1
                add(
                    year,
                    2,
                    "English league football",
                    f"{team(r[2])} win the English league title, with {team(r[3])} finishing second.",
                )
            elif (
                ("Wimbledon" in slug or "Australian_Open" in slug)
                and "champion" in header
                and len(r) >= 6
                and re.fullmatch("[0-9]{4}", r[0])
                and r[2]
                and r[4]
            ):
                event = (
                    "Wimbledon women’s"
                    if "Wimbledon" in slug
                    else "Australian Open men’s"
                )
                add(
                    int(r[0]),
                    2,
                    event,
                    f"{team(r[2])} beats {team(r[4])} in the {event} singles final.",
                )
            elif (
                "Android" in slug
                and i == 0
                and len(r) > 4
                and r[0].startswith("Android ")
                and re.fullmatch(r"[A-Za-z]+ \d+, \d{4}", r[4])
            ):
                add(
                    int(r[4][-4:]),
                    1,
                    r[0],
                    f"Google releases {r[0]} for mobile devices.",
                )
            elif (
                "iPhone" in slug
                and i == 0
                and len(r) >= 5
                and r[0].startswith("iPhone")
                and r[0] not in {"iPhone X","iPhone 12 Pro / 12 Pro Max"}
                and re.match(r"[A-Za-z]+ \d+, \d{4}", r[3])
            ):
                add(
                    int(re.search(r"\d{4}", r[3])[0]),
                    1,
                    r[0],
                    f"Apple releases the {r[0]}.",
                    1,
                )
print(len(out), Counter(r["category"] for r in out))
with (root / (".cache/extra-extended.csv" if expanded else "data/extra.csv")).open("w", encoding="utf8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
