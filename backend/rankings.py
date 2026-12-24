from collections import Counter
from sqlalchemy import func
from game import *

NAMES = [
    "World Events",
    "Technology",
    "Sports",
    "Movies",
    "Music",
    "Science",
    "Economy",
    "Pop Culture",
]
RANKS = [
    (950, "Grandmaster"),
    (900, "Master"),
    (800, "Diamond"),
    (700, "Platinum"),
    (550, "Gold"),
    (400, "Silver"),
    (0, "Bronze"),
]


def stats(db, u, t):
    rows = (
        db.query(Attempt)
        .filter(Attempt.user == u, Attempt.ranked_day != None, Attempt.finished)
        .order_by(Attempt.date.desc())
        .all()
    )
    n = len(rows)
    scores = [a.score for a in rows]
    wins = sum(s > 0 for s in scores)
    longest = current = run = 0
    prev = None
    for a in rows:
        run = (
            (run + 1 if prev and prev - a.date == timedelta(days=1) else 1)
            if a.score
            else 0
        )
        longest = max(longest, run)
        prev = a.date
        if (
            rows[0].date >= t.date() - timedelta(days=1)
            and run
            and rows[0].date - a.date == timedelta(days=run - 1)
        ):
            current = run
    recent = sum(scores[:30]) / max(1, min(n, 30))
    cats = (
        db.query(Clue.category)
        .join(Reveal)
        .join(Attempt, Attempt.id == Reveal.attempt)
        .filter(
            Attempt.user == u,
            Attempt.ranked_day != None,
            Attempt.finished,
            Reveal.pos > 0,
        )
        .group_by(Clue.category)
        .order_by(func.count().desc(), Clue.category)
        .first()
    )
    distribution = Counter(str(a.misses + 1) if a.score else "Loss" for a in rows)

    def avg(total):
        return round(total / n, 1) if n else 0

    out = dict(
        rank=next(r for v, r in RANKS if recent >= v) if n >= 10 else "Unranked",
        played=n,
        won=wins,
        winRate=avg(wins * 100),
        average=avg(sum(scores)),
        best=max(scores, default=0),
        streak=current,
        longest=longest,
        perfect=scores.count(1000),
        guesses=avg(sum(a.misses for a in rows) + wins),
        clues=avg(sum(a.extras + 1 for a in rows)),
        favourite=NAMES[cats[0]] if cats else "—",
        history={str(a.date): a.score for a in rows[:90]},
        distribution={k: distribution[k] for k in ["1", "2", "3", "4", "5", "Loss"]},
    )
    awards = [
        key
        for key, earned in [
            ("First win", wins),
            ("Perfect score", out["perfect"]),
            ("Seven days", longest >= 7),
        ]
        if earned
    ]
    for key in awards:
        if not db.query(Award).filter_by(user=u, achievement=key).first():
            db.add(Award(user=u, achievement=key))
    out["awards"] = awards
    db.merge(Stats(id=u, updated=t, snapshot=out))
    return out


def leaderboard(db, u, t, period, search, page):
    day = t.date()
    start, end, limit = day, day + timedelta(days=1), 1
    if period == "weekly":
        start = day - timedelta(days=day.weekday())
        end = start + timedelta(days=7)
        limit = 5
    if period == "monthly":
        start = day.replace(day=1)
        end = (start + timedelta(days=32)).replace(day=1)
        limit = 25
    sql = text("""
    WITH games AS (
     SELECT u.id, CASE WHEN u.name ~ '^Reader[0-9a-f]{12}$'
       THEN 'Player ' || right(u.name,6) ELSE u.name END AS name,
       u.verified,a.score,a.misses,a.extras,a.duration,
      row_number() over(partition by u.id order by score desc,misses,extras,duration,ranked_day) as best
     FROM game_attempts a JOIN users u ON u.id=a."user"
     WHERE (u.verified OR u.id=:me) AND a.finished AND a.ranked_day>=:start AND a.ranked_day<:end
    ), totals AS (
     SELECT id,name,verified,sum(score)::int score,count(*) games,round(avg(score),1) average,
            sum(misses) misses,sum(extras) extras,sum(duration)::bigint duration
     FROM games WHERE best<=:lim GROUP BY id,name,verified
    ), board AS (
     SELECT *,rank() over(order by score desc,misses,extras,duration) AS rank, count(*) over() AS players FROM totals WHERE verified
    ), filtered AS (
     SELECT *,row_number() over(order by rank,name,id) pos FROM board
     WHERE strpos(lower(name),lower(:q))>0
    )
    SELECT name,score,games,average,misses,extras,duration,rank,players,id=:me AS mine,false AS pinned
    FROM filtered WHERE pos>:offset AND pos<=:offset+21
    UNION ALL SELECT name,score,games,average,misses,extras,duration,rank,players,true,true FROM board WHERE id=:me
    UNION ALL SELECT name,score,games,average,misses,extras,duration,NULL,
      (SELECT count(*) FROM board),true,true FROM totals WHERE id=:me AND NOT verified
    ORDER BY pinned,rank,name
    """)
    rows = [
        dict(r)
        for r in db.execute(
            sql, dict(start=start, end=end, lim=limit, q=search, me=u, offset=page * 20)
        ).mappings()
    ]
    me = rows.pop() if rows and rows[-1]["pinned"] else None
    return dict(
        rows=rows[:20],
        more=len(rows) > 20,
        me=me if me and me["rank"] else None,
        personal=me if me and not me["rank"] else None,
        players=me["players"] if me else rows[0]["players"] if rows else None,
        remaining=int((day_end(end - timedelta(days=1)) - t).total_seconds()),
    )


def caption(f):
    name = f.subject
    descriptions = {
        "India": f"{name} took office as president of India.",
        "UN": f"{name} joined the United Nations.",
        "Song": f"“{name}” won the Eurovision Song Contest for {f.region}.",
        "Pageant": f"{name} represented {f.region} and won Miss Universe.",
        "Physics": f"The Nobel committee lists {name} among the laureates in Physics for this year.",
        "Literature": f"{name} is listed as a Nobel laureate in Literature for this year.",
        "Computing": f"The Association for Computing Machinery credits this year’s Turing Award to {name}, alone or with colleagues.",
        "Economics": f"{name} was among the recipients of the prize in Economic Sciences in memory of Alfred Nobel.",
        "Cinema": f"“{name}” is listed under this release year in the Best Picture awards. The Oscar ceremony followed later.",
    }
    return descriptions.get(f.id.split("-")[0], f.event)


def capsule(db, year):
    rows = (
        db.query(Fact)
        .filter_by(verified=True, year=year)
        .order_by(Fact.difficulty, Fact.category, Fact.id)
        .all()
    )
    rows.sort(
        key=lambda f: (
            f.difficulty,
            not f.id.startswith(("Story-", "IndianFilm-", "milestone-")),
            f.id.startswith("UN-"),
        )
    )
    return [
        dict(event=caption(f), url=f.source, category=NAMES[f.category]) for f in rows
    ]


def result(db, a, t, target):
    daily_stats = stats(db, a.user, t) if a.ranked_day else None
    obj = {
        "year": target,
        "title": title(a.score),
        "duration": a.duration,
        "streak": daily_stats["streak"] if daily_stats else 0,
        "global": {},
        "percentile": None,
    }
    if not a.ranked_day:
        return obj
    obj["week"] = [
        dict(day=str(day), score=daily_stats["history"].get(str(day)))
        for day in (t.date() - timedelta(days=i) for i in range(6, -1, -1))
    ]
    clause = (Attempt.ranked_day == a.date, Attempt.finished == True)
    n, total, wins, perfect, below = (
        db.query(
            func.count(Attempt.id),
            func.sum(Attempt.score),
            func.count().filter(Attempt.score > 0),
            func.count().filter(Attempt.score == 1000),
            func.count().filter(Attempt.score < a.score),
        )
        .filter(*clause)
        .one()
    )
    if n >= 20:
        obj["percentile"] = round(100 * below / n)

    def top(q, col):
        return q.group_by(col).order_by(func.count().desc(), col).first()

    miss = top(
        db.query(Guess.year).join(Attempt).filter(*clause, Guess.year != target),
        Guess.year,
    )
    cat = top(
        db.query(Clue.category)
        .join(Reveal)
        .join(Attempt, Attempt.id == Reveal.attempt)
        .filter(*clause, Reveal.pos > 0),
        Clue.category,
    )
    dist = dict(
        db.query(Attempt.misses, func.count())
        .filter(*clause, Attempt.score > 0)
        .group_by(Attempt.misses)
        .all()
    )
    obj["global"] = {
        "Games": n,
        "Average": round(total / n, 1),
        "Win rate": f"{wins/n:.0%}",
        "Perfect": f"{perfect/n:.0%}",
        "Common miss": miss[0] if miss else "—",
        "Top clue": NAMES[cat[0]] if cat else "—",
        "Wins in 1–5 guesses": " / ".join(str(dist.get(i, 0)) for i in range(5)),
    }
    return obj
