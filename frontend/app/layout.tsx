import "@fontsource-variable/dm-sans/index.css";
import "@fontsource-variable/fraunces/index.css";
import "./atlas.css";
import { PlayerShell } from "./ui";
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" data-theme="light" suppressHydrationWarning>
      <body>
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{document.documentElement.dataset.theme=localStorage.theme||'light'}catch{}",
          }}
        />
        <PlayerShell>{children}</PlayerShell>
        <footer>
          <span>Whenly.fun</span>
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
const title = "Whenly.fun · Guess the year",
  description =
    "You know what happened. But when? Use historical clues to deduce the mystery year in five guesses. A new puzzle every day.";
export const metadata = {
  metadataBase: new URL(base),
  title,
  description,
  icons: { icon: "/icon.svg" },
  alternates: { canonical: "/" },
  openGraph: { title, description, type: "website" },
  twitter: { card: "summary_large_image", title, description },
};
