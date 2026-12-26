"""Join offline annual and chart extensions, Nobel awards and singles finals."""
from pathlib import Path
from bs4 import BeautifulSoup
from collections import Counter
import re, csv, json, hashlib

root = Path(__file__).resolve().parents[1]
cache = root / ".cache"
data = root / "data"
seen = set()
events = set()
out = []


def rows(path):
    with path.open(encoding="utf-8-sig") as f:
        yield from (json.load(f) if path.suffix == ".json" else csv.DictReader(f))


def key(s):
    return re.sub(r"[\W_]", "", s.casefold())


for file in ["history.json", "milestones.json", "tables.json", "incidents.csv",
             "annual.csv", "extra.csv", "highlights.csv"]:
    for row in rows(data / file):
        seen.add((int(row["year"]), key(row["subject"])))
        events.add(key(row["event"]))


def add(year, category, subject, event, source, difficulty=2, **kwargs):
    year, category = int(year), int(category)
    pair = (year, key(subject))
    if not 1900 <= year <= 2025 or pair in seen or key(event) in events:
        return
    if len(event) > 148 or re.search(r"\b(?:19|20)\d\d\b|[\[\]<>|]|\b(?:fuck|shit|bitch|sex|nigg|porn)\w*", event, re.I):
        return
    seen.add(pair)
    events.add(key(event))
    out.append(dict(id="Library-" + hashlib.sha256(f"{year}:{category}:{event}".encode()).hexdigest()[:20],
                    year=year, category=category, subject=subject, event=event, source=source,
                    difficulty=int(difficulty), verified=True, region="International",
                    notes="Matched to dated table, award year or annual index. See data/library.py."))


for path in sorted(cache.glob("List_of_*Open*singles_champions.html")):
    soup = BeautifulSoup(path.read_bytes().decode("utf8"), "html.parser")
    for sub in soup.select("sup,.sortkey,.noprint"):
        sub.decompose()
    for table in soup.select("table.wikitable"):
        if "Champion" not in table.select_one("tr").get_text():
            continue
        for tr in table.select("tr"):
            cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td","th"],recursive=False)]
            if len(cells) != 6 or not re.fullmatch("[0-9]{4}", cells[0]):
                continue
            y = int(cells[0])
            if y < 1969 or "walkover" in cells[-1].lower():
                continue
            winner, runner = [cells[i].split(" (")[0].strip(" †‡*") for i in (2,4)]
            title = "French Open" if "French" in path.name else "Australian Open"
            group = "women" if "women" in path.name else "men"
            if winner and runner:
                add(y, 2, f"{title} {group} singles", f"{winner} beats {runner} in the {group}’s singles final at the {title}.",
                    "https://en.wikipedia.org/wiki/" + path.stem)

for r in json.loads((cache / "nobel-latest.json").read_text("utf8"))["nobelPrizes"]:
    category = r["category"]["en"]
    if category not in ("Chemistry", "Physiology or Medicine"):
        continue
    people = [p["knownName"]["en"] for p in r.get("laureates", [])]
    if not people:
        continue
    names = ", ".join(people[:-1]) + " and " + people[-1] if len(people)>1 else people[0]
    year = int(r["awardYear"])
    slug = "chemistry" if category=="Chemistry" else "medicine"
    add(year, 5, "Nobel Prize in "+category, f"{names} {'share' if len(people)>1 else 'wins'} the Nobel Prize in {category}.",
        f"https://www.nobelprize.org/prizes/{slug}/{year}/summary/", 2)

for row in rows(cache / "extra-extended.csv"):
    if int(row["category"])==4 and re.search(r"No\. (?:1[3-9]|[2-5][0-9]) ",row["event"]):
        add(**row)
for row in rows(cache / "annual-extended.csv"):
    if int(row["category"]) != 4:
        add(**row)
assert len(out)>2000
with (data / "library.csv").open("w",encoding="utf8",newline="") as f:
    w = csv.DictWriter(f,fieldnames=list(out[0]),lineterminator="\n")
    w.writeheader()
    w.writerows(out)
print(len(out),Counter(r["category"] for r in out))
