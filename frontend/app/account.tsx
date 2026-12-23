"use client";
import { useState, useEffect } from "react";
import { api } from "./ui";
import { Clock } from "./extras";
import { Trophy, Search, ChevronLeft, ChevronRight } from "lucide-react";
type Values = Record<string, number | string>;
type Profile = {
  verified: boolean;
  name: string;
  google: boolean;
  rank: string;
  played: number;
  awards: string[];
  history: Record<string, number>;
  distribution: Values;
};
export function List({ data }: { data: Values }) {
  return (
    <dl>
      {Object.entries(data).map(([key, v]) => (
        <div key={key} className="row py-1 border-b border-current/10 gap-2">
          <dt>
            {key === "guesses"
              ? "Average guesses"
              : key === "clues"
                ? "Average clues"
                : key.replace(/([a-z])([A-Z])/g, "$1 $2")}
          </dt>
          <dd className="font-mono">
            {v}
            {key === "winRate" ? "%" : ""}
          </dd>
        </div>
      ))}
    </dl>
  );
}
export function Account({ stats }: { stats: boolean }) {
  const [x, X] = useState<Profile>(),
    [msg, M] = useState("Loading…");
  useEffect(() => {
    api(stats ? "stats" : "profile", {})
      .then(X)
      .catch((e) => M(e.message));
  }, [stats]);
  if (!x) return <p>{msg}</p>;
  if (!stats)
    return (
      <article>
        <h2>{x.name}</h2>
        {x.verified ? (
          <button
            className="secondary"
            onClick={async () => {
              await api("logout", {});
              location.href = "/";
            }}
          >
            Sign out
          </button>
        ) : (
          <>
            <p>
              Guest progress lives with this browser session. Sign in for public
              rankings. An existing account’s attempt takes priority over
              today’s guest attempt.
            </p>
            {x.google ? (
              <a href="/api/v1/login">Continue with Google</a>
            ) : (
              <small>
                Sign-in is currently unavailable. You can keep playing as a
                guest.
              </small>
            )}
          </>
        )}
      </article>
    );
  const {
    rank,
    played,
    awards,
    history,
    distribution,
    verified,
    name,
    google,
    ...data
  } = x;
  const tier = [
    "Unranked",
    "Bronze",
    "Silver",
    "Gold",
    "Platinum",
    "Diamond",
    "Master",
    "Grandmaster",
  ].indexOf(rank);
  const days = Object.keys(history);
  return (
    <>
      <div className="rank-header flex items-center gap-3 mb-4">
        <svg
          aria-hidden
          viewBox="0 0 40 48"
          style={{ width: 44, height: 48, color: "var(--green)" }}
        >
          <path
            d="M3 3H37V29L20 45 3 29Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="3"
          />
          {Array.from({ length: tier }, (_, i) => (
            <path
              d={`M9 ${8 + i * 4}l11 6 11-6`}
              key={i}
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            />
          ))}
        </svg>
        <h2>
          {rank} {played < 10 && <small>{played}/10 games</small>}
        </h2>
      </div>
      <List data={{ played, ...data }} />
      <h2 className="mt-5">Guess distribution</h2>
      <List data={distribution} />
      <h2 className="mt-5">Daily activity</h2>
      <div className="grid grid-cols-7 gap-1 my-3">
        {Array.from({ length: 35 }, (_, i) => {
          let d = new Date(Date.now() - (34 - i) * 86400000)
            .toISOString()
            .slice(0, 10);
          return (
            <span
              key={d}
              title={d + " · " + (history[d] ?? "No game")}
              className="text-center text-xs p-1 rounded"
              style={{
                background: history[d]
                  ? "var(--green)"
                  : history[d] === 0
                    ? "var(--rust)"
                    : "var(--line)",
                color: d in history ? "var(--bg)" : "inherit",
              }}
            >
              {d.slice(-2)}
            </span>
          );
        })}
      </div>
      {days.length ? (
        <details>
          <summary>Score history</summary>
          <List data={history} />
        </details>
      ) : (
        <p>Finish a daily puzzle to see your scores.</p>
      )}
      <p>{awards.join(" · ")}</p>
    </>
  );
}
type Row = {
  name: string;
  score: number;
  games: number;
  average: number;
  rank: number;
  mine: boolean;
  misses: number;
  extras: number;
  duration: number;
};
export function Board() {
  const [period, P] = useState("daily"),
    [page, N] = useState(0),
    [q, Q] = useState(""),
    [error, E] = useState(""),
    [b, B] = useState<{
      rows: Row[];
      me?: Row;
      personal?: Omit<Row, "rank">;
      players?: number;
      remaining: number;
      more: boolean;
    }>();
  useEffect(() => {
    let keep = true;
    B(undefined);
    E("");
    const t = setTimeout(
      () =>
        api(
          "board?period=" +
            period +
            "&page=" +
            page +
            "&search=" +
            encodeURIComponent(q),
          {},
        )
          .then((x) => {
            if (keep) B(x);
          })
          .catch((e) => {
            if (keep) E(e.message);
          }),
      220,
    );
    return () => {
      clearTimeout(t);
      keep = false;
    };
  }, [period, q, page]);
  function row(x: Row) {
    return (
      <div key={x.name} className="standing" data-mine={x.mine}>
        <span
          className="place"
          data-place={x.rank}
          aria-label={"Rank " + x.rank}
        >
          {x.rank <= 3 && <Trophy />}#{x.rank}
        </span>
        <div>
          <b>
            {x.name}
            {x.mine && <em> You</em>}
          </b>
          <small>
            {period === "daily"
              ? x.misses + " missed · " + x.extras + " extra clues"
              : x.games + " counted · " + x.average + " avg"}{" "}
            · {(x.duration / 1000).toFixed(1)}s
          </small>
        </div>
        <strong>
          {x.score.toLocaleString("en-US")}
          <small>pts</small>
        </strong>
      </div>
    );
  }
  return (
    <section className="panel board">
      <div className="eyebrow">Global rankings</div>
      <h1 className="heading">Leaderboard</h1>
      <div className="periods">
        {["daily", "weekly", "monthly"].map((p) => (
          <button
            className="capitalize"
            key={p}
            onClick={() => {
              N(0);
              P(p);
            }}
            aria-current={p === period}
          >
            {p}
          </button>
        ))}
      </div>
      {b && (b.me || b.personal) && (
        <div className="standing-summary">
          <div>
            <small>
              {b.me ? "Your " + period + " rank" : "Your private score"}
            </small>
            <b>{b.me ? "#" + b.me.rank + " of " + b.players : "Guest"}</b>
          </div>
          <div>
            <small>Points</small>
            <b>{(b.me || b.personal)!.score.toLocaleString("en-US")}</b>
          </div>
          <div>
            <small>Games counted</small>
            <b>{(b.me || b.personal)!.games}</b>
          </div>
        </div>
      )}
      <label className="entry">
        <Search />
        <input
          placeholder="Search players"
          aria-label="Search public usernames"
          value={q}
          maxLength={24}
          onChange={(e) => {
            Q(e.target.value);
            N(0);
          }}
        />
      </label>
      {b ? (
        <>
          <p className="reset">
            {b.players != null && (
              <span>
                {b.players} ranked {b.players === 1 ? "player" : "players"}
              </span>
            )}
            <span>
              Resets in <Clock seconds={b.remaining} />
            </span>
          </p>
          {b.rows.map(row)}
          {!b.rows.length && (
            <div className="empty">
              <Trophy />
              <p>
                {q ? "No players match your search" : "No ranked scores yet"}
              </p>
              {!q && (
                <a className="primary" href="/">
                  Play today’s puzzle
                </a>
              )}
            </div>
          )}

          {(page > 0 || b.more) && (
            <div className="row my-4">
              <button disabled={!page} onClick={() => N(page - 1)}>
                <ChevronLeft />
                Previous
              </button>
              {page + 1}
              <button disabled={!b.more} onClick={() => N(page + 1)}>
                Next
                <ChevronRight />
              </button>
            </div>
          )}
        </>
      ) : (
        <p>{error || "Loading rankings…"}</p>
      )}
      <small>
        Only verified accounts appear publicly.{" "}
        {period === "daily"
          ? "Today’s daily puzzle counts."
          : period === "weekly"
            ? "Your best five daily games since Monday UTC count."
            : "Your best 25 daily games this month count."}{" "}
        Ties favour fewer misses, then fewer extra clues, then less time.
      </small>
    </section>
  );
}
