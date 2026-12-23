"use client";
import { useEffect, useState, useRef } from "react";
import { motion, useReducedMotion } from "motion/react";
import {
  Globe2,
  Cpu,
  Trophy,
  Clapperboard,
  Music2,
  Atom,
  ChartNoAxesCombined,
  Radio,
  Star,
  Heart,
  CalendarDays,
  ArrowRight,
  ArrowDown,
  ArrowUp,
  Check,
  Flag,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { api, Modal } from "./ui";
import { track } from "./optional";
import { Skyline } from "./skyline";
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
    year: number;
    title: string;
    duration: number;
    streak: number;
    percentile: number | null;
    summary: Fact[];
    global: Record<string, string | number>;
  };
  opponent?: number;
};
export type Fact = { event: string; url: string };
export function Counter({ value }: { value: string }) {
  const reduced = useReducedMotion();
  return (
    <div className="scene">
      <Skyline />
      <div
        className="counter"
        aria-label={value === "????" ? "Mystery year" : value}
      >
        {[...value].map((v, i) => (
          <motion.div
            key={i + value}
            initial={reduced ? false : { rotateX: 75 }}
            animate={{ rotateX: 0 }}
            transition={{ duration: 0.21, delay: i * 0.045 }}
          >
            {v}
          </motion.div>
        ))}
      </div>
    </div>
  );
}
export default function Game({
  practice = false,
  token = "",
}: {
  practice?: boolean;
  token?: string;
}) {
  const [g, G] = useState<GameData>(),
    [busy, B] = useState(false),
    [error, E] = useState(""),
    [year, Y] = useState(""),
    [index, I] = useState(0),
    [report, R] = useState(""),
    [choose, C] = useState(practice);
  const lock = useRef(false),
    input = useRef<HTMLInputElement>(null);
  async function run(path: string, body?: object, silent = false) {
    if (lock.current) return;
    lock.current = true;
    if (!silent) {
      B(true);
      E("");
    }
    try {
      const data: GameData = await api(path, body);
      if (!silent) {
        if (path === "daily")
          track(
            data.guesses.length || data.clues.length > 1 || data.result
              ? "returning"
              : "started",
          );
        if (path === "practice") track("practice");
        if (path.startsWith("challenges/")) track("challenge_accepted");
        if (path.endsWith("/clue") && g && data.clues.length > g.clues.length)
          track("clue");
        if (
          path.endsWith("/guess") &&
          g &&
          data.guesses.length > g.guesses.length
        ) {
          track("guess");
          if (data.result) track(data.score ? "completed" : "failed");
        }
      }
      if (practice) sessionStorage.practice = data.id;
      if (
        !silent ||
        data.id !== g?.id ||
        data.clues.length !== g.clues.length
      ) {
        I(data.clues.length - 1);
        if (!path.endsWith("/clue")) Y("");
      }
      G((prev) => ({
        ...data,
        opponent:
          data.opponent ?? (prev?.id === data.id ? prev.opponent : undefined),
      }));
      C(false);
      if (!silent && !data.result && path.endsWith("guess"))
        input.current?.focus();
    } catch (e) {
      E((e as Error).message);
    } finally {
      B(false);
      lock.current = false;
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
    else if (sessionStorage.practice)
      void run("games/" + sessionStorage.practice);
  }, []);
  useEffect(() => {
    if (!g || choose) return;
    const sync = () => {
      if (!document.hidden)
        void run(
          g.mode === "daily" && !token ? "daily" : "games/" + g.id,
          g.mode === "daily" && !token ? {} : undefined,
          true,
        );
    };
    const interval = setInterval(sync, 30000);
    window.addEventListener("focus", sync);
    const timer =
      g.mode === "daily" && !token
        ? setTimeout(() => location.reload(), g.remaining * 1000 + 500)
        : undefined;
    return () => {
      clearTimeout(timer);
      clearInterval(interval);
      window.removeEventListener("focus", sync);
    };
  }, [g, choose]);
  const warning = error && (
    <div role="alert">
      {error}{" "}
      <button
        onClick={() => (g ? location.reload() : practice ? C(true) : start())}
      >
        Refresh
      </button>
    </div>
  );
  if (choose)
    return (
      <main>
        <Practice busy={busy} play={(range) => run("practice", range)} />
        {warning}
      </main>
    );
  if (!g)
    return (
      <main role="status">
        <Counter value="????" />
        {warning || "Opening the puzzle…"}
      </main>
    );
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
    <main>
      <div className="row meta">
        <div className="flex items-center gap-2">
          <CalendarDays />
          <h1>
            {g.mode === "daily"
              ? "Daily #" + g.number
              : g.mode === "practice"
                ? "Practice"
                : "Challenge"}
          </h1>
          <span>{date}</span>
        </div>
        <div className="flex items-center">
          <b key={g.score} aria-live="polite">
            <Star fill="currentColor" />
            {g.score.toLocaleString("en-US")} <small>pts</small>
          </b>
          <div
            className="hearts"
            role="img"
            aria-label={5 - g.guesses.length + " guesses left"}
          >
            {Array.from({ length: 5 }, (_, i) => (
              <Heart
                key={i}
                fill="currentColor"
                opacity={i < 5 - g.guesses.length ? 1 : 0.18}
              />
            ))}
          </div>
        </div>
      </div>
      {g.opponent !== undefined && (
        <p className="text-center">Your friend scored {g.opponent} points.</p>
      )}
      <Counter value={String(result?.year || last?.year || "????")} />
      {result ? (
        <Result
          g={g}
          again={() => {
            sessionStorage.removeItem("practice");
            C(true);
            G(undefined);
          }}
        />
      ) : (
        <>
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
          <section className="paper" aria-live="polite">
            <div className="row">
              <strong>
                <Icon />
                {names[clue.category]}
              </strong>
              <div className="flex items-center gap-2">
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
                Clue {index + 1} / 8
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
            <p>{clue.text}</p>
          </section>
          <form
            className="guess"
            onSubmit={(e) => {
              e.preventDefault();
              guess();
            }}
          >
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
            <button className="primary" disabled={busy}>
              Guess <ArrowRight />
            </button>
          </form>
          {warning}
          <div aria-live="polite" className="history">
            {g.guesses.map((x) => (
              <span key={x.year}>
                {x.year} {x.hint === "Earlier" ? <ArrowDown /> : <ArrowUp />}
                {x.hint}
              </span>
            ))}
          </div>
          <div className="row mt-6 mb-3">
            <h2>Clue index</h2>
            <small>{g.clues.length} of 8 revealed</small>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {names.map((name, k) => {
              const J = icons[k],
                pos = g.clues.findIndex((x) => x.category === k);
              return (
                <button
                  className="category"
                  aria-label={
                    name + (pos < 0 ? ", unlock for 60 points" : ", revealed")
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
                  <J />
                  {name}
                  {pos < 0 ? <small>−60</small> : <Check />}
                </button>
              );
            })}
          </div>
          <div className="row bottom">
            <small>Each extra clue costs 60 points.</small>
            <button onClick={() => R(" ")}>
              <Flag />
              Report clue
            </button>
          </div>
        </>
      )}
      {report && (
        <Modal title={"Report · " + names[clue.category]} close={() => R("")}>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              try {
                await api("games/" + g.id + "/report", {
                  category: clue.category,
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
