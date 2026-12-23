import csv, json, random, re
from datetime import date
from pydantic import BaseModel, Field, ConfigDict, HttpUrl, model_validator
from db import *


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


def candidates(kind, a, b, years):
    if kind == "active":
        return {y for y in years if a.start and a.start <= y <= (a.end or 9999)}
    if kind == "between":
        return {y for y in years if a.year <= y < b.year}
    if kind == "exact":
        return {a.year} & years
    if kind == "post":
        return {y for y in years if a.year <= y}
    if kind == "pre":
        return {y for y in years if y < a.year}
    return set()


def render(kind, a, b):
    if kind == "between":
        return a.post + " " + b.pre
    return a.post if kind == "active" else getattr(a, kind)


def validate(p, clues, facts, maximum):
    years = set(range(1900, maximum + 1))
    left = years.copy()
    errors = []
    seen = set()
    counts = []
    difficulty = []
    if sorted(c.category for c in clues) != list(range(8)):
        errors.append("Invalid categories")
    if [c.position for c in clues] != list(range(8)):
        errors.append("Invalid reveal order")
    for c in clues:
        a = facts.get(c.first)
        b = facts.get(c.second)
        if not a or (c.predicate == "between" and not b):
            errors.append("Missing fact")
            continue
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
    if not counts or counts[0] < 2:
        errors.append("Opening giveaway")
    if left != {p.year}:
        errors.append("Not uniquely solvable")
    return dict(
        counts=counts,
        errors=errors,
        unique=left == {p.year},
        difficulty=round(sum(difficulty) / max(1, len(difficulty)), 1),
    )


def generate(facts, y, key, maximum, pool):
    rng = random.Random(SEED + key)
    p = Puzzle(id=uid(), year=y, pool=pool, verified=True)
    choices = {}
    facts = {key: f for key, f in facts.items() if f.year <= maximum}
    for k in range(8):
        group = [f for f in facts.values() if f.category == k and str(y) not in f.event]
        exact = [f for f in group if f.year == y and f.exact]
        earlier = [f for f in group if f.year <= y and f.post and not f.start]
        later = [f for f in group if f.year > y and f.pre and not f.start]
        active = [
            f
            for f in group
            if f.start and f.post and f.start <= y <= (f.end or maximum)
        ]
        pairs = [
            (a, b)
            for a in group
            for b in group
            if not a.start
            and not b.start
            and a.post
            and b.pre
            and a.difficulty == b.difficulty == 1
            and a.year <= y < b.year
            and 4 <= b.year - a.year <= 18
        ]
        if pairs:
            a, b = rng.choice(pairs)
            choices[k] = ("between", a, b)
        elif active:
            choices[k] = ("active", rng.choice(active), None)
        elif earlier and later:
            pairs = [
                (a, b)
                for a in earlier
                for b in later
                if 4 <= b.year - a.year <= 13 and a.subject != b.subject
            ]
            if pairs:
                a, b = rng.choice(pairs)
                choices[k] = ("between", a, b)
            else:
                choices[k] = ("post", max(earlier, key=lambda f: f.year), None)
        elif earlier:
            choices[k] = ("post", max(earlier, key=lambda f: f.year), None)
        elif later:
            choices[k] = ("pre", min(later, key=lambda f: f.year), None)
        elif exact:
            choices[k] = ("exact", rng.choice(exact), None)
        else:
            return

    def span(k):
        return len(candidates(*choices[k], set(range(1900, maximum + 1))))

    opening = [k for k in (1, 3, 2, 0, 4, 7, 5, 6) if 3 <= span(k) <= 24]
    if not opening:
        return
    easy = [k for k in opening if choices[k][1].difficulty == 1]
    free = rng.choice(easy or opening[:3])
    anchors = [
        f
        for f in facts.values()
        if f.category != free and f.year == y and f.exact and str(y) not in f.exact
    ]
    if not anchors:
        return
    anchor = rng.choice(anchors)
    choices[anchor.category] = ("exact", anchor, None)
    keys = [k for k in choices if k not in (free, anchor.category)]
    rng.shuffle(keys)
    clues = []
    for i, k in enumerate([free] + keys + [anchor.category]):
        kind, a, b = choices[k]
        clues.append(
            Clue(
                puzzle=p.id,
                category=k,
                position=i,
                predicate=kind,
                first=a.id,
                second=b.id if b else None,
                body=render(kind, a, b),
            )
        )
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


def inspect_puzzle(db, p, facts, maximum):
    return validate(
        p,
        db.query(Clue).filter_by(puzzle=p.id).order_by(Clue.position).all(),
        facts,
        maximum,
    )


def schedule(db, days=35):
    db.execute(text("select pg_advisory_xact_lock(871004)"))
    facts = catalog(db)
    today = now().date()
    maximum = today.year - 1
    for pool, size in [("reserve", 8), ("practice", 110)]:
        existing = {p.year for p in db.query(Puzzle).filter_by(pool=pool)}
        years = list(range(1900, maximum + 1))
        random.Random(SEED + pool).shuffle(years)
        for y in years:
            if len(existing) >= size:
                break
            if y in existing:
                continue
            item = generate(facts, y, pool + str(y), maximum, pool)
            if item:
                persist(db, item)
                existing.add(y)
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
        years = list(range(1900, d.year))
        rng = random.Random(SEED + str(d))
        rng.shuffle(years)
        years.sort(key=lambda y: y in recent[-30:])
        for y in years:
            try:
                item = generate(facts, y, str(d), d.year - 1, "daily")
            except (TypeError, ValueError, AttributeError):
                import logging

                logging.exception("Invalid content for schedule")
                item = None
                continue
            if item:
                p = persist(db, item)
                break
        else:
            p = next(
                (
                    x
                    for x in db.query(Puzzle).filter_by(pool="reserve")
                    if not inspect_puzzle(db, x, facts, d.year - 1)["errors"]
                ),
                None,
            )
            if not p:
                raise RuntimeError("No valid reserve")
            p.pool = "daily"
        db.add(Daily(date=d, id=p.id))
        recent.append(p.year)
