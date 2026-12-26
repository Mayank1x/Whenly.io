"use client";
import { useEffect, useState, useRef } from "react";
import {
  Volume2,
  VolumeX,
  Globe2,
  Cpu,
  Trophy,
  Clapperboard,
  Music2,
  Atom,
  ChartNoAxesCombined,
  Radio,
  CalendarDays,
  CircleHelp,
  ArrowRight,
  ArrowDown,
  ArrowUp,
  Check,
  Flag,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { api, Modal, Rules } from "./ui";
import { track, Ad } from "./optional";
import { Result, Practice } from "./extras";
const names = [
  "World Events",
  "Technology",
  "Sports",
  "Movies",
  "Music",
  "Science",
  "Economy",
  "Pop Culture",
];
const icons = [
  Globe2,
  Cpu,
  Trophy,
  Clapperboard,
  Music2,
  Atom,
  ChartNoAxesCombined,
  Radio,
];
export type GameData = {
  id: string;
  mode: string;
  topic?: number;
  recent?: boolean;
  ladder?: {
    stage: number;
    cleared: number[];
    categories: number[];
    available: number;
    guesses: number;
    clues: number;
  };
  date: string;
  number: number;
  max: number;
  low: number;
  high: number;
  score: number;
  remaining: number;
  clues: { category: number; text: string }[];
  guesses: { year: number; hint: string }[];
  result?: {
    week?: { day: string; score: number | null; partial?: boolean }[];
    year: number;
    title: string;
    duration: number;
    streak: number;
    percentile: number | null;
    global: Record<string, string | number>;
  };
  opponent?: number;
};
export type Fact = { event: string; url: string; category?: string };
export function Counter({ value }: { value: string }) {
  return (
    <div className="scene">
      <div
        className="counter"
        aria-label={value === "????" ? "Mystery year" : value}
      >
        {[...value].map((v, i) => (
          <div key={i + v} style={{ animationDelay: i * 32 + "ms" }}>
            {v}
          </div>
        ))}
      </div>
    </div>
  );
}
export default function Game({
  practice = false,
  categories = false,
  token = "",
}: {
  practice?: boolean;
  categories?: boolean;
  token?: string;
}) {
  const [g, G] = useState<GameData>(),
    [busy, B] = useState(false),
    [error, E] = useState(""),
    [year, Y] = useState(""),
    [index, I] = useState(0),
    [help, showHelp] = useState(false),
    [report, R] = useState(""),
    [choose, C] = useState(practice);
  const saveKey = categories ? "whenlyCategoryRound" : "sameYearPractice";
  const [recent, setRecent] = useState(true);
  const [pending, setPending] = useState<string>("");
  const [sound, setSound] = useState(false);
  const audio = useRef<AudioContext | null>(null);
  useEffect(() => {
    try {
      setSound(localStorage.getItem("whenly-sound") === "on");
    } catch {}
    return () => {
      void audio.current?.close();
      audio.current = null;
    };
  }, []);
  function prepareAudio() {
    try {
      const ctx = (audio.current ??= new AudioContext());
      if (ctx.state === "suspended") void ctx.resume().catch(() => {});
    } catch {}
  }
  function chime(notes: number[]) {
    const ctx = audio.current;
    if (!ctx || ctx.state === "closed") return;
    notes.forEach((frequency, i) => {
      const tone = ctx.createOscillator(),
        gain = ctx.createGain();
      const t = ctx.currentTime + i * 0.1;
      tone.frequency.value = frequency;
      gain.gain.setValueAtTime(0, t);
      gain.gain.linearRampToValueAtTime(0.055, t + 0.012);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.32);
      tone.connect(gain).connect(ctx.destination);
      tone.start(t);
      tone.stop(t + 0.35);
    });
  }
  const sequence = useRef(0);
  const lock = useRef(false),
    input = useRef<HTMLInputElement>(null);
  async function run(path: string, body?: object, silent = false) {
    if (lock.current) return;
    const current = ++sequence.current;
    if (sound && !silent && /\/(guess|clue)$/.test(path)) prepareAudio();
    if (!silent) lock.current = true;
    if (!silent) {
      B(true);
      setPending(path.split("/").pop() || "");
      E("");
    }
    try {
      if (g?.ladder && /\/(guess|clue|next)$/.test(path))
        body = { ...body, stage: g.ladder.stage };
      const data: GameData = await api(path, body);
      const changed = data.ladder?.stage !== g?.ladder?.stage;
      if (
        silent &&
        (current !== sequence.current ||
          lock.current ||
          data.id !== g?.id ||
          (!changed &&
            (data.clues.length < g.clues.length ||
              data.guesses.length < g.guesses.length)))
      )
        return;
      if (!silent) {
        if (path === "daily")
          track(
            data.guesses.length || data.clues.length > 1 || data.result
              ? "returning"
              : "started",
          );
        if (path === "practice") track("practice");
        if (path.startsWith("challenges/")) track("challenge_accepted");
        if (path.endsWith("/clue") && g && data.clues.length > g.clues.length) {
          track("clue");
          if (sound) chime([523, 659]);
        }
        if (
          path.endsWith("/guess") &&
          g &&
          data.guesses.length > g.guesses.length
        ) {
          track("guess");
          if (sound)
            chime(
              data.result
                ? data.score
                  ? [523, 659, 784, 1047]
                  : [330, 262, 196]
                : data.guesses.at(-1)?.hint === "Earlier"
                  ? [494, 370]
                  : [370, 494],
            );
          if (data.result) track(data.score ? "completed" : "failed");
        }
      }
      if (categories && data.topic != null) setRecent(!!data.recent);
      if (practice) {
        try {
          sessionStorage.setItem(saveKey, data.id);
        } catch {
          /* Progress still lives on the server. */
        }
      }
      if (
        changed ||
        data.id !== g?.id ||
        data.clues.length !== g.clues.length
      ) {
        I(data.clues.length - 1);
      }
      if (changed || data.id !== g?.id || (!silent && path.endsWith("/guess")))
        Y("");
      G((prev) => ({
        ...data,
        opponent:
          data.opponent ?? (prev?.id === data.id ? prev.opponent : undefined),
      }));
      C(false);
      if (
        !silent &&
        (path.endsWith("/clue") ||
          (path.endsWith("/guess") && data.result) ||
          path === "next" ||
          path.endsWith("/next") ||
          path === "practice")
      ) {
        requestAnimationFrame(() => {
          const block = document.querySelector(
            data.result ? ".panorama" : ".paper",
          );
          if (block && block.getBoundingClientRect().top < 0)
            block.scrollIntoView({ block: "start" });
        });
      }
      if (
        !silent &&
        !data.result &&
        path.endsWith("guess") &&
        window.innerWidth > 760
      )
        input.current?.focus();
    } catch (e) {
      if (!silent) E((e as Error).message);
    } finally {
      if (!silent) {
        setPending("");
        B(false);
        lock.current = false;
      }
    }
  }
  function start() {
    return run(
      token ? "challenges/" + token : practice ? "practice" : "daily",
      {},
    );
  }
  const ran = useRef(false);
  useEffect(() => {
    if (ran.current) return;
    ran.current = true;
    if (!practice) void start();
    else {
      try {
        const saved = sessionStorage.getItem(saveKey);
        if (saved) void run("games/" + saved);
      } catch {}
    }
  }, []);
  useEffect(() => {
    if (!g || choose) return;
    const sync = () => {
      if (lock.current || g.result) return;
      if (!document.hidden)
        void run(
          g.mode === "daily" && !token ? "daily" : "games/" + g.id,
          g.mode === "daily" && !token ? {} : undefined,
          true,
        );
    };

    window.addEventListener("focus", sync);
    const timer =
      g.mode === "daily" && !token
        ? setTimeout(() => location.reload(), g.remaining * 1000 + 500)
        : undefined;
    return () => {
      clearTimeout(timer);

      window.removeEventListener("focus", sync);
    };
  }, [g, choose]);
  const warning = error && (
    <div role="alert">
      {error} <button onClick={() => location.reload()}>Refresh</button>
    </div>
  );
  if (choose)
    return (
      <main className="play choose">
        <div className="desk">
          {categories ? (
            <section className="topic-picker">
              <h1>Choose a category</h1>
              <p>
                One year. Three clues from your favorite subject. Play as often
                as you like.
              </p>
              <div
                className="periods category-eras"
                role="group"
                aria-label="Year range"
              >
                <button
                  disabled={busy}
                  aria-pressed={recent}
                  aria-current={recent}
                  onClick={() => setRecent(true)}
                >
                  2000 onward
                </button>
                <button
                  disabled={busy}
                  aria-pressed={!recent}
                  aria-current={!recent}
                  onClick={() => setRecent(false)}
                >
                  All years
                </button>
              </div>
              <div className="topic-list">
                {names.map((name, k) => {
                  const Icon = icons[k];
                  return (
                    <button
                      data-topic={k}
                      disabled={busy}
                      key={name}
                      onClick={() =>
                        run("practice", {
                          key: crypto.randomUUID(),
                          topic: k,
                          low: recent ? 2000 : 1900,
                        })
                      }
                    >
                      <span>
                        <Icon />
                      </span>
                      {name}
                      <ChevronRight />
                    </button>
                  );
                })}
              </div>
              <small role="status">
                {busy
                  ? "Finding your next puzzle…"
                  : "Your daily score and streak stay the same."}
              </small>
            </section>
          ) : (
            <Practice busy={busy} play={(range) => run("practice", range)} />
          )}
          {warning}
          <Ad placement="below" />
          <Ad placement="rail" />
        </div>
      </main>
    );
  if (!g)
    return (
      <main role="status" className="play">
        <div className="desk loading-round">
          {warning || (
            <>
              <h1>Guess the year</h1>
              <div
                className="skeleton"
                id={!practice && !token ? "opening-clue" : undefined}
                suppressHydrationWarning
              >
                Loading clues…
              </div>
            </>
          )}
        </div>
      </main>
    );
  const changeMode = () => {
    sequence.current++;
    try {
      sessionStorage.removeItem(saveKey);
    } catch {}
    C(true);
    G(undefined);
    Y("");
    E("");
    I(0);
  };
  const topic = g.topic;
  const ladder = g.ladder;
  const cleared = ladder && ladder.cleared.length === ladder.stage && !g.result;
  const levels = ["Easy", "Medium", "Above medium"];
  const limit = ladder?.categories.length ?? 8;
  const clue = g.clues[index] || g.clues[0],
    Icon = icons[clue.category],
    last = g.guesses.at(-1),
    result = g.result;
  const date = new Date(g.date + "T12:00Z").toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });
  function guess() {
    if (!g) return;
    const n = Number(year);
    if (g.guesses.some((x) => x.year === n))
      return E("You already tried that year.");
    if (!/^\d{4}$/.test(year) || n < g.low || n > g.high)
      return E("Enter a year from " + g.low + " to " + g.high + ".");
    void run("games/" + g.id + "/guess", { year: n });
  }
  return (
    <main className="play">
      <div className="panorama">
        <h1>
          {topic != null
            ? names[topic] + " only"
            : g.mode === "daily"
              ? "Daily puzzle #" + g.number
              : g.mode === "practice"
                ? "Practice"
                : "Challenge"}
          <span>{date}</span>
        </h1>
        {ladder && (
          <ol className="ladder" aria-label="Daily rounds">
            {levels.map((name, i) => (
              <li
                key={name}
                aria-current={ladder.stage === i + 1 ? "step" : undefined}
                data-done={i < ladder.cleared.length}
              >
                <b>{i < ladder.cleared.length ? "✓" : i + 1}</b>
                {name}
              </li>
            ))}
          </ol>
        )}
        <h2 className="game-title">
          {cleared
            ? "Round cleared!"
            : result
              ? ladder
                ? ladder.cleared.length === 3
                  ? "All three cleared!"
                  : "The year was"
                : g.score
                  ? "You got it!"
                  : "The year was"
              : "Guess the year"}
        </h2>
        <div className="meta">
          <div className="points">
            <small>
              {result ? "Final score" : ladder ? "Total score" : "Score"}
            </small>
            <b key={g.score} aria-live="polite">
              {g.score.toLocaleString("en-US")}
            </b>
          </div>
          <Counter
            value={String(
              result?.year ||
                (year ? year.padEnd(4, "?") : last?.year) ||
                "????",
            )}
          />
          <div className="attempts">
            <small>{result || cleared ? "Guesses used" : "Guesses left"}</small>
            <b>
              {result && ladder
                ? ladder.guesses
                : result || cleared
                  ? g.guesses.length
                  : 5 - g.guesses.length}
              {!(result && ladder) && <span> / 5</span>}
            </b>
          </div>
        </div>
        {result || cleared ? (
          <div className="rule" aria-hidden="true" />
        ) : (
          <div
            className="range"
            aria-label={"Possible years from " + g.low + " to " + g.high}
          >
            <span>{g.low}</span>
            <div>
              <i
                style={{
                  left: (100 * (g.low - 1900)) / (g.max - 1900) + "%",
                  right: (100 * (g.max - g.high)) / (g.max - 1900) + "%",
                }}
              />
            </div>
            <span>{g.high}</span>
          </div>
        )}
      </div>
      <div className="desk">
        {g.opponent !== undefined && (
          <p className="text-center">Your friend scored {g.opponent} points.</p>
        )}
        {cleared && ladder ? (
          <section className="paper unlocked" role="status">
            <strong>
              +{ladder.cleared.at(-1)?.toLocaleString("en-US")} points
            </strong>
            <p>
              You solved {levels[ladder.stage - 1]} in {g.guesses.length}{" "}
              {g.guesses.length === 1 ? "guess" : "guesses"}. Your points carry
              over.
            </p>
            <button
              className="primary"
              disabled={busy}
              onClick={() => void run("games/" + g.id + "/next", {})}
            >
              {busy ? "Opening…" : "Play " + levels[ladder.stage]}{" "}
              <ArrowRight />
            </button>
          </section>
        ) : result ? (
          <Result
            g={g}
            key={g.id}
            topicName={topic != null ? names[topic] : undefined}
            again={changeMode}
            next={
              categories && topic != null
                ? () =>
                    run("practice", {
                      topic,
                      key: crypto.randomUUID(),
                      low: recent ? 2000 : 1900,
                    })
                : undefined
            }
            busy={busy}
          />
        ) : (
          <>
            <section
              className="paper"
              aria-busy={busy}
              data-topic={clue.category}
            >
              <div className="excerpt">
                <div className="row">
                  <strong>
                    <Icon aria-hidden="true" />
                    {names[clue.category]}
                  </strong>
                  <div className="clue-count">
                    {g.clues.length > 1 && (
                      <button
                        aria-label="Previous clue"
                        onClick={() =>
                          I((index + g.clues.length - 1) % g.clues.length)
                        }
                      >
                        <ChevronLeft />
                      </button>
                    )}
                    {ladder ? (
                      "+" + ladder.available + " pts"
                    ) : (
                      <>
                        Clue {index + 1} of {topic != null ? 3 : 8}
                      </>
                    )}
                    {g.clues.length > 1 && (
                      <button
                        aria-label="Next clue"
                        onClick={() => I((index + 1) % g.clues.length)}
                      >
                        <ChevronRight />
                      </button>
                    )}
                  </div>
                </div>
                <p aria-live="polite">
                  <span className="clue-reveal" key={clue.text}>
                    {clue.text}
                  </span>
                </p>
              </div>
              <div role="status" className="guess-direction">
                {pending === "clue"
                  ? "Revealing clue…"
                  : pending === "guess"
                    ? "Checking your guess…"
                    : last && (
                        <>
                          {last.hint === "Earlier" ? (
                            <ArrowDown />
                          ) : (
                            <ArrowUp />
                          )}
                          <strong className="clue-reveal" key={last.year}>
                            {last.hint}
                          </strong>{" "}
                          than {last.year}
                        </>
                      )}
              </div>
              <form
                className="guess"
                onSubmit={(e) => {
                  e.preventDefault();
                  guess();
                }}
              >
                <label className="entry">
                  <CalendarDays />
                  <input
                    ref={input}
                    aria-label="Guess the year"
                    placeholder="Enter a year"
                    value={year}
                    onChange={(e) => {
                      E("");
                      Y(e.target.value.replace(/\D/g, ""));
                    }}
                    maxLength={4}
                    inputMode="numeric"
                    autoComplete="off"
                  />
                </label>
                <button className="primary" disabled={busy}>
                  <span>
                    Guess<span className="long-label"> year</span>
                  </span>{" "}
                  <ArrowRight />
                </button>
              </form>
              {warning}
              <div className="history">
                {g.guesses.slice(0, -1).map((x) => (
                  <span key={x.year}>
                    {x.year}{" "}
                    {x.hint === "Earlier" ? <ArrowDown /> : <ArrowUp />}
                    {x.hint}
                  </span>
                ))}
              </div>
            </section>
            {topic != null ? (
              <div className="topic-reveals">
                {[0, 1, 2].map((step) => (
                  <button
                    key={step}
                    className="category"
                    data-open={step < g.clues.length}
                    aria-pressed={step === index}
                    disabled={busy || step > g.clues.length}
                    onClick={() =>
                      step < g.clues.length
                        ? I(step)
                        : run("games/" + g.id + "/clue", {
                            category: topic,
                            step,
                          })
                    }
                  >
                    <Icon />
                    <span>
                      Clue {step + 1}
                      <small>
                        {step === index
                          ? "Viewing"
                          : step < g.clues.length
                            ? "Revealed"
                            : step === g.clues.length
                              ? "−60 pts"
                              : "Locked"}
                      </small>
                    </span>
                  </button>
                ))}
              </div>
            ) : (
              <>
                <div className="row index-title">
                  <h2>
                    {g.clues.length === limit ? "Your clues" : "More clues"}
                  </h2>
                  <small>
                    {g.clues.length} of {limit} revealed
                  </small>
                </div>
                <div className="index-grid">
                  {names.map((name, k) => {
                    if (ladder && !ladder.categories.includes(k)) return null;
                    const J = icons[k],
                      pos = g.clues.findIndex((x) => x.category === k);
                    return (
                      <button
                        className="category"
                        data-topic={k}
                        data-open={pos >= 0}
                        aria-label={
                          name +
                          (pos < 0 ? ", reveal for 60 points" : ", revealed")
                        }
                        aria-pressed={k === clue.category}
                        key={name}
                        disabled={busy}
                        onClick={() =>
                          pos >= 0
                            ? I(pos)
                            : run("games/" + g.id + "/clue", { category: k })
                        }
                      >
                        <span className="topic-icon">
                          <J />
                        </span>
                        <span className="topic-text">
                          {name}
                          <small>
                            {pos < 0 ? (
                              <>−60 pts</>
                            ) : (
                              <>
                                <Check />
                                {k === clue.category ? "Viewing" : "Revealed"}
                              </>
                            )}
                          </small>
                        </span>
                      </button>
                    );
                  })}
                </div>
              </>
            )}
            {practice ? (
              <button
                className="switch-mode"
                disabled={busy}
                onClick={changeMode}
              >
                <ChevronLeft />
                {categories ? "Change category" : "Change era"}
              </button>
            ) : !token ? (
              <a className="mode-link" href="/categories">
                Play by category <ArrowRight />
              </a>
            ) : null}
            <div className="row bottom">
              <button onClick={() => showHelp(true)}>
                <CircleHelp />
                How to play
              </button>
              <button
                aria-pressed={sound}
                aria-label="Sound effects"
                onClick={() => {
                  const next = !sound;
                  setSound(next);
                  try {
                    localStorage.setItem("whenly-sound", next ? "on" : "off");
                  } catch {}
                  if (next) {
                    prepareAudio();
                    chime([523, 784]);
                  }
                }}
              >
                {sound ? <Volume2 /> : <VolumeX />}{" "}
                {sound ? "Sound on" : "Sound off"}
              </button>
              <button onClick={() => R(" ")}>
                <Flag />
                Report clue
              </button>
            </div>
          </>
        )}
        {result && warning}
        {help && (
          <Modal title="How to play" close={() => showHelp(false)}>
            <Rules />
          </Modal>
        )}
        {!result && <Ad placement="below" />}
        <Ad placement="rail" />
      </div>
      {report && (
        <Modal title={"Report · " + names[clue.category]} close={() => R("")}>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                await api("games/" + g.id + "/report", {
                  category: clue.category,
                  step: index,
                  note: report.trim(),
                });
                R("");
                E("Report received.");
              } catch (e) {
                R("");
                E((e as Error).message);
              }
            }}
          >
            <textarea
              aria-label="Correction"
              placeholder="Describe the issue"
              onChange={(e) => R(" " + e.target.value)}
              maxLength={500}
            />
            <button disabled={!report.trim()} className="primary">
              Send report
            </button>
          </form>
        </Modal>
      )}
    </main>
  );
}
