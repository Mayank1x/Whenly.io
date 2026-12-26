"use client";
import {
  createContext,
  useContext,
  useEffect,
  useState,
  useRef,
  ReactNode,
} from "react";
import { Account } from "./account";
import { usePathname } from "next/navigation";
import {
  ChartColumn,
  CircleHelp,
  Sun,
  Moon,
  Monitor,
  X,
  Menu,
  Check,
  Palette,
} from "lucide-react";
export async function api(path: string, body?: unknown) {
  const early = window as Window & { whenlyDaily?: Promise<Response | null> };
  const pending = path === "daily" ? early.whenlyDaily : undefined;
  if (pending) delete early.whenlyDaily;
  const r =
    (await pending) ??
    (await fetch("/api/v1/" + path, {
      cache: "no-store",
      ...(body === undefined
        ? {}
        : {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-Whenly": "1" },
            body: JSON.stringify(body),
          }),
    }));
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
        All clues come from one year. Daily and Practice offer eight subjects.
        In Categories, pick one subject and get three clues just about it.
      </p>
      <p>
        You have five guesses. “Earlier” means go back in time. “Later” means
        try a more recent year. After a miss you’ll also get an era hint.
      </p>
      <p>
        Start with 1,000 points. Each extra clue costs 60 and each miss costs
        100. Run out of guesses or leave a started daily puzzle unfinished at
        reset and you score zero.
      </p>
      <p>
        Time only breaks ties. Sign in to compete publicly. Practice and
        Categories never change your streak.
      </p>
    </article>
  );
}
type Identity = {
  name: string;
  verified: boolean;
  needsName: boolean;
  google: boolean;
};
const PlayerContext = createContext<{
  player?: Identity;
  update: (player: Identity) => void;
  open: (section: string) => void;
} | null>(null);
export function usePlayer() {
  return useContext(PlayerContext)!;
}
export function Avatar({ name }: { name: string }) {
  const parts = name.split(/[_ ]+|(?=[A-Z][a-z])/).filter(Boolean);
  return (
    <span aria-hidden className="player-avatar">
      {(parts.length > 1
        ? parts[0][0] + parts[1][0]
        : name.slice(0, 2)
      ).toUpperCase()}
    </span>
  );
}
export function JoinPrompt() {
  const { player, open } = usePlayer();
  if (!player?.google || player.verified) return null;
  return (
    <div className="join-invite">
      <button onClick={() => open("Profile")}>
        Sign in to join the daily leaderboard
      </button>
    </div>
  );
}
export function PlayerShell({ children }: { children: ReactNode }) {
  const [player, update] = useState<Identity>();

  const path = usePathname(),
    [modal, set] = useState(""),
    [theme, T] = useState("light");
  useEffect(() => T(document.documentElement.dataset.theme || "light"), []);
  useEffect(() => {
    let active = true;
    const initial = (
      window as Window & { whenlyProfile?: Promise<Identity | null> }
    ).whenlyProfile;
    (initial
      ? initial.then((user) => user || api("identity"))
      : api("identity")
    )
      .then((data) => {
        if (!active) return;
        update((previous) => previous ?? data);
        if (location.hash === "#choose-name" && data.verified) {
          window.history.replaceState(
            null,
            "",
            location.pathname + location.search,
          );
          if (data.needsName) set("Profile");
        }
      })
      .catch(() => {
        /* The profile dialog retries on demand. */
      });
    return () => {
      active = false;
    };
  }, []);
  const sections = ["Daily", "Categories", "Practice", "Leaderboard"].map(
    (label, i) => {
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
    },
  );
  const themes = [
    { id: "light", label: "White", icon: Sun },
    { id: "dark", label: "Black", icon: Moon },
    { id: "system", label: "System", icon: Monitor },
  ];
  return (
    <PlayerContext.Provider value={{ player, update, open: set }}>
      <header>
        <nav aria-label="Main navigation">
          <a className="logo" href="/" aria-label="Whenly home">
            <img width="38" height="38" src="/icon.svg" alt="" />
            <span>Whenly</span>
          </a>
          <div className="sections">{sections}</div>
          <div className="tools">
            {[ChartColumn, CircleHelp, Palette].map((I, i) => {
              const l = ["Statistics", "How to play", "Appearance"][i];
              return (
                <button key={l} title={l} aria-label={l} onClick={() => set(l)}>
                  <I />
                </button>
              );
            })}
            <button
              className="player-button"
              data-member={!!player?.verified}
              title="Profile"
              onClick={() => set("Profile")}
            >
              {player?.verified ? (
                <>
                  <Avatar name={player.name} />
                  <span className="sr-only">Profile</span>
                </>
              ) : player?.google === false ? (
                "Profile"
              ) : (
                "Sign in"
              )}
            </button>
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
      {children}
      {modal && (
        <Modal title={modal} close={() => set("")}>
          {modal === "Menu" ? (
            <div className="mobile-sections">
              {sections}
              <button className="menu-help" onClick={() => set("How to play")}>
                How to play
              </button>
            </div>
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
            <Account stats={modal === "Statistics"} />
          )}
        </Modal>
      )}
    </PlayerContext.Provider>
  );
}
