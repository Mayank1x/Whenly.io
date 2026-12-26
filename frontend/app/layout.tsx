import "@fontsource-variable/dm-sans/index.css";

import "./atlas.css";
import { PlayerShell } from "./ui";
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="light" suppressHydrationWarning>
      <body>
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{const t=localStorage.theme;document.documentElement.dataset.theme=t==='system'?t:t==='dark'||t==='midnight'?'dark':'light'}catch{}",
          }}
        />
        <PlayerShell>{children}</PlayerShell>
        <footer>
          <span>Whenly</span>
          {[
            "How to play",
            "Archive",
            "About",
            "Privacy",
            "Terms",
            "Contact",
          ].map((x) => (
            <a key={x} href={"/" + x.toLowerCase().replaceAll(" ", "-")}>
              {x}
            </a>
          ))}
        </footer>
      </body>
    </html>
  );
}
import { base } from "./site";
const title = "Whenly – Daily Guess the Year Game",
  description =
    "Play Whenly, a free daily history quiz. Guess three mystery years from clues about world events, music, movies and sports, or practice by category.";
export const metadata = {
  metadataBase: new URL(base),
  title,
  description,
  icons: { icon: "/icon.svg" },
  alternates: { canonical: "/" },
  openGraph: { title, description, type: "website", siteName: "Whenly", url: base },
  twitter: { card: "summary_large_image", title, description },
};
