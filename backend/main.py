import re
import hashlib, time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import asyncio
from fastapi import FastAPI, Request, Response, Depends, Query, APIRouter
from fastapi.responses import RedirectResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from authlib.integrations.starlette_client import OAuth
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from game import *
from content import schedule, practice_editions


def ensure_schedule(db, day):
    # Refill in batches. Recheck after the lock if several requests arrive together.
    def ready():
        return (
            db.query(Daily.date)
            .filter(Daily.date.in_([day, day + timedelta(days=7)]))
            .count()
            == 2
        )

    if not ready():
        db.execute(text("select pg_advisory_xact_lock(871004)"))
        if not ready():
            schedule(db)


def maintain():
    with DB.begin() as db:
        expire(db, now())
        schedule(db)


async def worker():
    while True:
        await asyncio.sleep(3600)
        try:
            await asyncio.to_thread(maintain)
        except Exception:
            import logging

            logging.exception("Schedule maintenance failed")


@asynccontextmanager
async def lifespan(app):
    if SERVERLESS:
        yield
        return
    await asyncio.to_thread(maintain)
    task = asyncio.create_task(worker())
    yield
    task.cancel()


app = FastAPI(title="Whenly", version="1.0", lifespan=lifespan)
router = APIRouter(prefix="/api/v1")
app.add_middleware(
    SessionMiddleware,
    secret_key=SEED,
    session_cookie="whenly_oauth",
    https_only=PROD,
    max_age=600,
)
oauth = OAuth()
google = bool(os.getenv("GOOGLE_CLIENT_ID") and os.getenv("GOOGLE_CLIENT_SECRET"))
if google:
    oauth.register(
        "google",
        client_id=os.environ["GOOGLE_CLIENT_ID"],
        client_secret=os.environ["GOOGLE_CLIENT_SECRET"],
        server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
        client_kwargs={"scope": "openid email"},
    )

hits = defaultdict(deque)


@app.middleware("http")
async def guard(req: Request, next_call):
    if req.method != "GET" and (
        req.headers.get("x-whenly") != "1" or req.headers.get("origin", URL) != URL
    ):
        return JSONResponse({"detail": "Request origin rejected."}, 403)
    ip = req.client.host if req.client else "unknown"
    stamp = time.monotonic()
    if len(hits) > 10000:
        for k in list(hits):
            if not hits[k] or hits[k][-1] < stamp - 60:
                del hits[k]
    q = hits[ip]
    while q and q[0] < stamp - 60:
        q.popleft()
    if len(q) >= 180:
        return JSONResponse(
            {"detail": "Please wait a minute before trying again."}, 429
        )
    q.append(stamp)
    r = await next_call(req)
    r.headers["Cache-Control"] = "private, no-store"
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


@app.exception_handler(SQLAlchemyError)
async def db_error(req, exc):
    return JSONResponse(
        {"detail": "Database temporarily unavailable. Retry shortly."}, 503
    )


def transaction():
    with DB.begin() as db:
        yield db


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(db, u, res):
    token = secrets.token_urlsafe(32)
    db.add(Session(id=digest(token), user=u.id, expires=now() + timedelta(days=90)))
    res.set_cookie(
        "whenly",
        token,
        httponly=True,
        secure=PROD,
        samesite="lax",
        max_age=90 * 86400,
        path="/",
    )


def player(req: Request, res: Response, db=Depends(transaction)):
    token = req.cookies.get("whenly")
    if token:
        account = (
            db.query(User)
            .join(Session, Session.user == User.id)
            .filter(Session.id == digest(token), Session.expires > now())
            .with_for_update(of=User)
            .first()
        )
        if account:
            return account
    check(
        req.method == "POST" and not req.url.path.startswith("/api/v1/games/"),
        "Session expired. Reload to start a session.",
        401,
    )
    u = User(name="Reader" + secrets.token_hex(6))
    db.add(u)
    db.flush()
    db.add(Guest(id=u.id))
    issue(db, u, res)
    return u


def link(db, u, sub):
    check(not u.verified or u.sub == sub, "Sign out before switching accounts.", 409)
    account = db.query(User).filter_by(sub=sub).with_for_update().first()
    if not account:
        u.sub = sub
        u.verified = True
        db.query(Guest).filter_by(id=u.id).delete()
        return u
    if u.id != account.id:
        a = db.query(Attempt).filter_by(user=u.id, ranked_day=now().date()).first()
        if (
            a
            and not db.query(Attempt)
            .filter_by(user=account.id, ranked_day=a.ranked_day)
            .first()
        ):
            a.user = account.id
    return account


@router.get("/login")
async def login(req: Request):
    check(google, "Google sign-in is not configured.", 503)
    req.session["link"] = digest(req.cookies.get("whenly", ""))
    return await oauth.google.authorize_redirect(req, URL + "/api/v1/callback")


@router.get("/callback")
async def callback(req: Request, db=Depends(transaction)):
    check(google)
    try:
        info = (await oauth.google.authorize_access_token(req))["userinfo"]
    except Exception:
        raise HTTPException(400, "Sign-in failed. Try again.")
    key = digest(req.cookies.get("whenly", ""))
    check(
        info.get("email_verified") is True and req.session.pop("link", None) == key,
        "Unverified sign-in.",
        403,
    )
    s = db.get(Session, key)
    check(s and s.expires > now(), "Session expired.", 401)
    u = db.query(User).filter_by(id=s.user).with_for_update().one()
    account = link(db, u, info["sub"])
    db.delete(s)
    res = RedirectResponse(URL + ("/#choose-name" if generated(account.name) else ""))
    issue(db, account, res)
    return res


@router.post("/logout")
def logout(req: Request, res: Response, db=Depends(transaction)):
    db.query(Session).filter_by(id=digest(req.cookies.get("whenly", ""))).delete()
    res.delete_cookie("whenly")
    return {"ok": True}


def generated(name):
    return bool(re.fullmatch(r"Reader[0-9a-f]{12}", name))


def identity(u):
    if not u or not u.verified:
        return dict(verified=False, name="Guest player", google=google, needsName=False)
    auto = generated(u.name)
    return dict(
        verified=True,
        google=google,
        needsName=auto,
        name="Player " + u.name[-6:] if auto else u.name,
    )


@router.get("/identity")
def current_identity(req: Request, db=Depends(transaction)):
    # Header reads must not create a second guest session alongside the game.
    token = req.cookies.get("whenly")
    session = db.get(Session, digest(token)) if token else None
    user = db.get(User, session.user) if session and session.expires > now() else None
    return identity(user)


@router.post("/profile")
def profile(u=Depends(player)):
    return identity(u)


class Username(Strict):
    name: str = Field(max_length=64)


@router.post("/profile/name")
def rename(body: Username, db=Depends(transaction), u=Depends(player)):
    check(u.verified, "Sign in to choose a public name.", 403)
    name = body.name.strip()
    check(
        re.fullmatch("[A-Za-z][A-Za-z0-9_]{2,19}", name),
        "Use 3–20 letters, numbers or underscores. Start with a letter.",
        400,
    )
    check(
        not generated(name)
        and name.lower() not in {"admin", "whenly", "support", "moderator"},
        "Choose a different username.",
        400,
    )
    # Serialize claims for the same spelling across serverless instances.
    db.execute(
        text("select pg_advisory_xact_lock(871005, hashtext(:key))"),
        {"key": name.lower()},
    )
    taken = (
        db.query(User.id)
        .filter(User.id != u.id, func.lower(User.name) == name.lower())
        .first()
    )
    check(not taken, "That username is taken. Try another.", 409)
    u.name = name
    db.flush()
    return identity(u)


@router.get("/health")
def health(db=Depends(transaction)):
    return {"ok": bool(db.scalar(text("select 1")))}


@router.post(
    "/daily", response_model=Completed | Active, response_model_exclude_none=True
)
def today(db=Depends(transaction), u=Depends(player)):
    t = now()
    expire(db, t)
    if SERVERLESS:
        ensure_schedule(db, t.date())
    game = response(db, daily(db, u, t), t)
    game.profile = identity(u)
    return game


@router.get(
    "/games/{aid}", response_model=Completed | Active, response_model_exclude_none=True
)
def resume(aid: str, db=Depends(transaction), u=Depends(player)):
    t = now()
    expire(db, t)
    return response(db, load(db, u, aid), t)


@router.post(
    "/games/{aid}/clue",
    response_model=Completed | Active,
    response_model_exclude_none=True,
)
def unlock(aid: str, body: Category, db=Depends(transaction), u=Depends(player)):
    a = load(db, u, aid, True)
    check(body.stage == stage(a), "Round changed. Reload to continue.", 409)
    reveal(db, a, body.category, body.step)
    return response(db, a, now())


@router.post(
    "/games/{aid}/guess",
    response_model=Completed | Active,
    response_model_exclude_none=True,
)
def submit(aid: str, body: Year, db=Depends(transaction), u=Depends(player)):
    a = load(db, u, aid, True)
    t = now()
    check(body.stage == stage(a), "Round changed. Reload to continue.", 409)
    state = guess(db, a, body.year, t)
    return response(db, a, t, state=state)


@router.post(
    "/games/{aid}/next",
    response_model=Completed | Active,
    response_model_exclude_none=True,
)
def next_round(aid: str, body: Step, db=Depends(transaction), u=Depends(player)):
    a = load(db, u, aid, True)
    advance(db, a, body.stage)
    return response(db, a, now())


@router.get("/games/{aid}/result", response_model=Completed)
def completed(aid: str, db=Depends(transaction), u=Depends(player)):
    a = load(db, u, aid)
    check(a.finished, "Game still in progress.", 409)
    return response(db, a, now())


from rankings import stats, leaderboard, capsule
from typing import Literal


@router.post("/stats")
def statistics(db=Depends(transaction), u=Depends(player)):
    t = now()
    expire(db, t)
    return stats(db, u.id, t)


@router.post("/board")
def board(
    period: Literal["daily", "weekly", "monthly"] = "daily",
    search: str = Query("", max_length=24),
    page: int = Query(0, ge=0, le=100000),
    db=Depends(transaction),
    u=Depends(player),
):
    t = now()
    expire(db, t)
    return leaderboard(db, u.id, t, period, search, page)


class Practice(Strict):
    topic: int | None = Field(None, ge=0, le=7)
    low: int = Field(1900, ge=1900, le=9999)
    high: int = Field(9999, ge=1900, le=9999)
    key: str = Field(min_length=16, max_length=64)


@router.post(
    "/practice", response_model=Completed | Active, response_model_exclude_none=True
)
def practice(body: Practice, db=Depends(transaction), u=Depends(player)):
    t = now()
    existing = db.query(Attempt).filter_by(user=u.id, request=body.key).first()
    if existing:
        return response(db, existing, t)
    mode = "practice" if body.topic is None else f"topic:{body.topic}"
    if body.topic is not None and body.low == 2000:
        mode += ":recent"
    options = {
        year
        for (year,) in db.query(Puzzle.year)
        .distinct()
        .filter(
            Puzzle.pool == "practice",
            Puzzle.verified,
            Puzzle.year.between(body.low, min(body.high, t.year)),
        )
    }
    check(options, "No published practice puzzles in this range yet.", 422)
    # Choose a year first so extra editions don't bias the year distribution.
    recent = (
        db.query(Puzzle.year)
        .join(Attempt, Attempt.puzzle == Puzzle.id)
        .filter(Attempt.mode == mode, Attempt.user == u.id)
        .order_by(Attempt.started.desc())
        .limit(20)
    )
    for (prev,) in recent:
        if len(options) > 1:
            options.discard(prev)
    if body.topic is not None:
        # Prefer familiar, modern events, still rotating older rounds.
        years = list(options)
        year = (
            secrets.choice([y for y in years if y >= 1980] or years)
            if secrets.randbelow(4)
            else secrets.choice(years)
        )
    else:
        year = secrets.choice(list(options))
    played = (
        db.query(Attempt.puzzle, Puzzle.pool)
        .join(Puzzle, Attempt.puzzle == Puzzle.id)
        .filter(Attempt.user == u.id, Attempt.mode == mode, Puzzle.year == year)
        .order_by(Attempt.started.desc())
        .all()
    )
    # A mixed game consumes one edition. A topic game draws from all
    # three editions at once, so switch packs after every topic game.
    per_pack = 3 if body.topic is None else 1
    selected = ("spotlight", "collection", "library")[(len(played) // per_pack) % 3]
    editions = practice_editions(
        db,
        year,
        [],
        force=True,
        spotlight=selected == "spotlight",
        alternate=selected == "library",
    )
    if len(editions) != 3:
        editions = practice_editions(db, year, [], force=True)
    check(len(editions) == 3, "Not enough distinct clues yet.", 422)
    if body.topic is not None:
        editions = [
            r[0]
            for r in db.query(Clue.puzzle)
            .join(Fact, Fact.id == Clue.first)
            .filter(Clue.puzzle.in_(editions), Clue.category == body.topic)
            .order_by(Fact.difficulty, Clue.position, Clue.id)
        ]
    for pid, _ in played[: len(played) % per_pack]:
        if len(editions) == 1:
            break
        if pid in editions:
            editions.remove(pid)
    return response(
        db,
        start(
            db,
            u,
            editions[0] if body.topic is not None else secrets.choice(editions),
            mode,
            t,
            body.key,
        ),
        t,
    )


@router.post("/games/{aid}/challenge")
def invite(aid: str, db=Depends(transaction), u=Depends(player)):
    a = load(db, u, aid)
    check(a.finished, "Finish before challenging a friend.", 409)
    c = db.query(Challenge).filter_by(attempt=a.id).first()
    if not c:
        c = Challenge(attempt=a.id)
        db.add(c)
        db.flush()
    return {"token": c.id}


@router.post(
    "/challenges/{token}",
    response_model=Completed | Active,
    response_model_exclude_none=True,
)
def join(token: str, db=Depends(transaction), u=Depends(player)):
    t = now()
    expire(db, t)
    c = db.get(Challenge, token)
    check(c, "Unknown challenge.")
    src = db.get(Attempt, c.attempt)
    entry = db.query(Participant).filter_by(challenge=token, user=u.id).first()
    if src.user == u.id:
        a = src
    elif src.ranked_day == t.date():
        a = daily(db, u, t)
        if not entry:
            db.add(Participant(challenge=token, user=u.id, attempt=a.id))
        else:
            entry.attempt = a.id
    elif entry and db.get(Attempt, entry.attempt).user == u.id:
        a = db.get(Attempt, entry.attempt)
    elif entry:
        a = start(
            db,
            u,
            src.puzzle,
            src.mode if topic(src) is not None else "challenge",
            t,
            levels=src.run["levels"] if src.run else None,
        )
        entry.attempt = a.id
    else:
        a = start(
            db,
            u,
            src.puzzle,
            src.mode if topic(src) is not None else "challenge",
            t,
            levels=src.run["levels"] if src.run else None,
        )
        db.add(Participant(challenge=token, user=u.id, attempt=a.id))
    return response(db, a, t, src.score)


@router.post("/games/{aid}/report")
def report(aid: str, body: Note, db=Depends(transaction), u=Depends(player)):
    a = load(db, u, aid)
    c = next(
        (
            c
            for i, c in enumerate(visible(db, a))
            if c.category == body.category and (topic(a) is None or i == body.step)
        ),
        None,
    )
    check(c)
    if not db.query(Report).filter_by(attempt=a.id, clue=c.id).first():
        db.add(Report(attempt=a.id, clue=c.id, note=body.note))
    return {"ok": True}


class Contact(Strict):
    topic: Literal["Feedback", "Bug", "Clue correction", "Account or privacy"]
    message: str = Field(min_length=10, max_length=1500)
    reply_to: str | None = Field(
        None, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )


@router.post("/contact", status_code=201)
def contact(body: Contact, db=Depends(transaction), u=Depends(player)):
    message = body.message.strip()
    check(
        len(message) >= 10 and "\x00" not in message + (body.reply_to or ""),
        "Please include at least 10 characters of detail.",
        422,
    )
    # player() holds the user lock until this transaction commits.
    recent = (
        db.query(ContactMessage)
        .filter(
            ContactMessage.sender == u.id,
            ContactMessage.created > now() - timedelta(hours=1),
        )
        .count()
    )
    check(recent < 3, "Message limit reached. Please try again in an hour.", 429)
    item = ContactMessage(
        sender=u.id, topic=body.topic, message=message, reply_to=body.reply_to
    )
    db.add(item)
    db.flush()
    return {"reference": item.id[:10]}


@router.get("/archive")
def archive(db=Depends(transaction)):
    return [
        dict(
            date=str(d),
            year=y if not levels else levels[0]["year"],
            years=[x["year"] for x in levels] if levels else [y],
        )
        for d, y, levels in db.query(Daily.date, Puzzle.year, Daily.levels)
        .join(Puzzle, Daily.id == Puzzle.id)
        .filter(Daily.date < now().date())
        .order_by(Daily.date.desc())
        .limit(365)
    ]


@router.get("/history/{year}")
def history(year: int, db=Depends(transaction)):
    check(
        db.query(Daily)
        .join(Puzzle, Daily.id == Puzzle.id)
        .filter(
            Daily.date < now().date(),
            ((Daily.levels == None) & (Puzzle.year == year))
            | (Daily.levels[0]["year"].as_integer() == year)
            | (Daily.levels[1]["year"].as_integer() == year)
            | (Daily.levels[2]["year"].as_integer() == year),
        )
        .first()
    )
    return capsule(db, year)


app.include_router(router)


class Event(Strict):
    event: Literal[
        "started",
        "returning",
        "clue",
        "guess",
        "completed",
        "failed",
        "shared",
        "challenge_created",
        "challenge_accepted",
        "practice",
    ]


@app.post("/api/v1/metrics")
def metrics(body: Event, db=Depends(transaction)):
    check(os.getenv("ANALYTICS") == "1")
    db.execute(
        text(
            "insert into metrics (day,event,count) values (:day,:event,1) on conflict(day,event) do update set count=metrics.count+1"
        ),
        dict(day=now().date(), event=body.event),
    )
    return {"ok": True}
