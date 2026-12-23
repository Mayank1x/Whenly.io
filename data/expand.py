"""Build the reviewed source snapshot offline. Inputs are in .cache/history."""

from pathlib import Path
import json, csv, re, hashlib
from collections import Counter
from datetime import datetime

root = Path(__file__).resolve().parents[1]
cache = root / ".cache/history"
out = []
seen = set()


def store(key, k, y, topic, sentence, region="International", level=2, source=None):
    if (
        not 1900 <= y <= 2025
        or not topic
        or not sentence
        or re.search(r"\b(?:19|20)\d{2}\b", sentence)
    ):
        return
    sentence = (
        sentence.replace("by (Bayside Boys Mix) Los del Río", "by Los del Río")
        .replace(" at MCG", " at the Melbourne Cricket Ground")
        .replace("5 wickets DLS", "5 wickets under the DLS method")
    )
    sentence = sentence.strip().rstrip(".")
    if sentence in seen:
        return
    seen.add(sentence)
    out.append(
        dict(
            id=key,
            category=k,
            year=y,
            subject=topic,
            event=sentence + ".",
            exact="This year — " + sentence + "." if level < 4 else None,
            difficulty=level,
            region=region,
            verified=True,
            source=source or url,
            notes="Year and named event from source record. " + key.split("-")[0],
        )
    )


def table(s, i=0):
    global url
    f = next(cache.glob("List_of_" + s + "*.json"))
    url = "https://en.wikipedia.org/wiki/" + f.stem
    return [row for row in json.loads(f.read_text())[i] if row]


def rid(prefix, subject):
    return prefix + "-" + hashlib.sha256(subject.encode()).hexdigest()[:16]


def years(a):
    return re.fullmatch(r"(19\d{2}|20[012]\d)", a)


for prize in json.loads((cache / "nobel.json").read_bytes())["nobelPrizes"]:
    kind = prize["category"]["en"]
    if kind not in ["Physiology or Medicine", "Peace", "Chemistry"]:
        continue
    y = int(prize["awardYear"])
    for person in prize.get("laureates", []):
        name = (person.get("knownName") or person.get("orgName") or {}).get("en")
        if not name:
            continue
        what = "Nobel Peace Prize" if kind == "Peace" else "Nobel Prize in " + kind
        store(
            "Laureate-" + str(y) + "-" + person["id"],
            0 if kind == "Peace" else 5,
            y,
            name,
            f"{name} is a laureate of the {what} for this award year",
            level=4,
            source=prize["links"][0]["href"],
        )
with (cache / "unesco.csv").open(encoding="utf-8-sig") as f:
    for row in csv.DictReader(f, delimiter=";"):
        name = " ".join(row["name_en"].split())
        country = row["states_names"].replace(";", ", ")
        if not years(row["date_inscribed"]) or not name or not country:
            continue
        site = row["id_no"]
        store(
            "Heritage-" + site,
            0,
            int(row["date_inscribed"]),
            name,
            f"UNESCO adds “{name}” to the World Heritage List ({country})",
            country,
            4,
            "https://whc.unesco.org/en/list/" + site + "/",
        )

movies = set()


def film(title, y, company="", popular=False):
    title = title.strip(" †*")
    if (
        not title
        or title in movies
        or len(title) > 70
        or "$" in title
        or title.startswith("(")
    ):
        return
    movies.add(title)
    region = "US" if company else "International"
    event = (
        f"{company} releases “{title}” in the US"
        if company
        else f"The film “{title}” is released"
    )
    store(rid("Film", title), 3, y, title, event, region, 1 if popular else 2)


for s, j, offset, company in [("Pixar", 0, 1, "Pixar"), ("Walt", 0, 0, "Disney")] + [
    ("Marvel", i, 0, "Marvel Studios") for i in range(6)
]:
    for c in table(s, j)[1:]:
        if len(c) <= offset + 1:
            continue
        date = re.search(r"\b(19\d\d|20\d\d)\b", c[offset + 1])
        if date:
            film(c[offset], int(date[1]), company, True)
for c in table("highest", 2)[1:]:
    if (
        len(c) > 2
        and years(c[0])
        and int(c[0]) >= 1915
        and c[1]
        not in [
            "The Birth of a Nation (II)",
            "The Jungle Book",
            "The Lion King",
            "Beauty and the Beast",
            "Aladdin",
            "King Kong",
            "Ben-Hur",
            "Cleopatra",
            "Cinderella",
            "A Star Is Born",
            "Robin Hood",
        ]
    ):
        film(c[1], int(c[0]), "", int(c[0]) >= 1970)
for c in table("Billboard")[2:]:
    if len(c) != 7 or not years(c[0]):
        continue
    for i, genre in [(1, "pop"), (3, "R&B"), (5, "country")]:
        song = re.fullmatch(r'"\s*([^"]+?)\s*"\s+(.+)', c[i])
        if not song:
            continue
        name, artist = song.groups()
        if len(artist) > 55 or len(name) > 55 or " / " in name or name.startswith("("):
            continue
        y = int(c[0])
        chart = (
            "US year-end singles chart"
            if i == 1
            else "US year-end " + genre + " singles chart"
        )
        store(
            f"Billboard-{i}-{y}",
            4,
            y,
            name,
            f"“{name}” by {artist} tops Billboard’s {chart}",
            "US",
            2 if i == 1 else 4,
        )
for c in table("Cricket", 1)[1:]:
    if not years(c[0]):
        continue
    place = c[6].split(" ,")[0] if len(c) == 8 else "Lord’s"
    store(
        "Cricket-" + c[0],
        2,
        int(c[0]),
        c[1],
        f"{c[1]} beat {c[4]} in the men’s Cricket World Cup final at {place}",
        level=1,
    )
for c in table("FIFA_Women", 1)[1:]:
    if not years(c[0]):
        continue
    store(
        "WomensCup-" + c[0],
        2,
        int(c[0]),
        c[1],
        f"{c[1]} beat {c[3]} in the Women’s World Cup final at {c[4]}",
    )
for c in table("Indian")[2:]:
    if not years(c[0]):
        continue
    winner = re.split(r" \(| \d", c[1])[0]
    runner = re.split(r" \(| \d", c[3])[0]
    store(
        "IPL-" + c[0],
        2,
        int(c[0]),
        winner,
        f"{winner} beat {runner} in the IPL final by {c[2]}",
        "India",
    )
totals = Counter()
for c in table("Formula", 1)[2:]:
    if not years(c[0]):
        continue
    name = c[1].strip(" *†")
    totals[name] += 1
    ordinal = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh"][
        totals[name] - 1
    ]
    store(
        "F1-" + c[0],
        2,
        int(c[0]),
        name,
        f"{name} wins a {ordinal} Formula One drivers’ title",
        level=2,
    )
for c in table("Olympic")[1:]:
    if c[0] or len(c) < 7:
        continue
    opened = re.search(r"\d+ [A-Z][a-z]+ (\d{4})$", c[-3])
    if not opened:
        continue
    y = int(opened[1])
    j = 2 if years(c[1]) else 1
    city = c[j + 2]
    season = "Summer" if c[j] else "Winter"
    if (
        not city
        or len(city) > 35
        or y in (1906, 1956)
        or city
        in (
            "London",
            "Paris",
            "St. Moritz",
            "Lake Placid",
            "Los Angeles",
            "Innsbruck",
            "Tokyo",
            "Cortina d'Ampezzo",
            "Athens",
        )
    ):
        continue
    store(
        "Olympics-" + str(y) + season,
        2,
        y,
        city,
        f"The {season} Olympics open in {city}",
        level=1,
    )
for c in table("G20")[1:21]:
    y = int(c[1][-4:])
    if y == 2020:
        continue
    city = c[3].split(" (")[0]
    store(
        "G20-" + c[0], 6, y, city, f"{city} hosts the {c[0]} G20 leaders’ summit", c[2]
    )
for c in table("Space_Shuttle", 1)[1:]:
    if (
        len(c) < 6
        or not re.match(r"^[0-9]+ [A-Z][a-z]+ [0-9]{4}", c[1])
        or not c[4].isdigit()
    ):
        continue
    date = " ".join(c[1].split()[:3])
    if c[3] not in ("Columbia", "Challenger", "Discovery", "Atlantis", "Endeavour"):
        continue
    store(
        "Shuttle-" + c[0],
        1,
        int(date[-4:]),
        c[2],
        f"On {date[:-5]}, space shuttle {c[3]} launches on mission {c[2]} with a crew of {c[4]}",
        "US",
        4,
    )
for c in table("European_Cup", 1)[1:]:
    if (
        len(c) != 8
        or not re.match(r"^\d{4}–\d{2}", c[0])
        or not c[2]
        or not c[4]
        or not c[6]
    ):
        continue
    y = int(c[0][:4]) + 1
    comp = "European Cup" if y < 1993 else "Champions League"
    venue = c[6].split(" ,")[0]
    store(
        "UEFA-" + str(y),
        2,
        y,
        c[2],
        f"{c[2]} defeat {c[4]} in the {comp} final at {venue}",
        "Europe",
        4,
    )
for s, i in [("highest-grossing_Indian", 0), ("highest-grossing_Hindi", 4)]:
    for c in table(s, i)[1:]:
        if len(c) < 3:
            continue
        year = c[0] if i else c[-2]
        title = c[1].strip(" †*")
        if (
            not years(year)
            or title in movies
            or not title
            or len(title) > 55
            or not c[0].isdigit()
        ):
            continue
        movies.add(title)
        store(
            rid("IndianFilm", title),
            3,
            int(year),
            title,
            f"The Indian film “{title}” is released",
            "India",
            1,
        )
for i in range(1, 6):
    for c in table("Indian_satellites", i):
        if (
            len(c) < 7
            or not c[0].isdigit()
            or not re.fullmatch(r"\d{4}-\d{3}[A-Z]+", c[3])
        ):
            continue
        match = re.match(r"(\d+ [A-Z][a-z]+) (\d{4})", c[6])
        if (
            not match
            or not c[3].startswith(match[2])
            or len(c[1]) > 50
            or any(
                x in c[1] for x in ("Formerly", "•", "India United States", "PS4 With")
            )
        ):
            continue
        store(
            "Orbit-" + c[3],
            1,
            int(match[2]),
            c[1],
            f"On {match[1]}, the Indian spacecraft {c[1]} launches into space",
            "India",
            4,
        )
for line in (root / "data/landmarks.psv").read_text(encoding="utf8").splitlines():
    k, y, title, event = line.split("|")
    p = cache / f"ref{y}-{title}.txt"
    if not p.exists() or not re.search(r"\b" + y + r"\b", p.read_text(encoding="utf8")):
        continue
    if title in ("IBM_701", "Death_of_Queen_Victoria"):
        continue
    store(
        "Story-" + title,
        int(k),
        int(y),
        title.replace("_", " "),
        event,
        (
            "India"
            if re.search("India|Gandhi|ISRO|Rakesh|Chandrayaan", event)
            else "International"
        ),
        1,
        "https://en.wikipedia.org/wiki/" + title,
    )
print(Counter(x["id"].split("-")[0] for x in out))
assert len({x["id"] for x in out}) == len(out)
(root / "data/history.json").write_text(
    json.dumps(out, indent=1, ensure_ascii=False), encoding="utf8"
)
