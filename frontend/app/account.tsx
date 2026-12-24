"use client";
import { useState, useEffect } from "react";
import { api, usePlayer, Avatar, JoinPrompt } from "./ui";
import { Clock } from "./extras";
import {
  Share2,
  Trophy,
  Search,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
type Values = Record<string, number | string>;
type Profile = {
  verified: boolean;
  name: string;
  google: boolean;
  won: number;
  streak: number;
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
function PlayerProfile() {
  const { player, update, open } = usePlayer();
  const [loaded, ready] = useState(false),
    [editing, edit] = useState(false),
    [name, setName] = useState("");
  const [message, report] = useState(""),
    [busy, pending] = useState(false),
    [summary, setSummary] = useState<Profile>(),
    [rank, setRank] = useState<number | null>();
  useEffect(() => {
    let active = true;
    api("profile", {})
      .then((data) => {
        if (!active) return;
        update(data);
        ready(true);
        edit(data.needsName);
        setName(data.needsName ? "" : data.name);
        if (data.verified) {
          api("stats", {})
            .then((x) => {
              if (active) setSummary(x);
            })
            .catch(() => {
              if (active) report("Statistics unavailable. Try again later.");
            });
          api("board?period=daily", {})
            .then((x) => {
              if (active) setRank(x.me?.rank ?? null);
            })
            .catch(() => {
              if (active) setRank(undefined);
            });
        }
      })
      .catch((e) => {
        if (active) report(e.message);
      });
    return () => {
      active = false;
    };
  }, [update]);
  if (!loaded || !player)
    return <p role="status">{message || "Loading profile…"}</p>;
  if (!player.verified)
    return (
      <div className="guest-card">
        <h3>Guest player</h3>
        <p>
          Sign in to save your progress across devices and join the daily
          leaderboard.
        </p>
        {player.google ? (
          <a className="google-login" href="/api/v1/login">
            <img src="/google-g.png" width="20" height="20" alt="" />
            Continue with Google
          </a>
        ) : (
          <small>
            Sign-in is unavailable. You can keep playing as a guest.
          </small>
        )}
        <small>
          If you’ve already played today on your account, that attempt takes
          priority.
        </small>
      </div>
    );
  return (
    <div className="member-card">
      <div className="member-id">
        <Avatar name={player.name} />
        <div>
          <h3>{player.name}</h3>
          {!editing && (
            <button
              onClick={() => {
                edit(true);
                report("");
                setName(player.needsName ? "" : player.name);
              }}
            >
              {player.needsName ? "Choose username" : "Edit username"}
            </button>
          )}
        </div>
      </div>
      {editing && (
        <form
          className="name-editor"
          onSubmit={async (e) => {
            e.preventDefault();
            pending(true);
            report("");
            try {
              const data = await api("profile/name", { name });
              update(data);
              edit(false);
              report("Username saved");
            } catch (e) {
              report((e as Error).message);
            } finally {
              pending(false);
            }
          }}
        >
          <label htmlFor="public-name">Leaderboard username</label>
          <input
            id="public-name"
            autoComplete="off"
            autoCapitalize="none"
            spellCheck={false}
            aria-describedby="naming"
            value={name}
            placeholder="e.g. TimeScout"
            onChange={(e) => {
              setName(e.target.value);
              report("");
            }}
            required
            minLength={3}
            maxLength={20}
          />
          <small id="naming">
            Visible to everyone. Use 3–20 letters, numbers or underscores. Start
            with a letter.
          </small>
          <div className="name-actions">
            <button className="primary" disabled={busy}>
              {busy ? "Saving…" : "Save username"}
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => {
                edit(false);
                report("");
              }}
            >
              {player.needsName ? "Later" : "Cancel"}
            </button>
          </div>
        </form>
      )}
      {message && <p role="status">{message}</p>}
      {summary && (
        <>
          <dl className="player-summary">
            {Object.entries({
              Played: summary.played,
              Wins: summary.won,
              Streak: summary.streak,
              "Daily rank": rank ? "#" + rank : "—",
            }).map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
          <div>
            <strong>Achievements</strong>
            {summary.awards.length ? (
              <ul>
                {summary.awards.map((a) => (
                  <li key={a}>
                    <Trophy />
                    {a}
                  </li>
                ))}
              </ul>
            ) : (
              <small>Win a daily puzzle to earn your first achievement.</small>
            )}
          </div>
        </>
      )}
      <div className="member-links">
        <button onClick={() => open("Statistics")}>View statistics</button>
        <button
          disabled={busy}
          onClick={async () => {
            pending(true);
            try {
              await api("logout", {});
              location.href = "/";
            } catch (e) {
              report((e as Error).message);
              pending(false);
            }
          }}
        >
          Sign out
        </button>
      </div>
    </div>
  );
}
export function Account({ stats }: { stats: boolean }) {
  return stats ? <Statistics /> : <PlayerProfile />;
}
function Statistics() {
  const [x, X] = useState<Profile>(),
    [msg, M] = useState("Loading…");
  useEffect(() => {
    api("stats", {})
      .then(X)
      .catch((e) => M(e.message));
  }, []);
  if (!x) return <p>{msg}</p>;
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
  const { player } = usePlayer();
  const [notice, notify] = useState("");
  async function shareRank() {
    if (!b?.me) return;
    const text =
      "Whenly · " +
      period +
      " leaderboard\n#" +
      b.me.rank +
      " of " +
      b.players +
      " · " +
      b.me.score.toLocaleString("en-US") +
      " points\nThink you can beat me? " +
      location.origin +
      "/leaderboard";
    try {
      if (navigator.share) await navigator.share({ text });
      else {
        await navigator.clipboard.writeText(text);
        notify("Rank copied");
      }
    } catch (e) {
      if ((e as Error).name !== "AbortError") notify(text);
    }
  }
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
  }, [period, q, page, player?.verified ? player.name : ""]);
  function row(x: Row) {
    return (
      <div
        key={x.name}
        className="standing"
        data-top={x.rank <= 3 ? x.rank : undefined}
        data-mine={x.mine}
      >
        <span
          className="place"
          data-place={x.rank}
          aria-label={"Rank " + x.rank}
        >
          {x.rank <= 3 && <Trophy />}#{x.rank}
        </span>
        <div className="board-player">
          <Avatar name={x.name} />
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
      <h1 className="heading">Leaderboard</h1>
      <p className="board-intro">See how your daily scores compare.</p>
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
      {b?.me && (
        <div className="rank-share">
          <button onClick={shareRank}>
            <Share2 /> Share my rank
          </button>
          <small role="status">{notice}</small>
        </div>
      )}
      {b?.personal && <JoinPrompt />}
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
          {b.rows.length > 0 && (
            <div className="board-labels">
              <span>Rank</span>
              <span>Player</span>
              <span>Points</span>
            </div>
          )}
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
