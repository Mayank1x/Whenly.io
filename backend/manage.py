import argparse
from collections import Counter
from content import *
from game import expire
from sqlalchemy import func

parser = argparse.ArgumentParser()
parser.add_argument(
    "action",
    choices="init import validate coverage preview schedule reports review replace retire".split(),
)
parser.add_argument("value", nargs="?")
args = parser.parse_args()
with DB.begin() as db:
    action = args.action
    if action == "init":
        for title in ["First win", "Perfect score", "Seven days"]:
            db.merge(Achievement(id=title, title=title))
        for name in ["tables", "milestones"]:
            ingest(db, ROOT / "data" / (name + ".json"))
    if action == "import":
        ingest(db, args.value)
    if action == "retire":
        f = db.get(Fact, args.value)
        if not f:
            raise ValueError("Unknown fact")
        db.execute(text("select pg_advisory_xact_lock(871004)"))
        affected = (
            db.query(Puzzle)
            .join(Clue)
            .filter((Clue.first == f.id) | (Clue.second == f.id))
            .all()
        )
        for p in affected:
            d = db.query(Daily).filter_by(id=p.id).first()
            if d and d.date == now().date():
                raise ValueError("Published today. Wait for UTC close.")
            if d and d.date > now().date():
                db.delete(d)
            p.pool = "retired"
        f.verified = False
        db.flush()
        schedule(db)
    if action == "replace":
        db.execute(text("select pg_advisory_xact_lock(871004)"))
        d = date.fromisoformat(args.value)
        if d <= now().date():
            raise ValueError("Only future puzzles may be replaced")
        old = db.get(Daily, d)
        p = db.query(Puzzle).filter_by(pool="reserve").first()
        if not p or inspect_puzzle(db, p, catalog(db), d.year - 1)["errors"]:
            raise ValueError("No valid reserve")
        db.get(Puzzle, old.id).pool = "retired"
        old.id = p.id
        p.pool = "daily"
    if action in ("init", "schedule"):
        expire(db, now())
        schedule(db, int(args.value or 35))
    if action == "reports":
        for r in db.query(Report):
            print(r.id, db.get(Clue, r.clue).body, r.note)
    if action == "review":
        for f in db.query(Fact).filter_by(verified=False):
            print(f.id, f.event, f.source)
    facts = catalog(db)
    if action == "coverage":
        for begin, end in [
            (1900, 1949),
            (1950, 1979),
            (1980, 1999),
            (2000, now().year - 1),
        ]:
            counts = Counter(
                x.category for x in facts.values() if begin <= x.year <= end
            )
            print(begin, end, dict(counts), "missing", set(range(8)) - counts.keys())
    if action == "preview":
        for d in (
            db.query(Daily)
            .filter(Daily.date >= now().date())
            .order_by(Daily.date)
            .limit(int(args.value or 3))
        ):
            print(d.date, db.get(Puzzle, d.id).year)
            for c in db.query(Clue).filter_by(puzzle=d.id).order_by(Clue.position):
                print(c.category, c.body)
    if action == "validate":
        for f in facts.values():
            Record.model_validate(f, from_attributes=True)
        failed = 0
        for p in db.query(Puzzle).filter(Puzzle.pool != "retired"):
            d = db.query(Daily).filter_by(id=p.id).first()
            report = inspect_puzzle(
                db, p, facts, (d.date.year if d else now().year) - 1
            )
            print(p.id, report)
            failed += int(bool(report["errors"]))
        if failed:
            raise ValueError(f"{failed} invalid puzzles")
    print(
        len(facts),
        "sourced facts",
        db.query(Puzzle.pool, func.count()).group_by(Puzzle.pool).all(),
    )
