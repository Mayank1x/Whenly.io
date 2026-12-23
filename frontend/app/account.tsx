"use client";
import { useState, useEffect } from "react";
import { api } from "./ui";
import { Clock } from "./extras";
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
          <dt>{key}</dt>
          <dd className="font-mono">{v}</dd>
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
                Google sign-in isn’t configured on this server. You can play as
                a guest.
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
      <div className="flex items-center gap-3 mb-4">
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
          .catch((e) => E(e.message)),
      220,
    );
    return () => {
      clearTimeout(t);
      keep = false;
    };
  }, [period, q, page]);
  function row(x: Row) {
    return (
      <div
        key={x.name}
        className="row border-b border-current/10 py-3 flex-wrap"
        style={{ color: x.mine ? "var(--green)" : "inherit" }}
      >
        <b>
          #{x.rank} {x.name} {x.mine && "· You"}
        </b>
        <b>{x.score} pts</b>
        <small className="w-full">
          {x.games} played · {x.average} avg · {x.misses} misses · {x.extras}{" "}
          extra clues · {(x.duration / 1000).toFixed(3)}s
        </small>
      </div>
    );
  }
  return (
    <section className="panel">
      <h1 className="heading">Leaderboard</h1>
      <div className="actions my-4">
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
      <input
        placeholder="Find a player"
        aria-label="Search public usernames"
        value={q}
        maxLength={24}
        onChange={(e) => {
          Q(e.target.value);
          N(0);
        }}
      />
      {b ? (
        <>
          <p>
            Provisional · resets in <Clock seconds={b.remaining} />
          </p>
          {b.rows.map(row)}
          {!b.rows.length && (
            <p>
              {q
                ? "No matching players."
                : "No verified players have finished in this period yet."}
            </p>
          )}
          {b.me && !b.rows.some((r) => r.mine) && row(b.me)}
          <div className="row my-4">
            <button disabled={!page} onClick={() => N(page - 1)}>
              Previous
            </button>
            {page + 1}
            <button disabled={!b.more} onClick={() => N(page + 1)}>
              Next
            </button>
          </div>
        </>
      ) : (
        <p>{error || "Loading rankings…"}</p>
      )}
      <small>
        Verified accounts only. Weekly scores include your best five games from
        Monday UTC. Monthly scores include your best 25. Ties favour fewer
        misses, then fewer extra clues, then less elapsed time.
      </small>
    </section>
  );
}
