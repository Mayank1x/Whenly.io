from fastapi import HTTPException
from pydantic import BaseModel, Field, ConfigDict
from db import *
from datetime import date as DateClass


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Year(Strict):
    year: int = Field(ge=1900, le=9999)


class Category(Strict):
    category: int = Field(ge=0, le=7)
    step: int = Field(0, ge=0, le=7)


class Note(Category):
    note: str = Field(min_length=1, max_length=500, pattern=r"\S")


class Active(BaseModel):
    id: str
    mode: str
    number: int
    date: str
    max: int
    low: int
    high: int
    remaining: int
    clues: list[dict]
    guesses: list[dict]
    score: int
    opponent: int | None = None
    topic: int | None = None
    recent: bool | None = None
    era: str | None = None
    profile: dict | None = None


class Completed(Active):
    result: dict


def check(condition, message="Game not found", code=404):
    if not condition:
        raise HTTPException(code, message)


def points(extras, misses):
    return max(0, 1000 - 60 * extras - 100 * misses) if misses < 5 else 0


def title(score):
    return next(
        name
        for n, name in [
            (950, "Time Lord"),
            (850, "Historian"),
            (750, "Time Traveller"),
            (600, "Investigator"),
            (400, "Explorer"),
            (1, "Survivor"),
            (0, "Lost in Time"),
        ]
        if score >= n
    )


def expire(db, t):
    db.query(Attempt).filter(
        Attempt.ranked_day < t.date(), Attempt.finished == False
    ).update(
        {
            Attempt.finished: True,
            Attempt.score: 0,
            Attempt.duration: text(
                "floor(extract(epoch from (((ranked_day + 1)::timestamp at time zone 'UTC') - started)) * 1000)"
            ),
        },
        synchronize_session=False,
    )


def start(db, u, p, mode, t, key=None):
    a = Attempt(
        user=u.id,
        puzzle=p,
        mode=mode,
        date=t.date(),
        ranked_day=t.date() if mode == "daily" else None,
        started=t,
        last_action=t,
        request=key,
    )
    db.add(a)
    db.flush()
    first = db.query(Clue).filter_by(puzzle=p)
    if mode.startswith("topic:"):
        first = first.filter_by(category=int(mode.split(":")[1])).one()
    else:
        first = first.filter_by(position=0).one()
    db.add(Reveal(attempt=a.id, clue=first.id, pos=0))
    db.flush()
    return a


def daily(db, u, t):
    d = (
        db.query(Daily)
        .join(Puzzle)
        .filter(Daily.date == t.date(), Puzzle.verified)
        .first()
    )
    check(
        d,
        "No validated puzzle is scheduled. Please check back soon.",
        503,
    )
    return db.query(Attempt).filter_by(user=u.id, ranked_day=d.date).first() or start(
        db, u, d.id, "daily", t
    )


def load(db, u, aid, write=False):
    a = db.query(Attempt).filter_by(user=u.id, id=aid).with_for_update().first()
    check(a)
    if write:
        check(
            not a.ranked_day or a.date == now().date(),
            "Daily puzzle closed. Reload to play today.",
            409,
        )
    return a


def topic(a):
    return int(a.mode.split(":")[1]) if a.mode.startswith("topic:") else None


def reveal(db, a, k, step=0):
    category = topic(a)
    if category is not None:
        check(k == category and 1 <= step <= 2, "Choose a clue in this category.", 422)
        if step <= a.extras:
            return
        check(step == a.extras + 1, "Open the next clue first.", 409)
        # A pack consists of three immutable mixed editions of the same year.
        # Take just one matching event from each, even on friend challenges.
        pack = db.get(Puzzle, a.puzzle)
        other = (
            db.query(Clue)
            .join(Puzzle)
            .filter(
                Puzzle.pool == pack.pool,
                Puzzle.verified,
                Puzzle.year == pack.year,
                Puzzle.id != pack.id,
                Clue.category == k,
            )
            .order_by(Clue.id)
            .limit(2)
            .all()
        )
        check(len(other) == 2, "Clue unavailable.", 409)
        c = other[step - 1]
    else:
        c = db.query(Clue).filter_by(puzzle=a.puzzle, category=k).one()
    if db.query(Reveal).filter_by(attempt=a.id, clue=c.id).first():
        return
    check(not a.finished, "This game has ended.", 409)
    a.last_action = now()
    a.extras += 1
    a.score = points(a.extras, a.misses)
    db.add(Reveal(attempt=a.id, clue=c.id, pos=a.extras))


def bounds(db, a):
    rows = (
        db.query(Puzzle.year, Guess.year)
        .outerjoin(Guess, Guess.attempt == a.id)
        .filter(Puzzle.id == a.puzzle)
        .order_by(Guess.pos).all()
    )
    target = rows[0][0]
    low, high = (2000 if a.mode.endswith(":recent") else 1900), a.date.year
    guesses = []
    for _, year in rows:
        if year is None:
            continue
        if year < target:
            low = year + 1
        if year > target:
            high = year - 1
        guesses.append(
            dict(
                year=year,
                hint=(
                    "Correct"
                    if year == target
                    else "Earlier" if year > target else "Later"
                ),
            )
        )
    return target, low, high, guesses


def guess(db, a, y, t):
    target, lo, hi, guesses = bounds(db, a)
    if any(g["year"] == y for g in guesses):
        return target, lo, hi, guesses
    check(not a.finished, "This game has ended.", 409)
    check(lo <= y <= hi, f"Choose a year from {lo} to {hi}.", 422)
    a.last_action = t
    db.add(Guess(attempt=a.id, year=y, pos=len(guesses)))
    guesses.append(
        dict(
            year=y,
            hint="Correct" if y == target else "Earlier" if y > target else "Later",
        )
    )
    if y < target:
        lo = y + 1
    if y > target:
        hi = y - 1
    a.misses += int(y != target)
    a.score = points(a.extras, a.misses)
    if y == target or a.misses == 5:
        a.finished = True
        a.duration = max(0, int((t - a.started).total_seconds() * 1000))

    return target, lo, hi, guesses


def visible(db, a):
    return (
        db.query(Clue)
        .join(Reveal)
        .filter(Reveal.attempt == a.id)
        .order_by(Reveal.pos)
        .all()
    )


def response(db, a, t, opponent=None, state=None):
    target, lo, hi, gs = state or bounds(db, a)
    category = topic(a)
    era = None
    if a.misses and not a.finished:
        # Help after the first miss, preserving the original valid input bounds.
        span = 20 if a.misses == 1 else 10
        begin = target // span * span
        if begin + span - 1 > a.date.year:
            begin = max(1900, a.date.year - span + 1)
        left, right = max(lo, begin), min(hi, begin + span - 1)
        if left < right:
            era = f"{left}–{right}"
    obj = dict(
        id=a.id,
        mode="category" if category is not None else a.mode,
        topic=category,
        recent=a.mode.endswith(":recent") if category is not None else None,
        era=era,
        number=(a.date - DateClass(2026, 1, 1)).days + 1,
        date=str(a.date),
        max=a.date.year,
        low=lo,
        high=hi,
        score=a.score,
        guesses=gs,
        remaining=max(1, int((day_end(t.date()) - t).total_seconds()) + 1),
        clues=[dict(category=c.category, text=c.body) for c in visible(db, a)],
        opponent=opponent,
    )
    if a.finished:
        from rankings import result

        return Completed(**obj, result=result(db, a, t, target))
    return Active(**obj)
