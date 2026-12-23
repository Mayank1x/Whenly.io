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
            for name in ("milestones", "tables"):
                ingest(db, ROOT / "data" / (name + ".json"))
            facts = catalog(db)
            for i in range(8):
                d = now().date() - timedelta(days=i)
                p = persist(
                    db, generate(facts, 1980 + i, "test" + str(i), d.year - 1, "daily")
                )
                db.add(Daily(id=p.id, date=d))
            persist(db, generate(facts, 2001, "practice", now().year - 1, "practice"))
        yield
    finally:
        DB.configure(bind=engine)
        test.dispose()
        with engine.begin() as conn:
            conn.execute(DropSchema(schema, cascade=True))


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
            report = inspect_puzzle(db, p, facts, now().year - 1)
            assert (
                not report["errors"] and report["unique"] and report["counts"][0] >= 3
            )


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
    assert c.post("board").status_code == 200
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
