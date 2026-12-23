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

import { api, Modal } from "./ui";
import { List } from "./account";
import { Download, Share2, Users } from "lucide-react";
import { Ad, track } from "./optional";

export function Result({ g, again }: { g: GameData; again: () => void }) {
  const r = g.result!;
  const [url, U] = useState(""),
    [msg, M] = useState(""),
    [share, S] = useState(false);
  const link =
    typeof window === "undefined"
      ? ""
      : location.origin + (g.mode === "practice" ? "/practice" : "/");
  const label = g.mode === "daily" ? "#" + g.number : g.mode;
  const blocks =
    g.guesses.map((x) => (x.hint === "Correct" ? "🟩" : "🟨")).join("") +
    "⬜".repeat(5 - g.guesses.length);
  const text = [
    "Whenly " + label,
    g.score + "/1000",
    blocks,
    g.clues.length + " clues used",
    r.streak + "-day streak",
    "",
    "Can you beat me?",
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
      await navigator.share({ text });
      track("shared");
    } catch (e) {
      if ((e as Error).name !== "AbortError") await copy(text);
    }
  }
  async function challenge() {
    try {
      const c = await api("games/" + g.id + "/challenge", {});
      const path = location.origin + "/challenge/" + c.token;
      U(path);
      track("challenge_created");
      await copy(path);
    } catch (e) {
      M((e as Error).message);
    }
  }
  async function download(story: boolean) {
    const canvas = document.createElement("canvas"),
      w = (canvas.width = story ? 1080 : 1200),
      h = (canvas.height = story ? 1920 : 630),
      c = canvas.getContext("2d")!;
    await document.fonts.ready;
    c.fillStyle = "#f8f7f2";
    c.fillRect(0, 0, w, h);
    c.strokeStyle = "#21664e";
    c.lineWidth = 3;
    c.strokeRect(32, 32, w - 64, h - 64);
    c.translate(w / 2, h / 2);
    if (story) c.scale(1.25, 1.25);
    c.textAlign = "center";
    c.fillStyle = "#21664e";
    c.font = '700 68px "Fraunces Variable"';
    c.fillText("Whenly", 0, -188);
    c.font = '500 27px "IBM Plex Mono"';
    c.fillText(label, 0, -137);
    c.fillStyle = "#1c211f";
    c.font = '650 94px "Fraunces Variable"';
    c.fillText(g.score + " / 1000", 0, -28);
    for (let i = 0; i < 5; i++) {
      c.fillStyle =
        i >= g.guesses.length
          ? "#dadbd3"
          : g.guesses[i].hint === "Correct"
            ? "#21664e"
            : "#ce8942";
      c.fillRect(i * 67 - 160, 10, 53, 53);
    }
    c.fillStyle = "#21664e";
    c.font = '500 30px "DM Sans Variable"';
    c.fillText(g.clues.length + " clues · " + r.streak + "-day streak", 0, 131);
    c.fillText("Can you beat me?  " + location.host, 0, 218, 760);
    const a = document.createElement("a");
    a.download = "whenly-" + w + ".png";
    a.href = canvas.toDataURL();
    a.click();
    track("shared");
  }
  return (
    <>
      <section className="panel text-center my-4">
        <h2 className="text-3xl">{r.title}</h2>
        <strong>{g.score} / 1,000 points</strong>
        <p>
          {g.guesses.length} guesses · {g.clues.length} clues ·{" "}
          {(r.duration / 1000).toFixed(1)} s · {r.streak}-day streak
        </p>
        {g.opponent !== undefined && (
          <div className="actions mb-3">
            <b>You · {g.score}</b>
            <b>Friend · {g.opponent}</b>
          </div>
        )}
        {r.percentile != null && (
          <p>Scored above {r.percentile}% of finishers</p>
        )}
        <div className="actions">
          <button className="primary" onClick={() => S(true)}>
            <Share2 />
            Share result
          </button>
          <button className="secondary flex" onClick={challenge}>
            <Users />
            Challenge a friend
          </button>
        </div>
        {url && (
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
          <button className="primary mx-auto" onClick={again}>
            Play again
          </button>
        )}
        <small>
          Next daily in <Clock seconds={g.remaining} />
        </small>
      </section>
      <section className="panel">
        <h2>Time capsule · {r.year}</h2>
        {r.summary.map((f) => (
          <p key={f.event}>
            <a href={f.url} target="_blank" rel="noreferrer">
              {f.event}
            </a>
          </p>
        ))}
        {g.mode === "daily" && (
          <>
            <h2 className="mt-6">Daily results</h2>
            <small>
              Provisional until midnight UTC. Comparisons begin at 20 results.
            </small>
            <List data={r.global} />
          </>
        )}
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
          <pre className="mb-4 whitespace-pre-wrap">{text}</pre>
          <div className="actions">
            <button onClick={send} className="primary">
              Share
            </button>
            <button onClick={() => copy(text)}>Copy</button>
            <a href={"https://wa.me/?text=" + encodeURIComponent(text)}>
              WhatsApp
            </a>
            <a
              href={
                "https://twitter.com/intent/tweet?text=" +
                encodeURIComponent(text)
              }
            >
              X
            </a>
            {[false, true].map((s) => (
              <button
                className="secondary flex"
                key={String(s)}
                onClick={() => download(s)}
              >
                <Download />
                {s ? "1080 × 1920" : "1200 × 630"}
              </button>
            ))}
          </div>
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
  const limits = [
    [1900, 9999],
    [1900, 1949],
    [1950, 1979],
    [1980, 1999],
    [2000, 9999],
    [Number(birth), 9999],
  ];
  return (
    <section className="panel">
      <h1 className="heading">Practice</h1>
      <p>
        Play as often as you like. Your daily score and streak stay separate.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          let [low, high] = limits[range];
          play({ low, high, key: crypto.randomUUID() });
        }}
      >
        <select
          aria-label="Year range"
          value={range}
          onChange={(e) => R(+e.target.value)}
        >
          {[
            "All years",
            "1900–1949",
            "1950–1979",
            "1980–1999",
            "2000 onward",
            "In my lifetime",
          ].map((s, i) => (
            <option key={s} value={i}>
              {s}
            </option>
          ))}
        </select>
        {range === 5 && (
          <label>
            How well do you remember the world you grew up in?
            <input
              type="number"
              placeholder="Birth year"
              required
              min={1900}
              max={new Date().getFullYear() - 1}
              value={birth}
              onChange={(e) => B(e.target.value)}
            />
            <small>The year is only used to filter this round.</small>
          </label>
        )}
        <button className="primary mt-4" disabled={busy}>
          Start practice
        </button>
      </form>
    </section>
  );
}
