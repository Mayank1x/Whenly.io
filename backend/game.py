from fastapi import HTTPException
from pydantic import BaseModel, Field, ConfigDict
from db import *
from datetime import date as DateClass


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Step(Strict):
    stage: int = Field(1, ge=1, le=3)


class Year(Step):
    year: int = Field(ge=1900, le=9999)


class Category(Step):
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
    ladder: dict | None = None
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
            Attempt.score: text("case when run is null then 0 else score end"),
            Attempt.duration: text(
                "floor(extract(epoch from (((ranked_day + 1)::timestamp at time zone 'UTC') - started)) * 1000)"
            ),
        },
        synchronize_session=False,
    )


def stage(a):
    return a.run["stage"] if a.run else 1


def round_points(a):
    return points(a.extras - a.run["extras"], a.misses - a.run["misses"])


def start(db, u, p, mode, t, key=None, levels=None):
    if levels:
        p = levels[0]["id"]
    a = Attempt(
        user=u.id,
        puzzle=p,
        mode=mode,
        date=t.date(),
        ranked_day=t.date() if mode == "daily" else None,
        started=t,
        last_action=t,
        request=key,
        score=0 if levels else 1000,
        run=(
            dict(levels=levels, stage=1, cleared=[], misses=0, extras=0)
            if levels
            else None
        ),
    )
    db.add(a)
    db.flush()
    first = db.query(Clue).filter_by(puzzle=p)
    if mode.startswith("topic:"):
        first = first.filter_by(category=int(mode.split(":")[1])).one()
    else:
        first = first.filter_by(position=0).one()
    db.add(Reveal(attempt=a.id, clue=first.id, pos=0))
    a._opening = first
    db.flush()
    return a


def daily(db, u, t):
    d = (
        db.query(Daily)
        .join(Puzzle, Daily.id == Puzzle.id)
        .filter(Daily.date == t.date(), Puzzle.verified)
        .first()
    )
    check(
        d,
        "No validated puzzle is scheduled. Please check back soon.",
        503,
    )
    a = db.query(Attempt).filter_by(user=u.id, ranked_day=d.date).first()
    if not a:
        return start(db, u, d.id, "daily", t, levels=d.levels)
    if d.levels and not a.finished and not a.run:
        # Transition an open single-round game without erasing any guesses.
        levels = d.levels
        if a.misses or a.extras:
            original = db.get(Puzzle, a.puzzle)
            if original.year in [x["year"] for x in levels[1:]]:
                return a
            levels = [
                dict(id=a.puzzle, year=original.year, categories=list(range(8)))
            ] + levels[1:]
        else:
            a.puzzle = levels[0]["id"]
            first = db.query(Clue.id).filter_by(puzzle=a.puzzle, position=0).scalar()
            db.add(Reveal(attempt=a.id, clue=first, pos=0))
        a.score = 0
        a.run = dict(levels=levels, stage=1, cleared=[], misses=0, extras=0)
    return a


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


def advance(db, a, expected):
    check(a.run and not a.finished, "No active daily round.", 409)
    if expected < stage(a):
        return
    check(
        expected == stage(a) == len(a.run["cleared"]) < 3,
        "Solve this round first.",
        409,
    )
    level = a.run["levels"][expected]
    a.puzzle = level["id"]
    a.run = dict(a.run, stage=expected + 1, misses=a.misses, extras=a.extras)
    a.last_action = now()
    first = db.query(Clue.id).filter_by(puzzle=a.puzzle, position=0).scalar()
    check(first, "Round unavailable.", 503)
    db.add(Reveal(attempt=a.id, clue=first, pos=0))


def reveal(db, a, k, step=0):
    if a.run:
        check(len(a.run["cleared"]) < stage(a), "Round complete.", 409)
        check(
            k in a.run["levels"][stage(a) - 1]["categories"], "Clue unavailable.", 422
        )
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
    if not a.run:
        a.score = points(a.extras, a.misses)
    db.add(Reveal(attempt=a.id, clue=c.id, pos=a.extras))


def bounds(db, a):
    rows = (
        db.query(Puzzle.year, Guess.year)
        .outerjoin(Guess, (Guess.attempt == a.id) & (Guess.stage == stage(a)))
        .filter(Puzzle.id == a.puzzle)
        .order_by(Guess.pos)
        .all()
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
    check(not a.run or len(a.run["cleared"]) < stage(a), "Round complete.", 409)
    a.last_action = t
    db.add(Guess(attempt=a.id, stage=stage(a), year=y, pos=len(guesses)))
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
    if a.run:
        if y == target:
            earned = round_points(a)
            a.score += earned
            a.run = dict(a.run, cleared=a.run["cleared"] + [earned])
        finished = len(a.run["cleared"]) == 3 or a.misses - a.run["misses"] == 5
    else:
        a.score = points(a.extras, a.misses)
        finished = y == target or a.misses == 5
    if finished:
        a.finished = True
        a.duration = max(0, int((t - a.started).total_seconds() * 1000))

    return target, lo, hi, guesses


def visible(db, a):
    return (
        db.query(Clue)
        .join(Reveal)
        .filter(Reveal.attempt == a.id, *([Clue.puzzle == a.puzzle] if a.run else []))
        .order_by(Reveal.pos)
        .all()
    )


def response(db, a, t, opponent=None, state=None):
    opening = (
        getattr(a, "_opening", None)
        if not a.misses
        and not a.extras
        and not a.finished
        and not state
        and stage(a) == 1
        else None
    )
    if opening:
        del a._opening
        target, lo, hi, gs = (
            None,
            2000 if a.mode.endswith(":recent") else 1900,
            a.date.year,
            [],
        )
    else:
        target, lo, hi, gs = state or bounds(db, a)
    category = topic(a)
    ladder = None
    if a.run:
        ladder = dict(
            stage=stage(a),
            cleared=a.run["cleared"],
            categories=a.run["levels"][stage(a) - 1]["categories"],
            available=round_points(a),
            guesses=a.misses + len(a.run["cleared"]),
            clues=a.extras + stage(a),
        )
    obj = dict(
        id=a.id,
        mode="category" if category is not None else a.mode,
        topic=category,
        recent=a.mode.endswith(":recent") if category is not None else None,
        ladder=ladder,
        number=(a.date - DateClass(2026, 1, 1)).days + 1,
        date=str(a.date),
        max=a.date.year,
        low=lo,
        high=hi,
        score=a.score,
        guesses=gs,
        remaining=max(1, int((day_end(t.date()) - t).total_seconds()) + 1),
        clues=[
            dict(category=c.category, text=c.body)
            for c in ([opening] if opening else visible(db, a))
        ],
        opponent=opponent,
    )
    if a.finished:
        from rankings import result

        return Completed(**obj, result=result(db, a, t, target))
    return Active(**obj)
