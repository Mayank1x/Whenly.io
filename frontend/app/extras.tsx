"use client";
import type { GameData } from "./game";
import { useEffect, useState } from "react";
export function Clock({ seconds }: { seconds: number }) {
  const [s, S] = useState(seconds);
  useEffect(() => {
    const end = Date.now() + seconds * 1000;
    const t = setInterval(
      () => S(Math.max(0, Math.ceil((end - Date.now()) / 1000))),
      1000,
    );
    return () => clearInterval(t);
  }, [seconds]);
  return (
    <span style={{ fontFamily: "var(--mono)" }}>
      {[Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60]
        .map((n) => String(n).padStart(2, "0"))
        .join(":")}
    </span>
  );
}

import { api, Modal, JoinPrompt } from "./ui";

import {
  Download,
  Share2,
  Users,
  Check,
  Compass,
  ArrowRight,
  ArrowUp,
  ArrowDown,
  Clock3,
  Trophy,
  Copy,
  MessageCircle,
} from "lucide-react";
import { Ad, track } from "./optional";

export function Result({
  g,
  again,
  topicName,
  next,
  busy,
}: {
  g: GameData;
  again: () => void;
  topicName?: string;
  next?: () => void;
  busy: boolean;
}) {
  const r = g.result!;
  const [url, U] = useState(""),
    [msg, M] = useState(""),
    [share, S] = useState(false),
    [preparing, setPreparing] = useState(false);
  const [cards, setCards] = useState<string[]>([]);
  const [rank, setRank] = useState<{ rank: number; players: number }>();
  useEffect(() => {
    if (g.mode !== "daily" || g.date !== new Date().toISOString().slice(0, 10))
      return;
    let live = true;
    api("board?period=daily", {})
      .then((b) => {
        if (live && b.me) setRank(b.me);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [g.id, g.mode, g.date]);
  const link =
    url || (typeof window === "undefined" ? "" : location.origin + "/");
  const label = topicName
    ? topicName + " only"
    : g.mode === "daily"
      ? "Daily #" + g.number
      : g.mode === "practice"
        ? "Practice"
        : "Challenge";
  useEffect(() => {
    if (!share || cards.length) return;
    let live = true;
    import("./scorecard")
      .then(({ scoreCard }) =>
        Promise.all([scoreCard(g, label, false), scoreCard(g, label, true)]),
      )
      .then((images) => {
        if (live) setCards(images);
      })
      .catch(() => {
        if (live) M("Image unavailable. You can still share the text.");
      });
    return () => {
      live = false;
    };
  }, [share, cards.length, g.id, label]);
  const blocks =
    g.guesses
      .map((x) =>
        x.hint === "Correct" ? "🟩" : x.hint === "Earlier" ? "⬇️" : "⬆️",
      )
      .join("") + "⬜".repeat(5 - g.guesses.length);
  const text = [
    "Whenly · " + label,
    g.ladder
      ? g.score.toLocaleString("en-US") +
        "/3,000 points · " +
        g.ladder.cleared.length +
        "/3 rounds"
      : g.score.toLocaleString("en-US") +
        "/1,000 points · " +
        g.guesses.length +
        "/5 guesses",
    g.ladder
      ? ["Easy", "Medium", "Above medium"]
          .map((label, i) => label + " " + (g.ladder!.cleared[i] ?? "—"))
          .join(" · ")
      : blocks,
    ...(rank ? ["Daily rank #" + rank.rank] : []),
    (g.ladder?.clues ?? g.clues.length) +
      ((g.ladder?.clues ?? g.clues.length) === 1
        ? " clue used"
        : " clues used"),
    ...(g.mode === "daily" && r.streak ? [r.streak + "-day streak"] : []),
    "",
    g.score === (g.ladder ? 3000 : 1000)
      ? "Can you match my perfect score?"
      : g.score
        ? "Can you beat my score?"
        : "Can you find the year?",
    link,
  ].join("\n");
  async function copy(s: string) {
    try {
      await navigator.clipboard.writeText(s);
      M("Copied.");
      track("shared");
    } catch {
      M(s);
    }
  }
  async function send() {
    if (!navigator.share) return copy(text);
    try {
      if (cards[0] && navigator.canShare) {
        const image = new File(
          [await (await fetch(cards[0])).blob()],
          "whenly.png",
          { type: "image/png" },
        );
        if (navigator.canShare({ files: [image] })) {
          await navigator.share({ files: [image], text });
          track("shared");
          return;
        }
      }
      await navigator.share({ text });
      track("shared");
    } catch (e) {
      if ((e as Error).name !== "AbortError") await copy(text);
    }
  }
  async function challenge(openShare = false) {
    setPreparing(true);
    M("");
    try {
      if (url) {
        if (openShare) S(true);
        else await copy(url);
        return;
      }
      const c = await api("games/" + g.id + "/challenge", {});
      const path = location.origin + "/challenge/" + c.token;
      U(path);
      track("challenge_created");
      if (openShare) S(true);
      else await copy(path);
    } catch (e) {
      M((e as Error).message);
    } finally {
      setPreparing(false);
    }
  }
  function download(story: boolean) {
    const a = document.createElement("a");
    a.download = story ? "whenly-1080.png" : "whenly-1200.png";
    a.href = cards[story ? 1 : 0];
    a.click();
    track("shared");
  }
  return (
    <>
      <section
        className="panel result text-center my-4"
        data-win={g.ladder ? g.ladder.cleared.length === 3 : !!g.score}
      >
        <div className="eyebrow">
          {g.ladder
            ? "Daily score"
            : g.score
              ? "Year discovered"
              : "Puzzle closed"}
        </div>
        <h2 className="heading">{r.title}</h2>
        {g.mode === "daily" && (
          <a className="my-place" href="/leaderboard">
            <Trophy />{" "}
            {rank ? "Daily rank #" + rank.rank : "View daily leaderboard"}{" "}
            <ArrowRight />
          </a>
        )}
        <dl className="results-grid">
          {[
            [
              "Clues",
              g.ladder?.clues ?? g.clues.length + (topicName ? "/3" : "/8"),
            ],
            ["Time", (r.duration / 1000).toFixed(1) + "s"],
            g.mode === "daily"
              ? ["Daily streak", r.streak]
              : [
                  "Misses",
                  g.guesses.filter((x) => x.hint !== "Correct").length,
                ],
          ].map(([label, v]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
        {g.opponent !== undefined && (
          <div className="actions mb-3">
            <b>You · {g.score}</b>
            <b>Friend · {g.opponent}</b>
          </div>
        )}
        {r.percentile != null && (
          <p>Scored above {r.percentile}% of finishers</p>
        )}
        {g.ladder ? (
          <div className="round-summary">
            {["Easy", "Medium", "Above medium"].map((label, i) => (
              <div key={label}>
                {label}
                <b>
                  {g.ladder!.cleared[i] ??
                    (g.ladder!.stage === i + 1 ? "0" : "—")}
                </b>
              </div>
            ))}
          </div>
        ) : (
          <div className="trail" aria-label="Guess history">
            {Array.from({ length: 5 }, (_, i) => {
              const hint = g.guesses[i]?.hint;
              return (
                <span key={i} data-hint={hint} aria-label={hint || "Unused"}>
                  {hint === "Correct" ? (
                    <Check />
                  ) : hint === "Earlier" ? (
                    <ArrowDown />
                  ) : hint === "Later" ? (
                    <ArrowUp />
                  ) : (
                    ""
                  )}
                </span>
              );
            })}
          </div>
        )}
        <div className="actions">
          <button
            className="primary"
            disabled={preparing}
            onClick={() => challenge(true)}
          >
            <Share2 />
            Share result
          </button>
          <button
            className="secondary flex"
            disabled={preparing}
            onClick={() => challenge()}
          >
            <Users />
            Challenge a friend
          </button>
        </div>
        {url && !share && (
          <input
            readOnly
            aria-label="Challenge link"
            onFocus={(e) => e.target.select()}
            value={url}
          />
        )}
        {!share && (
          <p className="break-all" role="status">
            {msg}
          </p>
        )}
        {g.mode === "practice" && (
          <button className="replay" onClick={again}>
            Play again
          </button>
        )}
        {topicName && (
          <div className="next-mode">
            {next && (
              <button disabled={busy} className="primary" onClick={next}>
                {busy ? "Loading…" : "Next " + topicName + " round"}{" "}
                <ArrowRight />
              </button>
            )}
            {next ? (
              <button className="replay" onClick={again}>
                All categories
              </button>
            ) : (
              <a href="/categories">Play by category</a>
            )}
          </div>
        )}
        {g.mode === "daily" && r.week && (
          <section className="week">
            <h3>
              {r.streak > 0
                ? r.streak + " day" + (r.streak === 1 ? "" : "s") + " in a row"
                : "Your last 7 days"}
            </h3>
            <div>
              {r.week.map((d) => (
                <span
                  key={d.day}
                  title={d.day + " · " + (d.score ?? "No game")}
                >
                  <small>
                    {new Date(d.day + "T12:00Z").toLocaleDateString("en-US", {
                      weekday: "short",
                      timeZone: "UTC",
                    })}
                  </small>
                  <b data-won={!!d.score && !d.partial}>
                    {d.partial ? (
                      "◐"
                    ) : d.score ? (
                      <Check />
                    ) : d.score === 0 ? (
                      "×"
                    ) : (
                      "–"
                    )}
                  </b>
                </span>
              ))}
            </div>
            <a href="/categories">
              Keep playing by category <ArrowRight />
            </a>
          </section>
        )}
        <JoinPrompt />
        <small className="next-game">
          <Clock3 />
          Next daily in <Clock seconds={g.remaining} />
        </small>
      </section>
      <Ad />
      {share && (
        <Modal
          title="Share without spoilers"
          close={() => {
            S(false);
            M("");
          }}
        >
          {cards[0] && (
            <img
              src={cards[0]}
              className="card-preview"
              alt={
                label +
                " · " +
                g.score +
                " points · " +
                (g.ladder?.guesses ?? g.guesses.length) +
                " guesses"
              }
            />
          )}

          <p className="share-copy">
            Your score and challenge link are ready. The year stays hidden.
          </p>
          <div className="share-buttons">
            <button onClick={send} className="primary">
              <Share2 /> Share
            </button>
            <button onClick={() => copy(text)}>
              <Copy /> Copy result
            </button>
            <a href={"https://wa.me/?text=" + encodeURIComponent(text)}>
              <MessageCircle /> WhatsApp
            </a>
            <a
              href={
                "https://twitter.com/intent/tweet?text=" +
                encodeURIComponent(text)
              }
            >
              Post on X
            </a>
            {[false, true].map((s) => (
              <button
                className="secondary flex"
                aria-label={s ? "1080 × 1920" : "1200 × 630"}
                key={String(s)}
                disabled={!cards.length}
                onClick={() => download(s)}
              >
                <Download />
                <span>
                  {s ? "Story" : "Score card"}
                  <small>{s ? "1080 × 1920" : "1200 × 630"}</small>
                </span>
              </button>
            ))}
          </div>
          <button className="copy-challenge" onClick={() => copy(link)}>
            <Users /> Copy challenge link
          </button>
          <p className="break-all" role="status">
            {msg}
          </p>
        </Modal>
      )}
    </>
  );
}
export function Practice({
  play,
  busy,
}: {
  play: (r: object) => void;
  busy: boolean;
}) {
  const [range, R] = useState(0),
    [birth, B] = useState("");
  const currentYear = new Date().getUTCFullYear();
  const limits = [
    [1900, 9999],
    [1900, 1949],
    [1950, 1979],
    [1980, 1999],
    [2000, 9999],
    [Number(birth), 9999],
  ];
  const [low, high] = limits[range];
  const validStart = Number.isInteger(low) && low >= 1900 && low <= currentYear;
  return (
    <section className="panel practice">
      <div className="eyebrow">
        <Compass /> Practice mode
      </div>
      <h1 className="heading">Choose an era</h1>
      <p>
        Choose a time period and guess the year. Practice as often as you like
        without changing your daily streak.
      </p>
      <div className="era-scale" aria-hidden="true">
        <span>{validStart ? low : "—"}</span>
        <span className="rule" />
        <span>{Math.min(high, currentYear)}</span>
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!validStart) return;
          play({ low, high, key: crypto.randomUUID() });
        }}
      >
        <fieldset className="eras">
          <legend className="sr-only">Year range</legend>
          {[
            "All years",
            "1900–1949",
            "1950–1979",
            "1980–1999",
            "2000 onward",
            "In my lifetime",
          ].map((s, i) => (
            <label key={s}>
              <input
                type="radio"
                name="era"
                value={i}
                checked={range === i}
                onChange={() => R(i)}
              />
              <span>
                {s}
                {i === range && <Check />}
              </span>
            </label>
          ))}
        </fieldset>
        {range === 5 && (
          <label>
            Birth year
            <input
              type="number"
              placeholder="Birth year"
              required
              min={1900}
              max={currentYear}
              value={birth}
              onChange={(e) => B(e.target.value)}
            />
            <small>Only events from your birth year onward</small>
          </label>
        )}
        <button className="primary mt-4" disabled={busy}>
          Start practice <ArrowRight />
        </button>
      </form>
    </section>
  );
}
