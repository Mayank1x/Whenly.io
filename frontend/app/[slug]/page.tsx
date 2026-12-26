import { notFound } from "next/navigation";
import { ArchiveList, ContactForm } from "../support";
import Game from "../game";
import { Board } from "../account";
import { routes, archive } from "../site";
import { Consent } from "../optional";
type Props = { params: Promise<{ slug: string }> };
const pages: Record<string, [string, string]> = {
  practice: ["Guess the Year Practice", "Choose a year range and play unlimited history trivia rounds with mixed clues. Practice without affecting your daily streak."],
  categories: ["History Quiz by Category", "Guess the year using three clues from one subject. Choose sports, movies, music, science, technology, pop culture, the economy or world events."],
  leaderboard: ["Daily Leaderboard", "Compare your daily Whenly score with other players. See who solved the three mystery years with the most points."],
  "how-to-play": ["How to Play Whenly", "Learn how to guess the year, use earlier and later hints, earn up to 3,000 points and keep your daily streak going."],
  archive: ["Daily History Quiz Archive", "Explore past Whenly puzzles by date and revisit the events behind each mystery year."],
  about: ["About Whenly", "Discover how Whenly turns real events into a daily guess the year game and where the historical clues come from."],
  privacy: ["Privacy Policy", "Learn what Whenly stores about your gameplay and account, and manage your privacy choices."],
  terms: ["Terms of Use", "Read the rules for playing Whenly and participating in the public leaderboard."],
  contact: ["Contact Whenly", "Report an incorrect clue, flag a technical problem or send feedback about the daily history quiz."],
};
export async function generateMetadata({ params }: Props) {
  const { slug } = await params;
  if (!Object.hasOwn(pages, slug)) notFound();
  const [label, description] = pages[slug];
  const title = label.endsWith("Whenly") ? label : label + " | Whenly";
  return {
    title,
    description,
    openGraph: { title, description, siteName: "Whenly", url: "/" + slug, type: "website" },
    twitter: { title, description, card: "summary_large_image" },
    alternates: { canonical: "/" + slug },
  };
}
export default async function Public({ params }: Props) {
  const { slug } = await params;
  if (!routes.includes(slug)) notFound();
  if (slug === "categories") return <Game practice categories />;
  if (slug === "practice") return <Game practice />;
  if (slug === "leaderboard")
    return (
      <main>
        <Board />
      </main>
    );
  const data = slug === "archive" ? await archive() : [];
  const email = process.env.CONTACT_EMAIL;
  return (
    <main>
      <article className="panel editorial">
        <h1 className="heading">
          {slug === "how-to-play"
            ? "How to play"
            : slug[0].toUpperCase() + slug.slice(1)}
        </h1>
        <div className="rule" aria-hidden="true" />
        {slug === "how-to-play" && (
          <>
            <p className="intro">
              Today’s game has three different years. Solve Easy, Medium and
              Hard in order. Each round gives you five guesses and a
              free clue.
            </p>
            <h2>Play a round</h2>
            <p>
              Enter a four-digit year in the range shown. If you see{" "}
              <strong>Earlier</strong>, go back in time. If you see{" "}
              <strong>Later</strong>, try a more recent year. The range narrows
              after a miss.
            </p>
            <div className="guide">
              <strong>Example round</strong>
              <p>
                The first clue mentions the first Moon landing. You guess 1972
                and see “Earlier”.
              </p>
              <p>
                You reveal a music clue about Woodstock. Both events happened in{" "}
                <strong>1969</strong>.
              </p>
            </div>
            <h2>How scoring works</h2>
            <p>
              Start at zero and earn up to 1,000 points per solved round. A
              wrong guess reduces the round by 100 points. An extra clue costs
              60. The example above earns 840 points. A perfect day earns 3,000.
            </p>
            <p>
              After five misses in one round, or at the midnight UTC reset, the
              game ends. You keep your earned points. Solve all three rounds for
              a daily win and a streak day.
            </p>
            <h2>Choose a mode</h2>
            <p>
              <a href="/">Daily</a> gives everyone the same puzzle at midnight
              UTC. Solve it on consecutive days to build a streak. Sign in to
              join the <a href="/leaderboard">leaderboard</a>. Time breaks ties.
            </p>
            <p>
              <a href="/practice">Practice</a> mixes eight subjects within your
              selected range. In <a href="/categories">Categories</a>, all three
              clues come from the subject you pick. Replay either mode without
              affecting your daily streak.
            </p>
          </>
        )}
        {slug === "archive" && (
          <>
            <p className="intro">
              Browse the last 365 completed daily puzzles. Each answer links to
              events and sources from that year.
            </p>
            {data === null ? (
              <p>
                We couldn’t load past puzzles. <a href="/archive">Try again</a>
              </p>
            ) : data.length ? (
              <ArchiveList rows={data} />
            ) : (
              <p>
                The first answer appears after midnight UTC. Try a{" "}
                <a href="/practice">practice round</a> while you wait.
              </p>
            )}
          </>
        )}
        {slug === "about" && (
          <>
            <p className="intro">
              Whenly is a daily history game about the surprising things that
              happened in the same year.
            </p>
            <h2>One year, different memories</h2>
            <p>
              You might remember a World Cup final while a friend remembers a
              song. Whenly gives you both a way into the same puzzle. Compare
              scores without giving away the answer.
            </p>
            <h2>Where the clues come from</h2>
            <p>
              Our collection spans eight subjects from 1900 onward. We compile
              events from published records and reference pages, then group them
              by year. The <a href="/archive">archive</a> links to sources for
              past years.
            </p>
            <p>
              Dates can vary by country or event. A movie premiere and an awards
              ceremony, for example, may fall in different years. If a clue
              seems wrong, choose Report clue in the game or{" "}
              <a href="/contact">send a correction</a>.
            </p>
            <h2>Play your way</h2>
            <p>
              You can play as a guest. Sign in with Google to keep a profile
              across devices and compete on the daily leaderboard. Prefer a
              single subject? <a href="/categories">Pick a category</a>.
            </p>
          </>
        )}
        {slug === "privacy" && (
          <>
            <p className="intro">
              You can play as a guest. Google sign-in is optional and lets you
              appear on public leaderboards.
            </p>
            <h2>Games and accounts</h2>
            <p>
              We store a player ID, guesses, revealed clues, game times, scores,
              challenges and reports to resume games, calculate rankings and
              investigate errors. Google sign-in checks that your email is
              verified and links your Google account identifier to your player
              profile.
            </p>
            <p>
              Your leaderboard name and competitive results are public when you
              sign in. Choose a display name you’re comfortable sharing. Anyone
              with a challenge link can see the challenger’s score.
            </p>
            <h2>On your device</h2>
            <p>
              A session cookie keeps you connected for up to 90 days. A
              temporary cookie helps complete sign-in. Your browser stores
              appearance and sound preferences and remembers practice rounds in
              the current tab. Clearing site data can break access to guest
              progress. It does not erase stored results.
            </p>
            <h2>Services and optional features</h2>
            <p>
              Vercel hosts the game and API. Supabase stores game data. These
              services process requests to run the game. Google handles sign-in
              if you choose it. External links and sharing apps have their own
              privacy policies.
            </p>
            <p>
              Optional usage counts and sponsor content are off by default.
              Where available, enabling sponsor content allows the provider to
              receive connection information such as your IP address.
            </p>
            <Consent />
            <h2>Messages and privacy requests</h2>
            <p>
              We store contact messages with your player ID, time, topic and any
              reply email you provide. Messages are private. To ask about your
              data or request deletion, <a href="/contact">contact us</a> from
              the relevant account and choose Account or privacy. Include a
              reply email if you need a response.
            </p>
          </>
        )}
        {slug === "terms" && (
          <>
            <p className="intro">
              Whenly is a shared daily game. These rules help keep scores fair
              and the answer a surprise.
            </p>
            <h2>Fair play</h2>
            <p>
              Play one official round per person per UTC day. Use{" "}
              <a href="/practice">Practice</a> or{" "}
              <a href="/categories">Categories</a> for repeat play. Keep the
              answer private until midnight UTC. You can share your score card
              at any time.
            </p>
            <p>
              Play your own rounds. Automated submissions, multiple accounts to
              gain extra guesses, interference with the service and manipulation
              of rankings are prohibited.
            </p>
            <h2>Profiles and messages</h2>
            <p>
              Choose a respectful display name. Avoid impersonation, harassment,
              spam and posting anyone’s personal details. Keep your sign-in
              secure and sign out on shared devices.
            </p>
            <h2>Results and corrections</h2>
            <p>
              Scores are provisional. A confirmed error may remove a day from
              competition for everyone. Clues summarize historical events and
              may contain mistakes. Please{" "}
              <a href="/contact">report a problem</a> with a source when
              possible.
            </p>
            <h2>Availability and data</h2>
            <p>
              Maintenance or outages may interrupt games and affect streaks.
              Read the <a href="/privacy">privacy policy</a> for details on
              accounts, game records and contact messages.
            </p>
          </>
        )}
        {slug === "contact" && (
          <>
            <p className="intro">
              Send feedback, report a bug or ask about your account. For a clue
              correction, include the event, year and a source if you have one.
            </p>
            <ContactForm />
            {email && (
              <p>
                Prefer email? <a href={"mailto:" + email}>{email}</a>
              </p>
            )}
          </>
        )}
        <div className="back-game">
          <a href="/">Play today’s puzzle →</a>
        </div>
      </article>
    </main>
  );
}
