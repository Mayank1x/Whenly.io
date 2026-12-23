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
        request=key,
    )
    db.add(a)
    db.flush()
    first = db.query(Clue).filter_by(puzzle=p, position=0).one()
    db.add(Reveal(attempt=a.id, clue=first.id, pos=0))
    db.flush()
    return a


def daily(db, u, t):
    d = db.get(Daily, t.date())
    check(
        d and db.get(Puzzle, d.id).verified,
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


def reveal(db, a, k):
    c = db.query(Clue).filter_by(puzzle=a.puzzle, category=k).one()
    if db.query(Reveal).filter_by(attempt=a.id, clue=c.id).first():
        return
    check(not a.finished, "This game has ended.", 409)
    a.extras += 1
    a.score = points(a.extras, a.misses)
    db.add(Reveal(attempt=a.id, clue=c.id, pos=a.extras))


def bounds(db, a):
    target = db.get(Puzzle, a.puzzle).year
    low, high = 1900, a.date.year - 1
    guesses = []
    for g in db.query(Guess).filter_by(attempt=a.id).order_by(Guess.pos):
        if g.year < target:
            low = g.year + 1
        if g.year > target:
            high = g.year - 1
        guesses.append(
            dict(
                year=g.year,
                hint=(
                    "Correct"
                    if g.year == target
                    else "Earlier" if g.year > target else "Later"
                ),
            )
        )
    return target, low, high, guesses


def guess(db, a, y, t):
    target, lo, hi, guesses = bounds(db, a)
    if any(g["year"] == y for g in guesses):
        return
    check(not a.finished, "This game has ended.", 409)
    check(lo <= y <= hi, f"Choose a year from {lo} to {hi}.", 422)
    db.add(Guess(attempt=a.id, year=y, pos=len(guesses)))
    a.misses += int(y != target)
    a.score = points(a.extras, a.misses)
    if y == target or a.misses == 5:
        a.finished = True
        a.duration = max(0, int((t - a.started).total_seconds() * 1000))


def visible(db, a):
    return (
        db.query(Clue)
        .join(Reveal)
        .filter(Reveal.attempt == a.id)
        .order_by(Reveal.pos)
        .all()
    )


def response(db, a, t, opponent=None):
    target, lo, hi, gs = bounds(db, a)
    obj = dict(
        id=a.id,
        mode=a.mode,
        number=(a.date - DateClass(2026, 1, 1)).days + 1,
        date=str(a.date),
        max=a.date.year - 1,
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
