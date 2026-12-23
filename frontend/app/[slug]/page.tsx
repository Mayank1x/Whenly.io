import { notFound } from "next/navigation";
import { Rules } from "../ui";
import Game from "../game";
import { Board } from "../account";
import { routes, archive } from "../site";
import { Consent } from "../optional";
type Props = { params: Promise<{ slug: string }> };
export async function generateMetadata({ params }: Props) {
  const { slug } = await params;
  return {
    title:
      slug.replaceAll("-", " ").replace(/\b\w/g, (c) => c.toUpperCase()) +
      " · Whenly",
    alternates: { canonical: "/" + slug },
  };
}
export default async function Public({ params }: Props) {
  const { slug } = await params;
  if (!routes.includes(slug)) notFound();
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
      <article className="panel">
        <h1 className="heading capitalize">{slug.replaceAll("-", " ")}</h1>
        {slug === "how-to-play" && (
          <>
            <Rules />
            <h2>How to narrow the year</h2>
            <p>
              If a film has been released, its release year is still possible.
              If a prize is still ahead, exclude the prize year itself. Use the
              year assigned to an award, even when its ceremony was held later.
              For Best Picture films, use the release year listed in the awards
              table.
            </p>
            <p>
              Try a guess near the middle of the remaining interval. An extra
              clue costs less than a miss, so a category you know well may save
              points.
            </p>
          </>
        )}
        {slug === "archive" &&
          (data === null ? (
            <p>The archive is temporarily offline.</p>
          ) : data.length ? (
            data.map((x) => (
              <p key={x.date}>
                {x.date} · <a href={"/history/" + x.year}>Explore {x.year}</a>
              </p>
            ))
          ) : (
            <p>
              The first puzzle will appear here after it closes at midnight UTC.
            </p>
          ))}
        {slug === "about" && (
          <>
            <h2>You know what happened. But when?</h2>
            <p>
              Whenly is a daily history deduction game. A film, a scientific
              discovery and a football final can each give you a different
              boundary. Find the year where those boundaries meet.
            </p>
            <p>
              We check the possible years for each puzzle before scheduling it.
              You can inspect the references after playing, or flag a clue while
              you play.
            </p>
          </>
        )}
        {slug === "privacy" && (
          <>
            <p>
              A session cookie connects your browser to your games for up to 90
              days. We store guesses, revealed clues, times, scores, challenges
              and reports. Google sign-in adds a provider identifier and
              publishes a generated username with competitive results.
            </p>
            <p>
              Anyone with a private challenge link can see the challenger’s
              score. Lifetime practice sends a lower bound for selection only.
              Theme and practice identifiers stay in browser storage.
            </p>
            <p>
              Optional usage counts and advertising are off by default. Sponsors
              may receive your IP address when content loads. Sharing outside
              Whenly is governed by the destination service.
            </p>
            <Consent />
          </>
        )}
        {slug === "terms" && (
          <>
            <p>
              Play one official attempt per person each UTC day. Keep answers
              private until reset and use practice for repeat play. Automated
              submissions and attempts to manipulate rankings are prohibited.
            </p>
            <p>
              Results are provisional. A confirmed error may lead to a day being
              removed from competition for everyone. Historical references are
              provided for further reading.
            </p>
          </>
        )}
        {slug === "contact" && (
          <>
            <p>
              Select a revealed clue and choose Report clue to send a
              correction. Include a source and the date you believe is correct.
              Please leave personal details out of the report.
            </p>
            {email && <a href={"mailto:" + email}>{email}</a>}
          </>
        )}
        <p>
          <a href="/">Play today’s puzzle</a>
        </p>
      </article>
    </main>
  );
}
