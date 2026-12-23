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
  Menu,
  Check,
  Eclipse,
  Palette,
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
    <article className="rules">
      <p>
        Guess a year from 1900 through the current year. Everyone gets the same
        daily puzzle at midnight UTC.
      </p>
      <p>
        All eight clues describe events from the same year. Your first clue is
        free. Pick another category if you need a hint.
      </p>
      <p>
        You have five guesses. “Earlier” means go back in time. “Later” means
        try a more recent year.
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
    [theme, T] = useState("light");
  useEffect(() => T(document.documentElement.dataset.theme || "light"), []);
  const sections = ["Daily", "Practice", "Leaderboard"].map((label, i) => {
    const href = i ? "/" + label.toLowerCase() : "/";
    return (
      <a
        key={href}
        className="navlink"
        href={href}
        aria-current={path === href ? "page" : undefined}
      >
        {label}
      </a>
    );
  });
  const themes = [
    { id: "light", label: "White", icon: Sun },
    { id: "parchment", label: "Parchment", icon: Palette },
    { id: "dark", label: "Evergreen", icon: Moon },
    { id: "midnight", label: "Midnight", icon: Eclipse },
    { id: "system", label: "System", icon: Monitor },
  ];
  return (
    <>
      <header>
        <nav aria-label="Main navigation">
          <a className="logo" href="/" aria-label="Whenly.fun home">
            <img width="38" height="38" src="/icon.svg" alt="" />
            <span>
              Whenly<em>.fun</em>
            </span>
          </a>
          <div className="sections">{sections}</div>
          <div className="tools">
            {[ChartColumn, CircleHelp, Palette, UserRound].map((I, i) => {
              const l = ["Statistics", "How to play", "Appearance", "Profile"][
                i
              ];
              return (
                <button key={l} title={l} aria-label={l} onClick={() => set(l)}>
                  <I />
                </button>
              );
            })}
            <button
              className="menu-toggle"
              onClick={() => set("Menu")}
              aria-label="Menu"
            >
              <Menu />
            </button>
          </div>
        </nav>
      </header>
      {modal && (
        <Modal title={modal} close={() => set("")}>
          {modal === "Menu" ? (
            <div className="mobile-sections">{sections}</div>
          ) : modal === "Appearance" ? (
            <div className="themes">
              {themes.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  data-theme={id}
                  aria-pressed={theme === id}
                  onClick={() => {
                    T(id);
                    document.documentElement.dataset.theme = id;
                    try {
                      localStorage.theme = id;
                    } catch {}
                  }}
                >
                  <Icon />
                  {label}
                  <span className="swatches" />
                  {theme === id && <Check />}
                </button>
              ))}
            </div>
          ) : modal === "How to play" ? (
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
