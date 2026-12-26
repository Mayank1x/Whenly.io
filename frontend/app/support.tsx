"use client";
import { useState } from "react";
import { api } from "./ui";

export function ContactForm() {
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [reference, setReference] = useState("");
  if (reference)
    return (
      <div className="guide" role="status">
        <strong>Message received</strong>
        <p>Keep this reference for follow-up: {reference}</p>
      </div>
    );
  return (
    <form
      className="inbox"
      onSubmit={async (e) => {
        e.preventDefault();
        if (busy) return;
        const fields = new FormData(e.currentTarget);
        const message = String(fields.get("message")).trim();
        if (message.length < 10) {
          setError("Please include at least 10 characters of detail.");
          return;
        }
        setBusy(true);
        setError("");
        try {
          const result = await api("contact", {
            topic: fields.get("topic"),
            message,
            reply_to: String(fields.get("email")).trim() || null,
          });
          setReference(result.reference);
        } catch (err) {
          setError(err instanceof Error ? err.message : "Please try again.");
        } finally {
          setBusy(false);
        }
      }}
    >
      <label>
        Topic
        <select name="topic">
          <option>Feedback</option>
          <option>Bug</option>
          <option>Clue correction</option>
          <option>Account or privacy</option>
        </select>
      </label>
      <label>
        Message
        <textarea
          name="message"
          required
          minLength={10}
          maxLength={1500}
          placeholder="What happened? Include the puzzle date if relevant."
        />
      </label>
      <label>
        Reply email (optional)
        <input
          type="email"
          name="email"
          autoComplete="email"
          maxLength={254}
          pattern=".+@.+[.].+"
          placeholder="you@example.com"
        />
      </label>
      <small>
        Leave out passwords and sensitive details. See how we handle your
        message in our <a href="/privacy">privacy policy</a>.
      </small>
      {error && <div role="alert">{error}</div>}
      <button type="submit" className="primary" disabled={busy}>
        {busy ? "Sending…" : "Send message"}
      </button>
    </form>
  );
}

export function ArchiveList({
  rows,
}: {
  rows: { date: string; year: number; years?: number[] }[];
}) {
  const [query, search] = useState(""),
    [limit, show] = useState(12);
  const dates = new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });
  const label = (d: string) => dates.format(new Date(d + "T12:00:00Z"));
  const matches = rows.filter((r) =>
    (r.date + " " + label(r.date) + " " + (r.years || [r.year]).join(" "))
      .toLowerCase()
      .includes(query.trim().toLowerCase()),
  );
  return (
    <>
      <label className="archive-filter">
        Find a puzzle
        <input
          type="search"
          value={query}
          onChange={(e) => {
            search(e.target.value);
            show(12);
          }}
          placeholder="Search by date or answer year"
        />
      </label>
      <div className="archive-list">
        {matches.slice(0, limit).map((r) => (
          <div key={r.date} className="archive-entry">
            <time dateTime={r.date}>{label(r.date)}</time>
            <span>
              {(r.years || [r.year]).map((y) => (
                <a key={y} href={"/history/" + y}>
                  {y} →{" "}
                </a>
              ))}
            </span>
          </div>
        ))}
      </div>
      {!matches.length && (
        <p>
          No puzzles found.{" "}
          <button className="archive-more" onClick={() => search("")}>
            Clear search
          </button>
        </p>
      )}
      {matches.length > limit && (
        <button className="archive-more" onClick={() => show(limit + 12)}>
          Show older puzzles
        </button>
      )}
    </>
  );
}
