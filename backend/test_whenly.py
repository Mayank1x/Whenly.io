"""Uses a fresh PostgreSQL schema per test session. Never reuses live attempts."""

import concurrent.futures
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.schema import CreateSchema, DropSchema
from main import app, link
from game import *
from content import catalog, inspect_puzzle, ingest, generate, persist
from rankings import leaderboard, stats


@pytest.fixture(scope="module", autouse=True)
def isolated():
    schema = "test_" + uid()
    with engine.begin() as conn:
        conn.execute(CreateSchema(schema))
    test = create_engine(
        engine.url, connect_args={"options": "-csearch_path=" + schema}
    )
    DB.configure(bind=test)
    try:
        Base.metadata.create_all(test)
        with DB.begin() as db:
            for k in ("First win", "Perfect score", "Seven days"):
                db.add(Achievement(id=k, title=k))
            for name in ("milestones", "tables", "history"):
                ingest(db, ROOT / "data" / (name + ".json"))
            ingest(db, ROOT / "data/incidents.csv")
            ingest(db, ROOT / "data/annual.csv")
            ingest(db, ROOT / "data/highlights.csv")
            ingest(db, ROOT / "data/extra.csv")
            ingest(db, ROOT / "data/library.csv")
            ingest(db, ROOT / "data/releases.csv")
            ingest(db, ROOT / "data/catalogue.csv")
            facts = catalog(db)
            for i in range(8):
                d = now().date() - timedelta(days=i)
                p = persist(
                    db, generate(facts, 1980 + i, "test" + str(i), d.year, "daily")
                )
                db.add(Daily(id=p.id, date=d))
            persist(db, generate(facts, 2001, "practice", now().year, "practice"))
        yield
    finally:
        DB.configure(bind=engine)
        test.dispose()
        with engine.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))


@pytest.fixture(autouse=True)
def separate_rate_limits():
    from main import hits

    hits.clear()


def client():
    return TestClient(app, headers={"X-Whenly": "1"}, base_url=URL + "/api/v1/")


def test_score():
    assert [points(0, 0), points(1, 1), points(7, 4), points(0, 5)] == [
        1000,
        840,
        180,
        0,
    ]
    assert title(940) == "Historian"


def test_puzzles():
    with DB.begin() as db:
        facts = catalog(db)
        assert len(facts) >= 300
        for p in db.query(Puzzle):
            report = inspect_puzzle(db, p, facts, now().year)
            assert (
                not report["errors"]
                and report["unique"]
                and report["counts"] == [1] * 8
            )


def test_same_year_events_and_openers():
    from content import validate
    from rankings import capsule

    with DB.begin() as db:
        facts = catalog(db)
        assert len(facts) > 3500
        year_end = now().year
        eligible = set()
        for y in range(1900, year_end + 1):
            item = generate(facts, y, "test-all" + str(y), year_end, "practice")
            if not item:
                continue
            eligible.add(y)
            p, cs = item
            assert not validate(p, cs, facts, year_end)["errors"]
            assert all(facts[c.first].year == y and c.second is None for c in cs)
            assert all(c.predicate == "incident" and str(y) not in c.body for c in cs)
            assert facts[cs[0].first].difficulty == min(
                facts[c.first].difficulty for c in cs
            )
        assert set(range(1900, min(year_end, 2026) + 1)) <= eligible
        incomplete = {k: f for k, f in facts.items() if f.category != 1}
        assert generate(incomplete, 1980, "test", year_end, "daily") is None
        cs[0].predicate = "after10"
        assert validate(p, cs, facts, year_end)["errors"]
        rows = capsule(db, 2008)
        assert len(rows) > 12 and all(r["url"] and r["category"] for r in rows)


def test_retry_persistence_and_confidentiality():
    c = client()
    a = c.post("daily").json()
    assert "result" not in a and len(a["clues"]) == 1 and "1980" not in str(a)
    path = "games/" + a["id"]
    assert c.get(path + "/result").status_code == 409
    assert c.post(path + "/guess", json={"year": 1888}).status_code == 422
    assert (
        c.post(path + "/guess", json={"year": 1910, "score": 9999}).status_code == 422
    )
    k = (a["clues"][0]["category"] + 1) % 8
    for _ in range(2):
        assert c.post(path + "/clue", json={"category": k}).json()["score"] == 940
    for _ in range(2):
        assert c.post(path + "/guess", json={"year": 1932}).json()["score"] == 840
    assert c.post(path + "/guess", json={"year": 1920}).status_code == 422
    assert c.post("daily").json()["low"] == 1933
    done = c.post(path + "/guess", json={"year": 1980}).json()
    assert done["result"]["year"] == 1980 and done["score"] == 840
    assert c.post("daily").json()["result"]["title"] == "Time Traveller"
    stranger = client()
    other = stranger.post("daily").json()
    assert stranger.get(path).status_code == 404
    token = c.post(path + "/challenge").json()["token"]
    assert stranger.post("challenges/" + token).json()["id"] == other["id"]
    assert "summary" not in done["result"]
    board = c.post("board").json()
    assert board["me"] is None and board["personal"]["score"] == 840
    assert board["personal"]["rank"] is None
    assert all(not row["mine"] for row in board["rows"])
    assert c.post("stats").json()["won"] == 1


def test_concurrent_retry():
    c = client()
    path = "games/" + c.post("daily").json()["id"] + "/guess"

    def submit(i):
        return c.post(path, json={"year": 1950}).json()["score"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(submit, range(4))) == [900] * 4
    assert len(c.post("daily").json()["guesses"]) == 1


def test_failure_and_practice():
    c = client()
    p = c.post("practice", json={"key": "abcdefghij123456"}).json()
    for year in range(1900, 1905):
        r = c.post("games/" + p["id"] + "/guess", json={"year": year}).json()
    assert r["score"] == 0 and r["result"]["title"] == "Lost in Time"
    assert c.post("stats").json()["played"] == 0


def test_expiry_and_link():
    with DB.begin() as db:
        u = User(name="Guest")
        v = User(name="Existing", sub="account", verified=True)
        db.add_all([u, v])
        db.flush()
        t = now()
        old = daily(db, u, t - timedelta(days=1))
        expire(db, t)
        db.refresh(old)
        assert old.finished and old.score == 0
        a = daily(db, u, t)
        assert link(db, u, "account") == v and a.user == v.id
        db.flush()
        other = daily(db, u, t)
        link(db, u, "account")
        assert other.user == u.id and daily(db, v, t).id == a.id


def test_competition_ranks():
    with DB.begin() as db:
        t = now()
        for i in range(3):
            u = User(name="Rank" + str(i), verified=True)
            db.add(u)
            db.flush()
            for j in range(7):
                a = daily(db, u, t - timedelta(days=j))
                a.score = 900 if i == 2 else 1000
                a.duration = 1000
                a.finished = True
        db.flush()
        rows = leaderboard(db, u.id, t, "daily", "Rank", 0)["rows"]
        assert [r["rank"] for r in rows] == [1, 1, 3]
        hidden = leaderboard(db, u.id, t, "daily", "no-match", 0)
        assert (
            hidden["me"]["rank"] == 3
            and hidden["players"] >= 3
            and hidden["personal"] is None
        )
        assert (
            leaderboard(db, u.id, t, "weekly", "Rank", 0)["rows"][0]["score"]
            == min(5, t.weekday() + 1) * 1000
        )
        assert (
            leaderboard(db, u.id, t, "monthly", "Rank", 0)["rows"][0]["score"]
            == min(7, t.day) * 1000
        )
        assert stats(db, u.id, t)["streak"] == 7


def test_csrf_and_validation():
    c = client()
    assert c.post("daily", headers={"origin": "https://example.org"}).status_code == 403
    assert c.post("practice", json={"key": "short"}).status_code == 422
    assert (
        c.post("practice", json={"key": "1234567890abcdef", "low": 2100}).status_code
        == 422
    )
    assert c.get("history/1980").status_code == 404
    assert c.get("archive").status_code == 200
    assert c.get("health").json() == {"ok": True}


def test_practice_retry_and_challenge():
    c = client()
    body = {"key": uid()}
    p = c.post("practice", json=body).json()
    assert c.post("practice", json=body).json()["id"] == p["id"]
    path = "games/" + p["id"]
    assert c.post(path + "/challenge").status_code == 409
    assert (
        c.post(path + "/guess", json={"year": 2001}).json()["result"]["title"]
        == "Time Lord"
    )
    token = c.post(path + "/challenge").json()["token"]
    other = client()
    a = other.post("challenges/" + token).json()
    assert a["opponent"] == 1000 and a["mode"] == "challenge" and "result" not in a
    assert other.post("challenges/" + token).json()["id"] == a["id"]
    assert other.post("stats").json()["played"] == 0


def test_candidate_boundaries():
    from content import candidates

    years = set(range(1900, 2026))
    a = Fact(year=2001, start=2003, end=2008)
    b = Fact(year=2006)
    assert candidates("between", a, b, years) == set(range(2001, 2006))
    assert candidates("active", a, None, years) == set(range(2003, 2009))
    assert candidates("pre", a, None, years).isdisjoint(
        candidates("post", a, None, years)
    )
    assert candidates("exact", a, None, years) == {2001}


def test_convert_legacy_daily_without_resetting_attempts():
    from content import refresh_unpublished

    c = client()
    game = c.post("daily").json()
    path = "games/" + game["id"]
    category = (game["clues"][0]["category"] + 1) % 8
    before = c.post(path + "/clue", json={"category": category}).json()
    with DB.begin() as db:
        puzzle = db.get(Daily, now().date()).id
        clue = db.query(Clue).filter_by(puzzle=puzzle, category=category).one()
        original = clue.id
        clue.predicate = "before10"
        clue.body = "Legacy clue"
        db.flush()
        assert refresh_unpublished(db, include_today=True) == 1
        assert refresh_unpublished(db, include_today=True) == 0
        assert db.get(Daily, now().date()).id == puzzle
        assert db.get(Clue, original).predicate == "incident"
    after = c.post("daily").json()
    assert after["id"] == before["id"]
    assert after["score"] == 0
    assert after["ladder"]["available"] == before["score"]
    assert [c["category"] for c in after["clues"]] == [
        c["category"] for c in before["clues"]
    ]


def test_rotating_years_and_directions():
    from content import schedule, event_key

    with DB.begin() as db:
        schedule(db)
        facts = catalog(db)
        for year in range(1900, min(2026, now().year) + 1):
            items = [f for f in facts.values() if f.year == year]
            pool = {f.id: f for f in items}
            used = {}
            for i in range(3):
                puzzle, clues = generate(
                    pool, year, f"day-{i}", now().year, "daily", used
                )
                assert pool[clues[0].first].difficulty == 1, (year, i)
                for c in clues:
                    key = event_key(pool[c.first])
                    assert key not in used, (year, c.category, c.body)
                    used[key] = i
    c = client()
    editions = []
    for i in range(3):
        g = c.post("practice", json={"key": uid(), "low": 2001, "high": 2001}).json()
        path = "games/" + g["id"]
        with DB.begin() as db:
            pid = db.get(Attempt, g["id"]).puzzle
            ids = {row.first for row in db.query(Clue).filter_by(puzzle=pid)}
            assert len(ids) == 8 and all(ids.isdisjoint(old) for old in editions)
            editions.append(ids)
    for year, hint in ((1990, "Later"), (2010, "Earlier"), (2001, "Correct")):
        r = c.post(path + "/guess", json={"year": year}).json()
        assert r["guesses"][-1] == {"year": year, "hint": hint}


def test_easy_practice_preserves_links():
    from content import practice_editions

    with DB.begin() as db:
        original = db.query(Puzzle).filter_by(pool="practice", year=1900).first()
        if not original:
            from content import schedule

            schedule(db)
            original = db.query(Puzzle).filter_by(pool="practice", year=1900).first()
        # Simulate an old practice edition whose opener is harder.
        clue = db.query(Clue).filter_by(puzzle=original.id, position=0).one()
        other = (
            db.query(Fact)
            .filter_by(year=1900, category=clue.category, difficulty=3)
            .first()
        )
        clue.first = other.id
        ids = practice_editions(db, 1900, [original.id])
        assert len(ids) == 3 and original.id not in ids
        assert set(practice_editions(db, 1900, [original.id])) == set(ids)
        assert db.get(Puzzle, original.id).pool == "practice" and clue.first == other.id
        db.rollback()


def test_serverless_schedule(monkeypatch):
    import main

    calls = []
    monkeypatch.setattr(main, "schedule", lambda db: calls.append(True))
    today = now().date()
    with DB.begin() as db:
        main.ensure_schedule(db, today + timedelta(days=1000))
        assert calls == [True]
        # The fixture includes the previous seven days.
        main.ensure_schedule(db, today - timedelta(days=7))
        assert calls == [True]


def test_username_and_guest_identity():
    from main import digest

    a, b = client(), client()
    for c in (a, b):
        assert not c.get("identity").json()["verified"]
        assert not c.cookies.get("whenly")
        assert c.post("profile").json()["name"] == "Guest player"
        assert c.post("profile/name", json={"name": "Atlas"}).status_code == 403
        with DB.begin() as db:
            session = db.get(Session, digest(c.cookies["whenly"]))
            u = db.get(User, session.user)
            link(db, u, uid())
        assert c.get("identity").json()["needsName"]
    for invalid in ("a", "bad name", "Admin", "Reader012345abcdef", "x" * 21):
        assert a.post("profile/name", json={"name": invalid}).status_code == 400
    with DB.begin() as db:
        session = db.get(Session, digest(a.cookies["whenly"]))
        game = daily(db, db.get(User, session.user), now())
        game.finished, game.duration, game.score = True, 10000, 840
    assert a.post("board").json()["me"]["name"].startswith("Player ")
    assert a.post("profile/name", json={"name": "Map_42"}).json()["name"] == "Map_42"
    assert b.post("profile/name", json={"name": "map_42"}).status_code == 409
    assert a.post("profile/name", json={"name": "MAP_42"}).status_code == 200
    assert not a.get("identity").json()["needsName"]
    assert a.get("identity").json()["name"] == "MAP_42"
    me = a.post("board?search=map_42").json()["rows"][0]
    assert me["name"] == "MAP_42" and me["mine"] and me["score"] == 840
    assert a.post("logout").status_code == 200
    assert not a.get("identity").json()["verified"]


def test_topic_round():
    for topic_id in range(8):
        c = client()
        body = {"topic": topic_id, "key": uid(), "low": 2001, "high": 2001}
        a = c.post("practice", json=body).json()
        assert a["topic"] == topic_id and a["mode"] == "category" and "result" not in a
        path = "games/" + a["id"]
        assert (
            c.post(
                path + "/clue", json={"category": (topic_id + 1) % 8, "step": 1}
            ).status_code
            == 422
        )
        for step in [1, 1, 2]:
            data = c.post(
                path + "/clue", json={"category": topic_id, "step": step}
            ).json()
            assert data["score"] == 1000 - 60 * step
            assert len(set(x["text"] for x in data["clues"])) == step + 1
            assert all(
                x["category"] == topic_id and "2001" not in x["text"]
                for x in data["clues"]
            )
        miss = c.post(path + "/guess", json={"year": 1980}).json()
        assert "era" not in miss and miss["guesses"][0]["hint"] == "Later"
        assert c.post(path + "/guess", json={"year": 2001}).json()["score"] == 780
        assert c.post("stats").json()["played"] == 0
        token = c.post(path + "/challenge").json()["token"]
        other = client().post("challenges/" + token).json()
        assert other["topic"] == topic_id and other["clues"] == a["clues"]


def test_recent_category_limits_and_daily_history():
    c = client()
    a = c.post("practice", json={"topic": 0, "key": uid(), "low": 2000}).json()
    assert a["low"] == 2000 and a["recent"] and a["topic"] == 0
    path = "games/" + a["id"]
    assert c.post(path + "/guess", json={"year": 1999}).status_code == 422
    assert c.get(path).json()["low"] == 2000
    daily_round = c.post("daily").json()
    with DB.begin() as db:
        levels = db.get(Daily, now().date()).levels or [{"year": 1980}]
    path = "games/" + daily_round["id"]
    for i, level in enumerate(levels, 1):
        if i > 1:
            c.post(path + "/next", json={"stage": i - 1})
        win = c.post(path + "/guess", json={"year": level["year"], "stage": i}).json()
    assert len(win["result"]["week"]) == 7
    assert win["result"]["week"][-1] == {
        "day": win["date"],
        "score": 1000 * len(levels),
    }
    assert win["result"]["streak"] == 1


def test_private_contact():
    c = client()
    body = {"topic": "Feedback", "message": "A private suggestion"}
    assert c.post("contact", json={**body, "message": " " * 15}).status_code == 422
    assert c.post("contact", json={**body, "reply_to": "bad"}).status_code == 422
    for _ in range(3):
        r = c.post("contact", json=body)
        assert r.status_code == 201 and list(r.json()) == ["reference"]
    assert c.post("contact", json=body).status_code == 429
    assert c.get("contact").status_code == 405
    with DB.begin() as db:
        assert db.query(ContactMessage).filter_by(message=body["message"]).count() == 3


def test_repeat_year_rotates_library_and_records_activity():
    c = client()
    assert c.post("daily").json()["profile"]["verified"] is False
    ids = []
    for _ in range(3):
        data = c.post(
            "practice", json={"key": uid(), "low": 2001, "high": 2001, "topic": 2}
        ).json()
        ids.append(data["id"])
    with DB.begin() as db:
        assert [db.get(Puzzle, db.get(Attempt, aid).puzzle).pool for aid in ids] == [
            "spotlight",
            "collection",
            "library",
        ]
        assert all(db.get(Attempt, aid).last_action for aid in ids)


def test_ladder_gating_score_and_retries():
    from content import schedule_levels

    with DB.begin() as db:
        schedule_levels(db, catalog(db), now().date(), 1)
        plan = db.get(Daily, now().date()).levels
    try:
        assert len(set(l["year"] for l in plan)) == 3
        c = client()
        g = c.post("daily").json()
        path = "games/" + g["id"]
        assert g["score"] == 0 and "year" not in g["ladder"]
        assert c.post(path + "/next", json={"stage": 1}).status_code == 409
        for i, l in enumerate(plan, 1):
            assert g["ladder"]["stage"] == i and len(g["clues"]) == 1
            r = c.post(path + "/guess", json={"stage": i, "year": 1900})
            assert r.status_code == 200, r.text
            assert r.json()["guesses"][0]["hint"] == "Later"
            g = c.post(
                path + "/clue", json={"stage": i, "category": l["categories"][1]}
            ).json()
            assert g["score"] == (i - 1) * 840
            for _ in range(2):
                g = c.post(path + "/guess", json={"stage": i, "year": l["year"]}).json()
                assert g["score"] == 840 * i
            assert c.post("daily").json()["score"] == g["score"]
            if i < 3:
                assert "result" not in g
                for _ in range(2):
                    g = c.post(path + "/next", json={"stage": i}).json()
                assert (
                    c.post(path + "/guess", json={"stage": i, "year": 1950}).status_code
                    == 409
                )
        assert g["result"]["streak"] == 1 and g["ladder"]["cleared"] == [840] * 3
        other = client()
        path = "games/" + other.post("daily").json()["id"]
        other.post(path + "/guess", json={"year": plan[0]["year"]})
        other.post(path + "/next", json={})
        for y in range(1900, 1905):
            end = other.post(path + "/guess", json={"stage": 2, "year": y}).json()
        assert end["score"] == 1000 and end["result"]["streak"] == 0
    finally:
        with DB.begin() as db:
            db.get(Daily, now().date()).levels = None


def test_catalogue_and_popularity():
    from content import read, daily_quality, prominence

    rows = list(read(ROOT / "data/catalogue.csv"))
    assert len(rows) == 32068
    assert len({r["event"].casefold() for r in rows}) == len(rows)
    assert {r["category"] for r in rows} == set(range(8))
    assert all(
        r["source"].startswith("https://")
        and r["verified"]
        and str(r["year"]) not in r["event"]
        for r in rows
    )
    assert all(daily_quality(Fact(**r)) is None for r in rows if r["difficulty"] == 3)
    assert any(
        daily_quality(Fact(**r)) == 0 and prominence(Fact(**r)) == 0 for r in rows
    )
