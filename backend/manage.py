import argparse
from collections import defaultdict
from content import *
from game import expire
from sqlalchemy import func

parser = argparse.ArgumentParser()
parser.add_argument(
    "action",
    choices="init expand import validate coverage preview schedule reports review replace retire".split(),
)
parser.add_argument("value", nargs="?")
args = parser.parse_args()
with DB.begin() as db:
    action = args.action
    if action == "init":
        for title in ["First win", "Perfect score", "Seven days"]:
            db.merge(Achievement(id=title, title=title))
        for name in ["tables", "milestones", "history"]:
            ingest(db, ROOT / "data" / (name + ".json"))
        ingest(db, ROOT / "data/incidents.csv")
        ingest(db, ROOT / "data/annual.csv")
        ingest(db, ROOT / "data/highlights.csv")
        ingest(db, ROOT / "data/extra.csv")
        ingest(db, ROOT / "data/library.csv")
        ingest(db, ROOT / "data/releases.csv")
        ingest(db, ROOT / "data/catalogue.csv")
    if action == "expand":
        db.execute(text("select pg_advisory_xact_lock(871004)"))
        ingest(db, ROOT / "data/history.json")
        ingest(db, ROOT / "data/incidents.csv")
        ingest(db, ROOT / "data/annual.csv")
        ingest(db, ROOT / "data/highlights.csv")
        ingest(db, ROOT / "data/extra.csv")
        ingest(db, ROOT / "data/library.csv")
        ingest(db, ROOT / "data/releases.csv")
        ingest(db, ROOT / "data/catalogue.csv")
        print("Refreshed", refresh_unpublished(db, include_today=True), "puzzles")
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
        if not p or inspect_puzzle(db, p, catalog(db), d.year)["errors"]:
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
        hints = defaultdict(set)
        for year, category, body in (
            db.query(Puzzle.year, Clue.category, Clue.body)
            .join(Clue, Clue.puzzle == Puzzle.id)
            .join(Fact, Fact.id == Clue.first)
            .filter(
                Puzzle.pool == "practice",
                Puzzle.verified,
                Fact.verified,
                Clue.predicate == "incident",
                Fact.year == Puzzle.year,
                Fact.category == Clue.category,
                Clue.second.is_(None),
            )
        ):
            if str(year) not in body:
                hints[year, category].add(body)
        missing = 0
        for year in range(1900, now().year + 1):
            counts = [len(hints[year, k]) for k in range(8)]
            print(year, counts)
            missing += sum(n < 3 for n in counts)
        if missing:
            raise ValueError(
                f"{missing} year/category pairs have fewer than three hints"
            )
        print((now().year - 1899) * 8, "year/category pairs with at least three hints")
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
                db,
                p,
                facts,
                d.date.year if d else now().year,
                archive=bool(d and d.date < now().date()),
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
