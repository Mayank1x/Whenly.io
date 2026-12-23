"""Offline one-time extraction from reference tables. Requires beautifulsoup4."""

from bs4 import BeautifulSoup
from pathlib import Path
import re, json

facts = []


def add(k, topic, year, name, phrase, region="International"):
    name = re.sub(r"\s+", " ", name.split(" (")[0]).strip(" *†‡◊§#")
    if (
        not name
        or len(name) > 55
        or "award" in name.lower()
        or re.search(r"\d{4}", name)
    ):
        return
    event = phrase.replace("@", name)
    facts.append(
        dict(
            id=f"{topic}-{year}-{len(facts)}",
            category=k,
            year=year,
            subject=name,
            event=event,
            pre=event + " is still to come.",
            post=event + " has already happened.",
            exact=event + " takes place this year.",
            source="https://en.wikipedia.org/wiki/" + f.stem,
            verified=True,
            notes="Reference table year and named entry. " + topic,
            region=region,
            difficulty=2,
        )
    )


for f in sorted(Path(".cache").glob("*.html")):
    tables = BeautifulSoup(f.read_bytes(), "html.parser").select("table.wikitable")
    for j, t in enumerate(tables):
        for row in t.select("tr")[1:]:
            c = [
                re.sub(r"\[.*?\]", "", " ".join(x.stripped_strings)).strip()
                for x in row.select("th,td")
            ]
            if len(c) < 3:
                continue
            if (
                "presidents_of_India" in f.stem
                and re.fullmatch(r"\d+ \w+ \d{4}", c[2])
                and len(c) > 6
                and "acting" not in c[1].lower()
            ):
                add(
                    0,
                    "India",
                    int(c[2][-4:]),
                    c[1],
                    "The start of @’s presidency in India",
                    "India",
                )
            if (
                "United_Nations" in f.stem
                and re.fullmatch(r"\d+ \w+ \d{4}", c[1])
                and int(c[1][-4:]) > 1945
                and c[0].isalpha()
            ):
                add(
                    0,
                    "UN",
                    int(c[1][-4:]),
                    c[0],
                    "The admission of @ to the United Nations",
                    c[0],
                )
            m = re.fullmatch(r"(19\d\d|20[01]\d|202[0-5])( \(\d+\w+\))?", c[0])
            if not m:
                continue
            y = int(m[1])
            if "Academy" in f.stem and 3 <= j <= 11 and y != 2020:
                add(
                    3,
                    "Cinema",
                    y,
                    c[1],
                    "The release year credited to Best Picture winner “@”",
                )
            if "Wimbledon" in f.stem and j in [1, 2] and len(c) > 4:
                add(
                    2,
                    "Tennis",
                    y,
                    c[2],
                    f'The Wimbledon men’s singles victory of @ over {c[4].split(" (")[0]}',
                    "UK",
                )
            if "FIFA" in f.stem and j == 1 and y != 1950:
                add(
                    2,
                    "Football",
                    y,
                    c[1],
                    f"The men’s football World Cup win by @ against {c[3]}",
                )
            if j:
                continue
            if "Miss_Universe" in f.stem and y not in [2002, 2020, 2022, 2021]:
                add(7, "Pageant", y, c[2], "The crowning of @ as Miss Universe", c[1])
            if "Literature" in f.stem and y != 2018:
                add(7, "Literature", y, c[2], "The Nobel Prize in Literature for @")
            if "Physics" in f.stem:
                add(5, "Physics", y, c[2], "The physics Nobel for @")
            if "Economic" in f.stem:
                add(6, "Economics", y, c[2], "The Economic Sciences prize for @")
            if "Turing" in f.stem:
                add(1, "Computing", y, c[2], "The award year of @’s Turing Award")
            if "Eurovision" in f.stem and y != 1969 and c[2].startswith('"'):
                add(
                    4,
                    "Song",
                    y,
                    c[2].strip('" '),
                    "The Eurovision victory of “@”",
                    c[1],
                )
for topic in sorted({x["notes"] for x in facts}):
    print(
        topic.split()[-1],
        ",".join(
            str(x["year"])[-2:] + x["subject"] for x in facts if x["notes"] == topic
        ),
    )
Path("data/tables.json").write_text(
    json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf8"
)
