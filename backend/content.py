import csv, json, random, re
from datetime import date
from pydantic import BaseModel, Field, ConfigDict, HttpUrl, model_validator
from db import *
from sqlalchemy import select


class Record(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, str_min_length=1
    )
    id: str
    category: int = Field(ge=0, le=7)
    subject: str
    event: str
    year: int = Field(ge=1800, le=2200)
    precision: str = "year"
    start: int | None = None
    end: int | None = None
    pre: str | None = None
    post: str | None = None
    exact: str | None = None
    difficulty: int = Field(default=2, ge=1, le=5)
    source: HttpUrl
    verified: bool = False
    notes: str
    region: str

    @model_validator(mode="after")
    def dates(self):
        if self.start is not None and not self.post:
            raise ValueError("Active periods require year-end wording")
        if (self.start or self.year) > (self.end or 2200) or (
            self.end and not self.start
        ):
            raise ValueError("Invalid date range")
        return self


def read(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = json.load(f) if str(path).endswith(".json") else list(csv.DictReader(f))
    seen = set()
    for raw in rows:
        r = Record(**{k: v for k, v in raw.items() if v != ""})
        if r.id in seen:
            raise ValueError("Duplicate fact " + r.id)
        seen.add(r.id)
        yield r.model_dump(mode="json")


def ingest(db, path):
    records = list(read(path))
    known = {
        f.id: f
        for f in db.query(Fact).filter(Fact.id.in_([obj["id"] for obj in records]))
    }
    for obj in records:
        old = known.get(obj["id"])
        if old and any(getattr(old, k) != v for k, v in obj.items()):
            if (
                db.query(Clue)
                .filter((Clue.first == old.id) | (Clue.second == old.id))
                .first()
            ):
                raise ValueError("Version in-use facts with a new ID: " + old.id)
        if old:
            db.merge(Fact(**obj))
        else:
            db.add(Fact(**obj))
    db.flush()


# Explicit, strict offsets keep the reference year out of the answer set.
WINDOWS = {
    "after10": (1, 10),
    "before10": (-10, -1),
    "after6": (1, 6),
    "before6": (-6, -1),
}


def candidates(kind, a, b, years):
    if kind in WINDOWS:
        low, high = WINDOWS[kind]
        return {year for year in years if low <= year - a.year <= high}
    if kind == "active":
        return {y for y in years if a.start and a.start <= y <= (a.end or 9999)}
    if kind == "between":
        return {y for y in years if a.year <= y < b.year}
    if kind in ("exact", "incident"):
        return {a.year} & years
    if kind == "post":
        return {y for y in years if a.year <= y}
    if kind == "pre":
        return {y for y in years if y < a.year}
    return set()


def render(kind, a, b):
    if kind == "incident":
        return incident_text(a)
    if kind in WINDOWS:
        lo, hi = WINDOWS[kind]
        direction = "later" if lo > 0 else "earlier"
        return f"{a.year} — {a.event.rstrip('.')}. Think 1 to {max(abs(lo),abs(hi))} years {direction}."
    if kind == "between":
        return a.post + " " + b.pre
    return a.post if kind == "active" else getattr(a, kind)


def validate(p, clues, facts, maximum, *, archive=False):
    years = set(range(1900, maximum + 1))
    left = years.copy()
    errors = []
    seen = set()
    counts = []
    difficulty = []
    categories = [c.category for c in clues]
    if p.pool == "level":
        if (
            not 4 <= len(categories) <= 8
            or len(set(categories)) != len(categories)
            or not set(categories) <= set(range(8))
        ):
            errors.append("Invalid level categories")
    elif sorted(categories) != list(range(8)):
        errors.append("Invalid categories")
    if [c.position for c in clues] != list(range(len(clues))):
        errors.append("Invalid reveal order")
    for c in clues:
        a = facts.get(c.first)
        b = facts.get(c.second)
        if not a or (c.predicate == "between" and not b):
            errors.append("Missing fact")
            continue
        if not archive and (
            c.predicate != "incident" or c.second is not None or a.year != p.year
        ):
            errors.append("Expected one event from the puzzle year")
        for f in [a, b] if b else [a]:
            if f.id in seen:
                errors.append("Duplicate " + f.id)
            seen.add(f.id)
            if not f.verified or not f.source:
                errors.append("Unverified or missing source " + f.id)
            if f.category != c.category:
                errors.append("Category mismatch")
            if f.start and f.end and f.start > f.end:
                errors.append("Invalid range")
            if f.year > maximum:
                errors.append("Future event")
            difficulty.append(f.difficulty)
        try:
            if (
                not c.body
                or str(p.year) in c.body
                or c.body != render(c.predicate, a, b)
            ):
                errors.append("Invalid text")
        except (AttributeError, TypeError):
            errors.append("Missing wording")
        left &= candidates(c.predicate, a, b, years)
        if p.year not in left:
            errors.append("Contradiction")
        counts.append(len(left))
    if archive and counts and counts[0] < 2 and clues[0].predicate != "incident":
        errors.append("Opening giveaway")
    if left != {p.year}:
        errors.append("Not uniquely solvable")
    return dict(
        counts=counts,
        errors=errors,
        unique=left == {p.year},
        difficulty=round(sum(difficulty) / max(1, len(difficulty)), 1),
    )


def incident_text(f):
    # Older table records are noun phrases. Turn them into standalone events.
    kind = f.id.split("-")[0]
    templates = {
        "Cinema": "The film {0} is released",
        "Computing": "{0} receives the Turing Award",
        "Economics": "{0} wins the prize in Economic Sciences",
        "Literature": "{0} wins the Nobel Prize in Literature",
        "Physics": "{0} wins the Nobel Prize in Physics",
        "India": "{0} becomes president of India",
        "UN": "{0} joins the United Nations",
        "Pageant": "{0} is crowned Miss Universe",
        "Song": "{0} wins the Eurovision Song Contest",
    }
    if kind == "Laureate" and f.category == 0:
        return f.subject + " wins the Nobel Peace Prize."
    if kind in templates:
        return templates[kind].format(f.subject) + "."
    if kind == "Football":
        return f.subject + " wins the men's football World Cup."
    if kind == "Tennis":
        return f.subject + " wins the Wimbledon men's singles title."
    return f.event.rstrip(".") + "."


def event_key(f):
    subject = f.subject.casefold()
    if f.id.startswith("Football-") or "football world cup" in f.event.casefold():
        subject = "men's football world cup"
    if f.category == 2 and "summer olympics" in f.event.casefold():
        subject = "summer olympics"
    return (f.year, f.category, re.sub(r"[^\w]", "", subject))


def generate(facts, y, key, maximum, pool, last_used=None):
    if not 1900 <= y <= maximum:
        return
    rng = random.Random(SEED + key)
    groups = [[] for _ in range(8)]
    for f in facts.values():
        if f.year != y or not f.verified or not f.source:
            continue
        # Use sourced Peace Prize recipients only when no easier world event exists.
        if f.difficulty >= 4 and not (f.category == 0 and f.id.startswith("Laureate-")):
            continue
        if str(y) not in incident_text(f):
            groups[f.category].append(f)
    if not all(groups):
        return
    last_used = last_used or {}

    def priority(f):
        return (
            last_used.get(event_key(f), -1),
            f.difficulty,
            (
                0
                if f.id.startswith(("Focus-", "Story-", "Landmark-"))
                else (
                    1
                    if f.id.startswith(
                        (
                            "Screen-",
                            "Charts-",
                            "Extra-",
                            "Library-",
                            "Cricket-",
                            "Olympics-",
                            "IPL-",
                            "Film-",
                            "F1-",
                            "UEFA-",
                        )
                    )
                    else 2
                )
            ),
            len(incident_text(f)) // 48,
        )

    for group in groups:
        rng.shuffle(group)
        group.sort(key=priority)
    selected = [group[0] for group in groups]
    rng.shuffle(selected)
    selected.sort(key=lambda f: f.difficulty)
    # Save easy subjects for later editions of the year. When two categories
    # have easy clues, spend the one with more easy alternatives first.
    unused = [
        {
            event_key(f)
            for f in group
            if f.difficulty == 1 and event_key(f) not in last_used
        }
        for group in groups
    ]
    remaining = max(0, 2 - sum(k[0] == y for k in last_used) // 8)
    budget = max(1, sum(map(len, unused)) - remaining)
    selected.sort(key=lambda f: (f.difficulty, -len(unused[f.category])))
    for i, f in enumerate(selected):
        if f.difficulty != 1:
            continue
        if budget:
            budget -= 1
            continue
        alternative = next(
            (
                x
                for x in groups[f.category]
                if x.difficulty > 1
                and event_key(x) not in last_used
                and event_key(x) not in unused[f.category]
            ),
            None,
        )
        if alternative:
            selected[i] = alternative
    selected.sort(key=lambda f: f.difficulty)
    p = Puzzle(id=uid(), year=y, pool=pool, verified=True)
    clues = [
        Clue(
            puzzle=p.id,
            category=f.category,
            position=i,
            predicate="incident",
            first=f.id,
            second=None,
            body=incident_text(f),
        )
        for i, f in enumerate(selected)
    ]
    if not validate(p, clues, facts, maximum)["errors"]:
        return p, clues


def persist(db, item):
    p, cs = item
    db.add(p)
    db.flush()
    db.add_all(cs)
    db.flush()
    return p


def catalog(db):
    return {x.id: x for x in db.query(Fact).filter_by(verified=True).order_by(Fact.id)}


def inspect_puzzle(db, p, facts, maximum, *, archive=False):
    return validate(
        p,
        db.query(Clue).filter_by(puzzle=p.id).order_by(Clue.position).all(),
        facts,
        maximum,
        archive=archive,
    )


def refresh_unpublished(db, *, include_today=False):
    """Rebuild legacy pools and future dates. Keep existing links and attempts."""
    db.execute(text("select pg_advisory_xact_lock(871004)"))
    today = now().date()
    facts = catalog(db)
    changed = 0
    horizon = 35
    legacy = (
        db.query(Puzzle)
        .join(Clue)
        .filter(Clue.predicate != "incident")
        .distinct()
        .all()
    )
    for old in legacy:
        d = db.query(Daily).filter_by(id=old.id).first()
        if d and d.date == today and include_today:
            item = generate(facts, old.year, str(today), today.year, "daily")
            if not item:
                raise ValueError("Insufficient events for today's puzzle")
            by_category = {c.category: c for c in item[1]}
            existing = (
                db.query(Clue).filter_by(puzzle=old.id).order_by(Clue.position).all()
            )
            for c in existing:
                new = by_category[c.category]
                c.predicate, c.first, c.second, c.body = (
                    new.predicate,
                    new.first,
                    None,
                    new.body,
                )
            if validate(old, existing, facts, today.year)["errors"]:
                raise ValueError("Invalid daily conversion")
        elif d and d.date > today:
            horizon = max(horizon, (d.date - today).days + 1)
            db.delete(d)
            old.pool = "retired"
        elif not d and old.pool in ("practice", "reserve"):
            old.pool = "retired"
        else:
            continue
        changed += 1
    db.flush()
    schedule(db, horizon)
    return changed


def practice_editions(
    db, year, originals, force=False, alternate=False, spotlight=False
):
    """Cache an easier set only for a requested year with a hard opener.

    The original puzzles remain playable through their attempt and challenge IDs.
    """
    hard = force or (
        db.query(Clue.id)
        .join(Fact, Fact.id == Clue.first)
        .filter(Clue.puzzle.in_(originals), Clue.position == 0, Fact.difficulty > 1)
        .first()
    )
    if not hard:
        return originals
    pool = ("library" if alternate else "collection") if force else "intro"
    if spotlight:
        pool = "spotlight"
    if force:
        ready = [
            p.id
            for p in db.query(Puzzle.id).filter_by(pool=pool, year=year, verified=True)
        ]
        if len(ready) == 3:
            return ready
    db.execute(text("select pg_advisory_xact_lock(871005, :year)"), {"year": year})
    existing = [
        p.id for p in db.query(Puzzle).filter_by(year=year, pool=pool, verified=True)
    ]
    if len(existing) == 3:
        return existing
    facts = {
        f.id: f
        for f in db.query(Fact).filter_by(year=year, verified=True).order_by(Fact.id)
    }
    planned = []
    used = {}
    if alternate:
        # Keep first-time rounds accessible. Replays favor previously unused
        # events within each difficulty level, preserving immutable old packs.
        prior = set(
            db.scalars(
                select(Clue.first)
                .join(Puzzle)
                .filter(Puzzle.pool == "collection", Puzzle.year == year)
            )
        )
        previous = [facts[k] for k in prior if k in facts]
        facts = {k: v for k, v in facts.items() if k not in prior}
        for f in sorted(previous, key=lambda f: (f.difficulty, f.id)):
            if (
                len(
                    {
                        event_key(x)
                        for x in facts.values()
                        if x.category == f.category
                        and x.difficulty < 4
                        and str(year) not in incident_text(x)
                    }
                )
                < 3
            ):
                facts[f.id] = f

    for index in range(3):
        item = generate(facts, year, f"practice{year}-{index}", year, pool, used)
        if not item or (not force and facts[item[1][0].first].difficulty != 1):
            return originals
        for clue in item[1]:
            key = event_key(facts[clue.first])
            if key in used:
                return originals
            used[key] = index
        planned.append(item)
    return [persist(db, item).id for item in planned]


def schedule(db, days=35):
    db.execute(text("select pg_advisory_xact_lock(871004)"))
    facts = catalog(db)
    today = now().date()
    maximum = today.year
    by_year = {}
    for f in facts.values():
        by_year.setdefault(f.year, {})[f.id] = f
    # Every playable year has three shareable practice editions.
    practice = {}
    for y, pid, fid in (
        db.query(Puzzle.year, Puzzle.id, Clue.first)
        .join(Clue, Clue.puzzle == Puzzle.id)
        .filter(Puzzle.pool == "practice")
    ):
        practice.setdefault(y, {}).setdefault(pid, []).append(fid)
    for y in range(1900, maximum + 1):
        editions = practice.get(y, {})
        used = {
            event_key(facts[fid]): 0
            for ids in editions.values()
            for fid in ids
            if fid in facts
        }
        for i in range(len(editions), 3):
            item = generate(
                by_year.get(y, {}), y, f"practice{y}-{i}", maximum, "practice", used
            )
            if not item or any(event_key(facts[c.first]) in used for c in item[1]):
                break
            persist(db, item)
            for c in item[1]:
                used[event_key(facts[c.first])] = i + 1
    reserve = {p.year for p in db.query(Puzzle).filter_by(pool="reserve")}
    years = list(range(1900, maximum + 1))
    random.Random(SEED + "reserve").shuffle(years)
    for y in years:
        if len(reserve) >= 8:
            break
        if y not in reserve:
            item = generate(
                by_year.get(y, {}), y, "reserve" + str(y), maximum, "reserve"
            )
            if item:
                persist(db, item)
                reserve.add(y)
    # Include published and already scheduled rounds, even when filling a gap.
    last_used = {}
    for day, fid in (
        db.query(Daily.date, Clue.first)
        .join(Clue, Clue.puzzle == Daily.id)
        .filter(Clue.predicate == "incident")
        .order_by(Daily.date)
    ):
        if fid in facts:
            last_used[event_key(facts[fid])] = day.toordinal()
    recent = [
        r[0]
        for r in db.query(Puzzle.year)
        .join(Daily, Daily.id == Puzzle.id)
        .filter(Daily.date < today)
        .order_by(Daily.date.desc())
        .limit(30)
    ][::-1]
    for i in range(days):
        d = today + timedelta(days=i)
        existing = db.get(Daily, d)
        if existing:
            recent.append(db.get(Puzzle, existing.id).year)
            continue
        years = list(range(1900, d.year + 1))
        rng = random.Random(SEED + str(d))
        rng.shuffle(years)
        years.sort(key=lambda y: y in recent[-30:])
        for y in years:
            try:
                item = generate(
                    by_year.get(y, {}), y, str(d), d.year, "daily", last_used
                )
            except (TypeError, ValueError, AttributeError):
                import logging

                logging.exception("Invalid content for schedule")
                item = None
                continue
            if item:
                p = persist(db, item)
                for c in item[1]:
                    last_used[event_key(facts[c.first])] = d.toordinal()
                break
        else:
            p = next(
                (
                    x
                    for x in db.query(Puzzle).filter_by(pool="reserve")
                    if not inspect_puzzle(db, x, facts, d.year)["errors"]
                ),
                None,
            )
            if not p:
                raise RuntimeError("No valid reserve")
            p.pool = "daily"
        db.add(Daily(date=d, id=p.id))
        recent.append(p.year)

    db.flush()
    schedule_levels(db, facts, today, days)


def daily_quality(f):
    """Lower is easier. Leave ambiguous events and specialist catalogs out."""
    kind = f.id.split("-")[0]
    body = incident_text(f)
    if (
        not f.verified
        or not f.source
        or len(body) > 118
        or f.difficulty > 2
        or re.search(
            r"\b(?:19|20)\d\d\b|ship is|eclipse|UNESCO|written or|vessel|\[", body, re.I
        )
    ):
        return None
    if kind == "Landmark":
        return 0
    if kind in ("Screen", "Charts"):
        return 0 if f.difficulty == 1 else (1 if kind == "Screen" else 2)
    if kind in ("Match", "Flight"):
        return 2
    if kind in ("Focus", "Story", "Cricket", "Olympics", "SwitchTwo", "T20India"):
        return 0
    if kind in ("Extra", "Library") and f.category == 4:
        return 2 if f.difficulty == 1 else None
    if kind in ("Tennis", "Football", "F1", "IPL", "WomensCup", "UN") or (
        kind == "Extra" and f.category == 2
    ):
        return None
    if kind == "Library" and f.category != 2:
        return None
    if kind in (
        "Annual",
        "Heritage",
        "Laureate",
        "Shuttle",
        "Orbit",
        "Literature",
        "Economics",
        "Computing",
        "Pageant",
        "Physics",
        "Billboard",
        "Cinema",
        "Song",
    ):
        return None
    if kind == "Release" and f.category == 3 and f.difficulty > 1:
        return None
    if kind == "Release" and f.category == 7:
        return 2 if "Generation" not in body else None
    return 1 if f.difficulty == 1 else 2


def prominence(f):
    """Smaller values favor recognizable milestones over specialist records."""
    if f.id.startswith(("Landmark-", "Story-", "Focus-", "Olympics-", "Cricket-")):
        return 0
    if f.id.startswith(("Flight-", "Library-", "Match-", "Extra-")):
        return 2
    return 1


def schedule_levels(db, facts, today, days=35):
    from collections import defaultdict

    # Exclude ambiguous remakes and repeated identical event descriptions.
    years_by_text = defaultdict(set)
    for fact in facts.values():
        if fact.category == 3:
            years_by_text[fact.subject.casefold()].add(fact.year)
        years_by_text[incident_text(fact)].add(fact.year)
    groups = defaultdict(lambda: defaultdict(list))
    for f in facts.values():
        if not 1975 <= f.year <= today.year:
            continue
        if len(years_by_text[incident_text(f)]) > 1:
            continue
        if f.category == 3 and len(years_by_text[f.subject.casefold()]) > 1:
            continue
        rating = daily_quality(f)
        if rating is not None:
            groups[f.year][f.category].append((rating, f))
    # Openers have their own history. A popular hint should not be
    # disqualified as a future opener just because it was available to reveal.
    recent = []
    used = {}
    opened = {}
    for d in (
        db.query(Daily)
        .filter(
            Daily.date >= today - timedelta(days=365),
            Daily.date < today + timedelta(days=days),
        )
        .order_by(Daily.date)
    ):
        if d.levels:
            for level in d.levels:
                recent.append(level["year"])
                opened[level["facts"][0]] = d.date.toordinal()
                for fid in level["facts"]:
                    used[fid] = d.date.toordinal()
            continue
        if d.date < today:
            continue
        rng = random.Random(SEED + "ladder:" + str(d.date))
        levels = []
        for stage, floor in enumerate([2000, 1985, 1975]):
            eligible = [
                y
                for y, topics in groups.items()
                if y >= floor
                and len(topics) >= 4
                and y not in [x["year"] for x in levels]
                and any(r == stage for choices in topics.values() for r, f in choices)
            ]
            if not eligible:
                raise ValueError(
                    "Insufficient curated years for stage " + str(stage + 1)
                )
            years = (
                [y for y in eligible if y not in recent[-12:]]
                or [y for y in eligible if y not in recent[-6:]]
                or eligible
            )
            today_number = d.date.toordinal()

            def opener_order(f):
                # Prefer unused openers, then the oldest repeat. Suppress a
                # clue used recently as an optional hint when possible.
                return (
                    opened.get(f.id, 0),
                    int(today_number - used.get(f.id, 0) <= 7),
                    prominence(f),
                    rng.random(),
                )

            # One candidate per year prevents large chart/film years from
            # dominating just because they have more source records.
            candidates = []
            for y in years:
                option = min(
                    (
                        f
                        for choices in groups[y].values()
                        for r, f in choices
                        if r == stage
                    ),
                    key=opener_order,
                )
                candidates.append(option)
            anchor = min(candidates, key=opener_order)
            y = anchor.year
            opened[anchor.id] = today_number
            recent.append(y)
            chosen = [anchor]
            for category, choices in groups[y].items():
                if category != anchor.category:
                    chosen.append(
                        min(
                            choices,
                            key=lambda pair: (
                                int(today_number - used.get(pair[1].id, 0) <= 14),
                                pair[0],
                                prominence(pair[1]),
                                used.get(pair[1].id, 0),
                                rng.random(),
                            ),
                        )[1]
                    )
            p = Puzzle(id=uid(), year=y, pool="level", verified=True)
            cs = [
                Clue(
                    puzzle=p.id,
                    category=f.category,
                    position=i,
                    predicate="incident",
                    first=f.id,
                    body=incident_text(f),
                )
                for i, f in enumerate(chosen)
            ]
            errors = validate(p, cs, facts, d.date.year)["errors"]
            if errors:
                raise ValueError(errors)
            db.add(p)
            levels.append(
                dict(
                    id=p.id,
                    year=y,
                    categories=[f.category for f in chosen],
                    facts=[f.id for f in chosen],
                )
            )
            for f in chosen:
                used[f.id] = d.date.toordinal()
            # Flush parent before inserting children, including on a new schedule.
            db.flush()
            db.add_all(cs)
        d.levels = levels
    db.flush()
