"""Read cached dated Wikipedia tables without guessing a date from article text."""

from pathlib import Path
from bs4 import BeautifulSoup
import csv, hashlib, re, json
from collections import Counter

root = Path(__file__).resolve().parents[1]
out = []
seen = set()


def key(t):
    return re.sub(r"[\W_]", "", t.casefold())


for path in sorted((root / "data").iterdir()):
    if path.suffix in (".csv", ".json") and path.name != "releases.csv":
        with path.open(encoding="utf-8-sig") as f:
            for r in json.load(f) if path.suffix == ".json" else csv.DictReader(f):
                seen.add((int(r["year"]), key(r["subject"])))


def add(year, category, title, event, difficulty):
    if not 1937 <= year <= 2025 or not 2 <= len(title) <= 64 or not key(title):
        return
    if re.search(
        r"\d{4}|[†‡\[\]{}|]|\b(?:porn|fuck|shit|bitch|sex|nigg|rape|asshole)\w*",
        event,
        re.I,
    ):
        return
    if (year, key(title)) in seen or title.isdigit():
        return
    seen.add((year, key(title)))
    out.append(
        dict(
            id="Release-" + hashlib.sha256(event.encode()).hexdigest()[:20],
            year=year,
            category=category,
            subject=title,
            event=event,
            verified=True,
            difficulty=difficulty,
            source="https://en.wikipedia.org/wiki/" + slug,
            notes="Dated release or premiere table. See data/releases.py.",
            region="International",
        )
    )


for path in sorted((root / ".cache/levels").glob("*.html")):
    slug = path.stem
    if not any(
        k in slug
        for k in (
            "best-selling",
            "Animation",
            "Netflix",
            "Marvel",
            "Pixar",
            "Indian_films",
        )
    ):
        continue
    soup = BeautifulSoup(path.read_text("utf8"), "html.parser")
    for s in soup.select("sup,.sortkey,.noprint,.mw-editsection,.bday"):
        s.decompose()
    for i, t in enumerate(soup.select("table.wikitable")):
        rows = [
            [
                c.get_text(" ", strip=True).strip(" †‡*")
                for c in r.find_all(["td", "th"], recursive=False)
            ]
            for r in t.select("tr")
        ]
        if not rows:
            continue
        h = rows[0]
        for n, r in enumerate(rows[1:]):
            if (
                "best-selling" in slug
                and "_video_games" in slug
                and "Release date" in h
                and len(r) == len(h)
            ):
                platform = (
                    slug.split("selling_")[1].split("_video_games")[0].replace("_", " ")
                )
                d = r[h.index("Release date")]
                if not re.fullmatch(r"[A-Z][a-z]+ \d{1,2}, \d{4}", d):
                    continue
                title = r[0]
                add(
                    int(d[-4:]),
                    7,
                    title,
                    f"“{title}” arrives on {platform}.",
                    2 if n < 18 else 3,
                )
            elif (
                "Indian_films" in slug
                and h[:2] == ["Rank", "Title"]
                and "Year" in h
                and len(h) == len(r)
            ):
                d = r[h.index("Year")]
                if d.isdigit() and r[0].isdigit():
                    add(int(d), 3, r[1], f"The Indian film “{r[1]}” is released.", 2)
            elif (
                "Netflix" in slug
                and h[:3] == ["Title", "Genre", "Premiere"]
                and len(r) == len(h)
            ):
                if re.fullmatch(r"[A-Z][a-z]+ \d{1,2}, \d{4}", r[2]):
                    add(int(r[2][-4:]), 7, r[0], f"“{r[0]}” premieres on Netflix.", 3)
            elif (
                "Film" in h
                and len(r) >= 3
                and ("Release date" in h or "U.S. release date" in h)
            ):
                k = h.index("Film")
                if len(r) <= k + 1 or "release date" not in h[k + 1].lower():
                    continue
                d = r[k + 1]
                m = re.match(r"^[A-Z][a-z]+ \d{1,2}, (\d{4})", d)
                if not m:
                    continue
                title = r[k]
                add(
                    int(m[1]),
                    3,
                    title,
                    (
                        f"“{title}” opens in US theaters."
                        if "Marvel" in slug
                        else f"The animated film “{title}” is released."
                    ),
                    1,
                )

freq = Counter(r["id"] for r in out)
print(len(out), sum(x > 1 for x in freq.values()))
out = [r for r in out if freq[r["id"]] == 1]
assert len(out) > 200 and len({r["id"] for r in out}) == len(out)
with (root / "data/releases.csv").open("w", encoding="utf8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(out)
print(len(out), Counter(r["category"] for r in out))
