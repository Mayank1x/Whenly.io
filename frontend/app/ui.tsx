"use client";
import { useEffect, useState, useRef, ReactNode } from "react";
import { Account } from "./account";
import { usePathname } from "next/navigation";
import {
  ChartColumn,
  CircleHelp,
  UserRound,
  Sun,
  Moon,
  Monitor,
  X,
  Trophy,
} from "lucide-react";
export async function api(path: string, body?: unknown) {
  const r = await fetch("/api/v1/" + path, {
    cache: "no-store",
    ...(body === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Whenly": "1" },
          body: JSON.stringify(body),
        }),
  });
  const data = await r.json().catch(() => null);
  if (!r.ok || !data)
    throw Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Connection interrupted. Please retry.",
    );
  return data;
}
export function Modal({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog
      ref={ref}
      onCancel={close}
      aria-label={title}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <section>
        <div className="row mb-4">
          <h2>{title}</h2>
          <button aria-label="Close" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </section>
    </dialog>
  );
}
export function Rules() {
  return (
    <article>
      <p>
        Find the mystery year between 1900 and the last complete calendar year.
        Everyone gets the same daily puzzle at midnight UTC.
      </p>
      <p>
        Read your free clue. Each clue describes the world on December 31 of the
        mystery year, unless it says something happened that year.
      </p>
      <p>
        Enter a year. Earlier means try a smaller number, later means try a
        larger one. You get five guesses.
      </p>
      <p>
        Start with 1,000 points. Each extra clue costs 60 and each miss costs
        100. Run out of guesses or leave a started daily puzzle unfinished at
        reset and you score zero.
      </p>
      <p>
        Time only breaks ties. Sign in to compete publicly. Practice never
        changes your streak.
      </p>
    </article>
  );
}
export function Header() {
  const path = usePathname(),
    [modal, set] = useState(""),
    [theme, T] = useState("system");
  useEffect(() => T(document.documentElement.dataset.theme || "system"), []);
  const Icon = theme === "light" ? Sun : theme === "dark" ? Moon : Monitor;
  return (
    <>
      <header>
        <nav>
          <a className="logo" href="/">
            <img width="29" height="34" src="/icon.svg" alt="" />
            Whenly
          </a>
          {["Daily", "Practice", "Leaderboard"].map((l, i) => {
            const href = i ? "/" + l.toLowerCase() : "/";
            return (
              <a
                key={l}
                className="navlink"
                aria-label={l}
                href={href}
                aria-current={path === href ? "page" : undefined}
              >
                {i === 2 ? (
                  <>
                    <Trophy className="sm:hidden" />
                    <span className="hidden sm:inline">{l}</span>
                  </>
                ) : (
                  l
                )}
              </a>
            );
          })}
          <div className="tools">
            {[ChartColumn, CircleHelp, Icon, UserRound].map((I, i) => {
              const l = [
                "Statistics",
                "How to play",
                "Theme · " + theme,
                "Profile",
              ][i];
              return (
                <button
                  key={l}
                  title={l}
                  aria-label={l}
                  onClick={() => {
                    if (i !== 2) return set(l);
                    let v =
                      theme === "system"
                        ? "light"
                        : theme === "light"
                          ? "dark"
                          : "system";
                    T(v);
                    document.documentElement.dataset.theme = v;
                    localStorage.theme = v;
                  }}
                >
                  <I />
                </button>
              );
            })}
          </div>
        </nav>
      </header>
      {modal && (
        <Modal title={modal} close={() => set("")}>
          {modal === "How to play" ? (
            <Rules />
          ) : (
            <Profile stats={modal === "Statistics"} />
          )}
        </Modal>
      )}
    </>
  );
}
function Profile({ stats }: { stats: boolean }) {
  return <Account stats={stats} />;
}
