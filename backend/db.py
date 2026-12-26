import os, secrets, uuid
from pathlib import Path
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from sqlalchemy import (
    create_engine,
    Column as C,
    String as S,
    Integer as I,
    Date,
    JSON,
    Boolean,
    ForeignKey,
    UniqueConstraint,
    BigInteger,
    DateTime,
    text,
)
from sqlalchemy.orm import declarative_base, sessionmaker

ROOT = Path(__file__).resolve().parents[1]
SERVERLESS = os.getenv("VERCEL") == "1"
if not SERVERLESS:
    load_dotenv(ROOT / ".env")
PROD = SERVERLESS or os.getenv("PRODUCTION") == "1"
host = os.getenv("VERCEL_PROJECT_PRODUCTION_URL")
URL = (
    os.getenv("APP_URL") or (f"https://{host}" if host else "http://localhost:3217")
).rstrip("/")
SEED = os.getenv("SEED")
if not SEED or len(SEED) < 32 or (PROD and not URL.startswith("https://")):
    raise RuntimeError(
        "Configure a private SEED of 32+ characters and HTTPS in production"
    )
if SERVERLESS:
    # Supavisor transaction mode cannot keep prepared statements between requests.
    engine = create_engine(
        os.environ["DATABASE_URL"],
        pool_size=2,
        max_overflow=2,
        pool_pre_ping=True,
        connect_args={
            "prepare_threshold": None,
            "connect_timeout": 10,
            "sslmode": "verify-full",
            "sslrootcert": str(Path(__file__).with_name("supabase-ca.crt")),
        },
    )
else:
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
DB = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


def now():
    return datetime.now(timezone.utc)


def uid():
    return uuid.uuid4().hex


def pk():
    return C(S, primary_key=True, default=uid)


def fk(table, nullable=False):
    return C(S, ForeignKey(table + ".id"), nullable=nullable, index=True)


def day_end(day):
    return datetime.combine(day + timedelta(days=1), datetime.min.time(), timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = pk()
    sub = C(S, unique=True)
    name = C(S(24), unique=True, nullable=False)
    verified = C(Boolean, default=False, nullable=False)


class Guest(Base):
    __tablename__ = "guest_profiles"
    id = C(S, ForeignKey("users.id"), primary_key=True)
    created = C(DateTime(True), default=now)


class Session(Base):
    __tablename__ = "sessions"
    id = pk()
    user = fk("users")
    expires = C(DateTime(True), index=True)


class Fact(Base):
    __tablename__ = "historical_facts"
    id = C(S, primary_key=True)
    category = C(I, index=True, nullable=False)
    subject = C(S)
    event = C(S)
    year = C(I, index=True)
    precision = C(S, default="year")
    start = C(I)
    end = C(I)
    pre = C(S)
    post = C(S)
    exact = C(S)
    difficulty = C(I, default=2)
    source = C(S)
    verified = C(Boolean, default=False)
    notes = C(S)
    region = C(S)


class Puzzle(Base):
    __tablename__ = "puzzles"
    id = pk()
    year = C(I, index=True)
    pool = C(S, index=True)
    verified = C(Boolean, nullable=False)


class Clue(Base):
    __tablename__ = "puzzle_clues"
    id = pk()
    puzzle = fk("puzzles")
    category = C(I)
    position = C(I)
    first = fk("historical_facts")
    second = fk("historical_facts", True)
    predicate = C(S)
    body = C(S)
    __table_args__ = (
        UniqueConstraint("puzzle", "category"),
        UniqueConstraint("puzzle", "position"),
    )


class Daily(Base):
    levels = C(JSON(none_as_null=True))
    __tablename__ = "daily_puzzles"
    id = fk("puzzles")
    date = C(Date, primary_key=True)
    __table_args__ = (UniqueConstraint("id"),)


class Attempt(Base):
    run = C(JSON(none_as_null=True))
    __tablename__ = "game_attempts"
    id = pk()
    user = fk("users")
    puzzle = fk("puzzles")
    mode = C(S)
    date = C(Date, index=True)
    ranked_day = C(Date, ForeignKey("daily_puzzles.date"), index=True)
    started = C(DateTime(True), default=now)
    last_action = C(DateTime(True), index=True)
    score = C(I, default=1000)
    duration = C(BigInteger)
    finished = C(Boolean, default=False, index=True)
    misses = C(I, default=0)
    extras = C(I, default=0)
    request = C(S)
    __table_args__ = (
        UniqueConstraint("user", "ranked_day"),
        UniqueConstraint("user", "request"),
    )


class Guess(Base):
    stage = C(I, default=1, nullable=False)
    __tablename__ = "attempt_guesses"
    id = pk()
    attempt = fk("game_attempts")
    year = C(I)
    pos = C(I)
    __table_args__ = (UniqueConstraint("attempt", "stage", "year"),)


class Reveal(Base):
    __tablename__ = "revealed_clues"
    id = pk()
    attempt = fk("game_attempts")
    clue = fk("puzzle_clues")
    pos = C(I)
    __table_args__ = (UniqueConstraint("attempt", "clue"),)


class Stats(Base):
    __tablename__ = "player_statistics"
    id = C(S, ForeignKey("users.id"), primary_key=True)
    updated = C(DateTime(True), default=now)
    snapshot = C(JSON)


class Challenge(Base):
    __tablename__ = "challenges"
    id = pk()
    attempt = fk("game_attempts")
    __table_args__ = (UniqueConstraint("attempt"),)


class Participant(Base):
    __tablename__ = "challenge_participants"
    id = pk()
    challenge = fk("challenges")
    user = fk("users")
    attempt = fk("game_attempts")
    __table_args__ = (UniqueConstraint("challenge", "user"),)


class Achievement(Base):
    __tablename__ = "achievements"
    id = pk()
    title = C(S, unique=True)


class Award(Base):
    __tablename__ = "user_achievements"
    id = pk()
    user = fk("users")
    achievement = fk("achievements")
    __table_args__ = (UniqueConstraint("user", "achievement"),)


class Report(Base):
    __tablename__ = "puzzle_reports"
    id = pk()
    attempt = fk("game_attempts")
    clue = fk("puzzle_clues")
    note = C(S)
    __table_args__ = (UniqueConstraint("attempt", "clue"),)


class Metric(Base):
    __tablename__ = "metrics"
    day = C(Date, primary_key=True)
    event = C(S, primary_key=True)
    count = C(I, nullable=False)


class ContactMessage(Base):
    __tablename__ = "contact_messages"
    id = pk()
    sender = C(S, nullable=False)
    created = C(DateTime(timezone=True), nullable=False, default=now)
    topic = C(S(32), nullable=False)
    message = C(S(1500), nullable=False)
    reply_to = C(S(254))
