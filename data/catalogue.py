"""Build a bounded, source-linked event index offline. No network during play."""

from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote, unquote
import unicodedata

root = Path(__file__).resolve().parents[1]
src = root / ".cache/facts"
target = root / "data/catalogue.csv"
sources = {
    "matches.csv": "https://raw.githubusercontent.com/martj42/international_results/master/results.csv",
    "launch.tsv": "https://planet4589.org/space/gcat/tsv/launch/launch.tsv",
    "films.json": "https://raw.githubusercontent.com/prust/wikipedia-movie-data/master/movies.json",
    "hot100.json": "https://raw.githubusercontent.com/mhollingshead/billboard-hot-100/main/all.json",
    "usgs.csv": "https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=1900-01-01&endtime=2026-01-01&minmagnitude=6.8",
    "tate.csv": "https://raw.githubusercontent.com/tategallery/collection/master/artwork_data.csv",
}


def key(x):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", x).casefold())


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:22]


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from (json.load(f) if path.suffix == ".json" else csv.DictReader(f))


def normal(x):
    return " ".join(x.split())


seen, subjects = set(), set()
for path in sorted((root / "data").glob("*")):
    if path == target or path.suffix not in (".csv", ".json"):
        continue
    for x in records(path):
        seen.add(key(x["event"]))
        subjects.add((int(x["year"]), key(x["subject"])))

pools = defaultdict(list)
unsafe = re.compile(
    r"\b(?:porn|fuck|bitch|shit|sex|nigg|rape|asshole|pussy|faggot|cock|cunt|eroti|xxx|slut)\w*|\b(?:19|20)\d\d\b|https?:|[<>|\[\]{}�]|[\x00-\x1f]",
    re.I,
)


def add(bucket, year, c, subject, event, url, level, note, weight=0):
    if not 1900 <= year <= 2025 or not key(subject) or not url.startswith("https://"):
        return
    if (
        len(event) > 148
        or len(event) < 14
        or str(year) in event
        or unsafe.search(event)
        or len(url) > 430
    ):
        return
    tag = digest(event)
    pools[bucket].append(
        (
            level,
            -weight,
            tag,
            dict(
                id=bucket + "-" + tag,
                year=year,
                category=c,
                subject=subject,
                event=event,
                source=url,
                difficulty=level,
                verified=True,
                region="International",
                notes=note,
            ),
        )
    )


# Accept American movie metadata only when the linked article summary independently
# matches the cast member, title and film year. No source prose is exported.
stars = set(
    "Tom Hanks|Leonardo DiCaprio|Tom Cruise|Will Smith|Dwayne Johnson|Keanu Reeves|Johnny Depp|Brad Pitt|Robert Downey Jr.|Scarlett Johansson|Emma Watson|Daniel Radcliffe|Jennifer Lawrence|Chris Hemsworth|Ryan Reynolds|Robin Williams|Angelina Jolie|Morgan Freeman|Christian Bale|Julia Roberts|Meryl Streep|Denzel Washington|Matt Damon|Jackie Chan|Harrison Ford|Jim Carrey|Zendaya|Arnold Schwarzenegger|Sylvester Stallone|Marilyn Monroe|Charlie Chaplin|Audrey Hepburn|Al Pacino|Robert De Niro|Bruce Willis|Samuel L. Jackson|Eddie Murphy|Jack Nicholson|Clint Eastwood|Leonard Nimoy|Anne Hathaway|Vin Diesel|Natalie Portman|Benedict Cumberbatch|Chris Evans|Ryan Gosling|Margot Robbie|Sandra Bullock|Tom Holland|Matt LeBlanc|Kate Winslet|Michael J. Fox|Cameron Diaz|Adam Sandler|Joaquin Phoenix|Matthew McConaughey".split(
        "|"
    )
)
directors = [
    "Christopher Nolan",
    "James Cameron",
    "Steven Spielberg",
    "Martin Scorsese",
    "Quentin Tarantino",
    "David Fincher",
    "Tim Burton",
    "Alfred Hitchcock",
    "Ridley Scott",
    "George Lucas",
    "Stanley Kubrick",
    "Peter Jackson",
    "Wes Anderson",
    "Francis Ford Coppola",
    "Denis Villeneuve",
    "Greta Gerwig",
]
for m in records(src / "films.json"):
    y = m["year"]
    title = normal(m["title"])
    text = m.get("extract") or ""
    link = m.get("href") or ""
    if (
        not 3 <= len(title) <= 58
        or not link
        or not key(text).startswith(key(title))
        or not key(unquote(link)).startswith(key(title))
    ):
        continue
    if not re.search(r"\b" + str(y) + r"\b[^.]{0,72}\bfilm\b", text[:160], re.I):
        continue
    if re.search(
        r"television|direct-to-video|short film|adult film|documentary|serial film",
        text[:220],
        re.I,
    ):
        continue
    cast = [
        a
        for a in m["cast"]
        if a in text
        and 5 <= len(a) <= 32
        and " " in a
        and not re.search(r"[\d()/:;]", a)
    ]
    if not cast:
        continue
    actor = next((a for a in cast if a in stars), cast[0])
    famous = sum(a in stars for a in cast) * 2 + sum(d in text for d in directors) * 3
    link = "https://en.wikipedia.org/wiki/" + quote(unquote(link), safe="()_-',:")
    add(
        "Screen",
        y,
        3,
        title,
        f"The cast of “{title}” includes {actor}.",
        link,
        1 if famous >= 6 else 2 if famous >= 3 else 3,
        "Film year, title and cast matched in the linked article synopsis.",
        famous * 100 + min(len(m["cast"]), 18),
    )


# Use the date on the chart rather than the single's release date.
hits = {}
for week in records(src / "hot100.json"):
    day = date.fromisoformat(week["date"])
    if day.year > 2025:
        continue
    for row in week["data"]:
        title, artist = normal(row["song"]), normal(row["artist"])
        rank = row["this_week"]
        if (
            not isinstance(rank, int)
            or rank not in range(1, 41)
            or not 2 <= len(title) <= 52
            or len(artist) > 54
        ):
            continue
        if re.search(r"[/\[\]]", title) or not artist:
            continue
        k = (key(title), key(artist))
        if k not in hits or rank < hits[k][0]:
            hits[k] = [rank, day, title, artist, 1]
        elif rank == hits[k][0]:
            hits[k][-1] += 1
for rank, day, title, artist, weeks in hits.values():
    event = f"“{title}” by {artist} is No. {rank} on the US Hot 100 dated {day.day} {day:%B}."
    add(
        "Charts",
        day.year,
        4,
        title,
        event,
        "https://www.billboard.com/charts/hot-100/" + day.isoformat() + "/",
        1 if rank == 1 and weeks >= 4 else 2 if rank == 1 else 3,
        f"Hot 100 issue dated {day}. Weeks at this rank through 2025: {weeks}.",
        (41 - rank) * 100 + weeks,
    )


tournaments = {
    "FIFA World Cup": "World Cup",
    "Copa América": "Copa América",
    "UEFA Euro": "European Championship",
    "AFC Asian Cup": "Asian Cup",
    "African Cup of Nations": "Africa Cup of Nations",
    "Gold Cup": "Gold Cup",
    "FIFA Confederations Cup": "Confederations Cup",
    "UEFA Nations League": "UEFA Nations League",
    "Asian Games": "Asian Games",
    "British Home Championship": "British Home Championship",
    "Gulf Cup": "Gulf Cup",
    "CONCACAF Nations League": "CONCACAF Nations League",
    "AFF Championship": "AFF Championship",
    "EAFF Championship": "East Asian Championship",
    "SAFF Championship": "SAFF Championship",
}
for x in records(src / "matches.csv"):
    match = x["tournament"]
    d = date.fromisoformat(x["date"])
    if (
        match not in tournaments
        or not x["home_score"].isdigit()
        or not x["away_score"].isdigit()
    ):
        continue
    if match == "Asian Games" and d.year >= 2002:
        continue
    pair = [x["home_team"], x["away_team"]]
    if any(
        (a == "Germany" and 1949 <= d.year <= 1990)
        or (a == "Russia" and d.year < 1992)
        or (a == "Serbia" and d.year < 2007)
        or (a == "Czech Republic" and d.year < 1993)
        or (a == "DR Congo" and d.year < 1998)
        or (a == "Northern Ireland" and d.year < 1954)
        for a in pair
    ):
        continue
    h, v = pair
    home, away = int(x["home_score"]), int(x["away_score"])
    if home == away or not x["city"] or x["city"] == "Unknown":
        continue
    if home < away:
        h, v, home, away = v, h, away, home
    event = f"{h} beat {v} {home}–{away} in men’s {tournaments[match]} football in {x['city']}."
    add(
        "Match",
        d.year,
        2,
        f"{h} v {v} {d:%d %B}",
        event,
        "https://github.com/martj42/international_results/blob/master/results.csv",
        2 if match == "FIFA World Cup" and home >= 4 else 3,
        f"Men's international results, {match}, {d}, {x['city']}.",
        (match == "FIFA World Cup") * 100 + home + away,
    )


for q in records(src / "usgs.csv"):
    if q["status"] != "reviewed" or q["type"] != "earthquake" or not q["place"]:
        continue
    d = date.fromisoformat(q["time"][:10])
    loc = q["place"]
    if re.search(r"\d{4}|earthquake", loc, re.I):
        continue
    mag = float(q["mag"])
    if mag < 7:
        continue
    place = loc if re.match(r"^\d+ km ", loc) else "near " + loc
    add(
        "Quake",
        d.year,
        5,
        q["id"],
        f"A magnitude {mag:g} earthquake strikes {place} on {d.day} {d:%B} (UTC).",
        "https://earthquake.usgs.gov/earthquakes/eventpage/" + q["id"],
        3,
        "USGS reviewed origin time in UTC, magnitude and epicentral location.",
        mag,
    )


with (src / "launch.tsv").open(encoding="utf8") as f:
    for row in csv.reader(f, delimiter="\t"):
        if (
            len(row) < 30
            or row[26].strip() != "OS"
            or not re.fullmatch(r"\d{4}-\d+", row[0].strip())
        ):
            continue
        try:
            d = datetime.strptime(normal(row[2])[:11].strip(), "%Y %b %d")
        except ValueError:
            continue
        craft = normal(row[7])
        if not re.fullmatch(
            r"[A-Za-z][A-Za-z .'+0-9()-]{2,35}", craft
        ) or not re.search(r"[A-Za-z]{3}", craft):
            continue
        if re.match(
            "Starlink|Kosmos|Cosmos|USA |Yaogan|Orbital weapon|KH-|OneWeb", craft, re.I
        ):
            continue
        if "?" in row[2] or row[3] == "-":
            continue
        important = bool(
            re.match(
                r"Voyager|Galileo|Pioneer|Hubble|Apollo|Vostok|Gemini|Chandrayaan|Mars |Viking|Sputnik|Rosetta|Cassini|Juno|New Horizons|Shenzhou",
                craft,
                re.I,
            )
        )
        add(
            "Flight",
            d.year,
            1,
            craft,
            f"{craft} launches on a {row[3].strip()} rocket on {d.day} {d:%B}.",
            sources["launch.tsv"],
            2 if important else 3,
            "GCAT successful orbital launch "
            + row[0].strip()
            + ", flight name and rocket model.",
            int(important),
        )


for x in records(src / "tate.csv"):
    if (
        not x["year"].isdigit()
        or x["dateText"] != x["year"]
        or not x["url"].startswith("http://www.tate.org.uk/art/artworks/")
    ):
        continue
    name = x["artist"].split(", ")
    if len(name) < 2 or not re.fullmatch(r"[^\d,()]+", name[1]):
        continue
    artist = normal(name[1] + " " + name[0])
    title = normal(x["title"])
    if not 4 <= len(title) <= 49 or re.search(
        "untitled|no title|nude|study for|unknown|^no\\.|^\\d+", title, re.I
    ):
        continue
    if not re.match(
        "Oil |Acrylic |Watercolour|Screenprint|Lithograph|Etching|Graphite|Ink |Bronze",
        x["medium"],
    ):
        continue
    prominent = artist in [
        "Andy Warhol",
        "David Hockney",
        "Roy Lichtenstein",
        "Pablo Picasso",
        "Piet Mondrian",
        "Salvador Dalí",
        "Henri Matisse",
        "Francis Bacon",
        "Jackson Pollock",
        "Damien Hirst",
        "Wassily Kandinsky",
        "Mark Rothko",
        "Paul Klee",
        "Lucian Freud",
        "Henry Moore",
    ]
    add(
        "Art",
        int(x["year"]),
        7,
        title,
        f"{artist} creates “{title}”, catalogued by Tate.",
        x["url"].replace("http:", "https:"),
        3,
        "Tate exact dateText equals year. Accession " + x["accession_number"] + ".",
        int(prominent),
    )


import html

texts = {}
for f in sorted(src.glob("yr*.html")):
    y = int(f.stem[2:])
    page = f.read_text("utf8")
    body = page.partition('id="Events"')[2].split("<h2")[0]
    texts[y] = normal(html.unescape(re.sub("<[^>]+>", " ", page))).lower()
    for title in sorted(set(re.findall('title="(' + str(y) + ' [^"]{4,72})"', body))):
        subject = html.unescape(title[5:])
        if not re.fullmatch(
            r"[\w ,’'–-]+(?:presidential election|general election|parliamentary election|independence referendum|constitutional referendum)",
            subject,
        ):
            continue
        if re.search(
            r"(?:local|regional|state|primary|mayoral|cancelled|scheduled|proposed|postponed|by-election)",
            subject,
            re.I,
        ):
            continue
        add(
            "Vote",
            y,
            0,
            subject,
            f"The {subject} takes place.",
            "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_")),
            3,
            "Election listed under Events in the same annual chronology.",
        )

for line in (root / "data/turning_points.psv").read_text("utf8").splitlines():
    y, c, term, event = line.split("|")
    y, c = int(y), int(c)
    if term.lower() not in texts[y]:
        print("excluded", y, term)
        continue
    add(
        "Landmark",
        y,
        c,
        term,
        event,
        f"https://en.wikipedia.org/wiki/{y}",
        1,
        "Editorial timeline. Reference topic: " + term,
    )


from bs4 import BeautifulSoup


def tables(name):
    soup = BeautifulSoup((src / name).read_bytes(), "html.parser")
    for node in soup.select("sup"):
        node.decompose()
    for table in soup.select("table"):
        yield [
            [normal(c.get_text(" ", strip=True)) for c in tr.select("td,th")]
            for tr in table.select("tr")
        ]


def country(s):
    return bool(re.fullmatch(r"[A-Za-zÀ-ž’' .-]{3,44}", s)) and not s.startswith("The ")


for r in next(tables("euro.html")):
    if len(r) != 3 or not r[1].isdigit() or not r[2][:4].isdigit():
        continue
    place = r[0]
    url = "https://www.ecb.europa.eu/euro/intro/html/index.en.html"
    if int(r[1]) >= 1995:
        add(
            "Union",
            int(r[1]),
            0,
            place + " EU accession",
            f"{place} joins the European Union.",
            url,
            2,
            "ECB country table. EU entry year.",
        )
    if int(r[2][:4]) != 1999:
        add(
            "Currency",
            int(r[2][:4]),
            6,
            place + " euro adoption",
            f"{place} adopts the euro as its currency.",
            url,
            2,
            "ECB country table. Euro adoption year.",
        )

for table in tables("imflist.html"):
    for r in table:
        if len(r) != 2 or not country(r[0]):
            continue
        try:
            d = datetime.strptime(r[1], "%B %d, %Y")
        except ValueError:
            continue
        add(
            "Fund",
            d.year,
            6,
            r[0] + " IMF entry",
            f"{r[0]} joins the International Monetary Fund on {d.day} {d:%B}.",
            "https://www.imf.org/external/np/sec/memdir/memdate.htm",
            3,
            "Effective membership date in IMF table.",
        )
for i, table in enumerate(tables("worldbank.html")):
    agencies = [
        "International Bank for Reconstruction and Development",
        "International Development Association",
        "International Finance Corporation",
    ]
    if i >= len(agencies):
        break
    for row in table:
        for cell in row:
            place, _, when = cell.partition(",")
            place = place.strip()
            if not country(place):
                continue
            try:
                d = datetime.strptime(when.strip(), "%b %d, %Y")
            except ValueError:
                continue
            add(
                "Bank",
                d.year,
                6,
                place + " " + agencies[i],
                f"{place} joins the {agencies[i]} on {d.day} {d:%B}.",
                "https://www.worldbank.org/en/about/leadership/members",
                3,
                "Membership table for " + agencies[i] + ".",
            )
# Keep the mix stable when an upstream table grows. The least recognizable
# rows are held back and can fill sparse categories without crowding out hits.
result = []


def take(bucket, cap):
    accepted = 0
    for _, __, tag, row in sorted(pools[bucket], key=lambda r: r[:3]):
        if accepted >= cap or len(result) >= 32068:
            break
        subject = (row["year"], key(row["subject"]))
        k = key(row["event"])
        if k in seen or subject in subjects:
            continue
        subjects.add(subject)
        seen.add(k)
        accepted += 1
        result.append(row)


for k, limit in [
    ("Landmark", 300),
    ("Currency", 40),
    ("Union", 40),
    ("Fund", 200),
    ("Bank", 600),
    ("Vote", 800),
    ("Quake", 1700),
    ("Flight", 3100),
    ("Match", 5200),
    ("Art", 3900),
    ("Charts", 8200),
    ("Screen", 16000),
]:
    take(k, limit)
print(len(result), Counter(x["id"].split("-")[0] for x in result))
print(Counter(x["category"] for x in result), Counter(x["difficulty"] for x in result))
if len(result) != 32068:
    raise ValueError("Check for missing or changed input files")
with target.open("w", encoding="utf8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(result[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(result)
