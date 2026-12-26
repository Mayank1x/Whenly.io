"""Rebuild the annual event snapshot from cached Wikipedia and NASA HTML.

Wikipedia file names are article slugs with colons replaced by underscores.
NASA files use their solar and lunar catalog identifiers. Output rows carry
the original source URL. No network calls are made during gameplay.
"""

from pathlib import Path
import sys
expanded = "--extended" in sys.argv
from bs4 import BeautifulSoup
import re, json, hashlib, csv, calendar
from collections import defaultdict, Counter

root = Path(__file__).resolve().parents[1]
cache = root / ".cache/annual"
wiki = "https://en.wikipedia.org/wiki/"
output = []
counts = Counter()
seen = set()


def clean(s):
    return " ".join(re.sub(r"\[[^\]]*\]", "", s).split()).strip(" †‡*◊♦§")


def key(s):
    return re.sub(r"[^a-z0-9]", "", s.casefold())


def add(y, k, subject, event, source, level=3, limit=14 if expanded else 6):
    y = int(y)
    if (
        not 1900 <= y <= 2025
        or counts[y, k] >= limit
        or not subject
        or re.search(r"\b(?:19|20)\d\d\b", event)
    ):
        return
    if (y, key(subject)) in seen or len(key(subject)) < 3 or len(event) > 155:
        return
    seen.add((y, key(subject)))
    counts[y, k] += 1
    output.append(
        dict(
            id="Annual-" + hashlib.sha256(f"{y}-{k}-{event}".encode()).hexdigest()[:18],
            year=y,
            category=k,
            subject=subject,
            event=event,
            verified=True,
            difficulty=level,
            source=source,
            notes="Matched to a dated source row or annual category. See data/annual.py.",
            region="International",
        )
    )


def tables(p):
    js = p.with_suffix(".json")
    if js.exists():
        return json.loads(js.read_text("utf8"))
    b = BeautifulSoup(p.read_bytes().decode("utf8"), "html.parser")
    data = [
        [
            [
                clean(c.get_text(" ", strip=True))
                for c in r.find_all(["th", "td"], recursive=False)
            ]
            for r in t.select("tr")
        ]
        for t in b.select("table.wikitable")
    ]
    js.write_text(json.dumps(data), "utf8")
    return data


companies = []
for p in sorted(cache.glob("List_of_*.html")):
    url = wiki + p.stem
    for table in tables(p):
        if not table:
            continue
        h = table[0]
        for row in table[1:]:
            if len(row) < 3:
                continue
            if "companies" in p.stem and "Founded" in h:
                i = h.index("Founded")
                if (
                    len(row) > i
                    and re.fullmatch(r"\d{4}", row[i])
                    and len(row[0]) < 54
                    and not re.search("[()/]", row[0])
                ):
                    companies.append((row[i], row[0], url, row[h.index("Industry")]))
            elif (
                "US_Open" in p.stem
                and "Champion" in h
                and len(row) == 6
                and row[0].isdigit()
            ):
                y = int(row[0])
                name = row[2].split(" (")[0].strip()
                sex = "women" if "women" in p.stem else "men"
                opp = row[4].split(" (")[0].strip()
                title = "US Open" if y >= 1968 else "US National Championships"
                add(
                    y,
                    2,
                    name,
                    f"{name} defeats {opp} in the {sex}’s singles final at the {title}.",
                    url,
                )
            elif (
                "World_Series" in p.stem
                and "Winning team" in h
                and row[0].isdigit()
                and len(row) >= 5
                and "(" in row[1]
            ):
                team = row[1].split(" (")[0]
                opp = next((x.split(" (")[0] for x in row[3:] if " (" in x), None)
                if not opp:
                    continue
                add(
                    row[0],
                    2,
                    team,
                    f"The {team} beat the {opp} in the World Series.",
                    url,
                    2,
                )
            elif (
                "Boat_Race" in p.stem
                and h[0] == "No."
                and row[2] in ["Cambridge", "Oxford"]
                and re.search(r"\d{4}$", row[1])
                and len(row) == 7
            ):
                add(
                    row[1][-4:],
                    2,
                    "Boat Race",
                    f"{row[2]} wins the men’s Oxford–Cambridge Boat Race in {row[3]}.",
                    url,
                )
brands = "adidas google facebook apple toyota netflix samsung infosys tata tata motors air india reliance amazon spotify bytedance huawei ferrari porsche volkswagen mercedes benz lego ikea nokia rolex nestle zara red bull spotify uber zoom whatsapp shopify flipkart zomato swiggy alibaba tencent xiaomi".split()
dates = defaultdict(set)
for y, name, url, industry in companies:
    dates[key(name)].add(y)
for y, name, url, industry in sorted(
    companies,
    key=lambda c: (
        not any(x in c[1].lower().split() for x in brands),
        len(c[1]) < 5,
        len(c[1]) > 26,
        c[1],
    ),
):
    if len(dates[key(name)]) > 1 or name in (
        "Tata Motors",
        "Porsche SE",
        "Tata Motors Passenger Vehicles",
    ):
        continue
    k = (
        1
        if industry in ("Technology", "Telecommunications") and counts[int(y), 1] < 3
        else 6
    )
    label = "technology company" if k == 1 else "company"
    add(
        y,
        k,
        name,
        (
            f"{name} is founded."
            if name.startswith("The ")
            else f"The {label} {name} is founded."
        ),
        url,
        2 if name.lower() in brands else 3,
    )
for p in sorted(cache.glob("[SL]E*.html")):
    kind = p.stem[:2]
    url = f"https://eclipse.gsfc.nasa.gov/{kind}cat5/{p.name}"
    for line in p.read_text("latin1").splitlines():
        cols = re.sub("<[^>]+>", "", line).split()
        if (
            len(cols) < 10
            or not re.fullmatch(r"\d{5}", cols[0])
            or not cols[1].isdigit()
        ):
            continue
        if cols[2] not in calendar.month_abbr:
            continue
        y = int(cols[1])
        month = calendar.month_name[list(calendar.month_abbr).index(cols[2])]
        typ = {
            "T": "total",
            "A": "annular",
            "H": "hybrid",
            "N": "penumbral",
            "P": "partial",
        }[cols[8][0]]
        obj = "solar" if kind == "SE" else "lunar"
        subject = f"{obj.capitalize()} eclipse of {month} {int(cols[3])}"
        article = "An" if typ == "annular" else "A"
        add(
            y,
            5,
            subject,
            f"{article} {typ} {obj} eclipse occurs on {int(cols[3])} {month}.",
            url,
        )


def report():
    for k in range(8):
        print(
            k,
            sum(counts[y, k] for y in range(1900, 2026)),
            [(y, counts[y, k]) for y in range(1900, 2026) if counts[y, k] < 3][:9],
        )


import html

for p in sorted(cache.glob("Category_*.html")):
    m = re.fullmatch(r"Category_(\d{4})_(.+)", p.stem)
    if not m:
        continue
    y = int(m[1])
    tag = m[2]
    source = wiki + p.stem.replace("Category_", "Category:")
    content = (
        p.read_text("utf8")
        .partition('id="mw-pages"')[2]
        .partition("<!-- end content -->")[0]
        .split('id="mw-normal-catlinks"')[0]
    )
    names = [
        html.unescape(s)
        for s in re.findall(
            r'<li><a href="/wiki/[^"]+" title="[^"]+">([^<>]+)</a></li>', content
        )
    ]
    for title in sorted(
        names,
        key=lambda t: (
            "local election" in t,
            tag == "singles" and " song)" not in t,
            hashlib.sha256(t.encode()).hexdigest(),
        ),
    ):
        if re.search(
            r"(?i)^(list of|timeline of|portal:|category:)|\b(?:nigger|coon|sex|fuck|bitch|porn|cock|rape|nigga|shit|faggot|cunt|pussy|nazi|negro)\w*\b",
            title,
        ):
            continue
        name = re.sub(r" \([^()]+\)$", "", title)
        if len(name) > 54 or "(" in name or not re.search("[a-zA-Z]{3}", name):
            continue
        if tag.startswith("elections_in_"):
            if not title.startswith(str(y) + " "):
                continue
            name = title[5:]
            if not name.endswith((" election", " elections")) or " by-" in name:
                continue
            add(
                y,
                0,
                name,
                f"The {name} {'take' if name.endswith('s') else 'takes'} place.",
                source,
            )
        elif tag == "ships" and y < 2024:
            if not re.match(
                r"^(HMS|USS|RMS|INS|SS|MV|SMS|HMAS|HMCS|HNLMS|HSwMS|HNoMS|USNS|MS|IJN) [A-Za-z]{3}",
                name,
            ):
                continue
            add(y, 1, name, f"The vessel known as {name} is launched.", source)
        elif tag == "films":
            add(y, 3, name, f"The film “{name}” is released.", source)
        elif tag == "songs":
            add(y, 4, name, f"The song “{name}” is written or first produced.", source)
        elif tag == "singles":
            artist = re.search(r"\(([^()]+) song\)$", title)
            by = (
                " by " + artist[1]
                if artist and not re.search(r"\d{4}", artist[1])
                else ""
            )
            add(y, 4, name, f"“{name}”{by} is released as a single.", source)
        elif tag in ("novels", "American_novels"):
            add(y, 7, name, f"The novel “{name}” is written or published.", source)
if len(output) < 5400:
    raise ValueError("Annual source cache is incomplete")
with (root / (".cache/annual-extended.csv" if expanded else "data/annual.csv")).open("w", encoding="utf8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(output[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(output, key=lambda r: (r["year"], r["category"], r["id"])))
for n in ["tables", "history", "milestones"]:
    for f in json.loads((root / "data" / f"{n}.json").read_text("utf8")):
        if (
            f["difficulty"] < 4
            and str(f["year"]) not in f["event"]
            and (f["year"], key(f["subject"])) not in seen
        ):
            counts[f["year"], f["category"]] += 1
for f in csv.DictReader((root / "data/incidents.csv").open(encoding="utf-8-sig")):
    counts[int(f["year"]), int(f["category"])] += 1
report()
