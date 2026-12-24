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
            <Rules />
            <h2>How to connect the clues</h2>
            <p>
              If one clue describes a film release and another names a World Cup
              winner, find the year both happened. A film release and an award
              win can happen in different years. Look for the event the clue
              names.
            </p>
            <p>
              An extra clue costs less than a miss, so a category you know well
              may save points.
            </p>
          </>
        )}
        {slug === "archive" &&
          (data === null ? (
            <p>The archive is temporarily offline.</p>
          ) : data.length ? (
            data.map((x) => (
              <p className="archive-row" key={x.date}>
                <time dateTime={x.date}>
                  {new Date(x.date + "T12:00:00Z").toLocaleDateString("en-US", {
                    day: "numeric",
                    month: "short",
                    year: "numeric",
                    timeZone: "UTC",
                  })}
                </time>
                <span className="rule" aria-hidden="true" />
                <a href={"/history/" + x.year}>Explore {x.year}</a>
              </p>
            ))
          ) : (
            <p>
              The first puzzle will appear here after it closes at midnight UTC.
            </p>
          ))}
        {slug === "about" && (
          <>
            <h2>Eight clues. One year.</h2>
            <p>
              Whenly is a daily history puzzle. A film premiere, a discovery and
              a football final can all point to the same year. You get five
              guesses to find it.
            </p>
            <p>
              Everyone plays the same puzzle each day. For another round, choose
              an era in <a href="/practice">Practice</a>. Your daily streak
              stays the same.
            </p>
            <p>
              We check the year of each clue before scheduling a puzzle. Browse
              the <a href="/archive">archive</a> for sources from past puzzles,
              or report a clue during play.
            </p>
          </>
        )}
        {slug === "privacy" && (
          <>
            <p>
              A session cookie connects your browser to your games for up to 90
              days. We store guesses, revealed clues, times, scores, challenges
              and reports. Google sign-in adds a provider identifier and
              publishes your leaderboard name with competitive results. You can
              replace the default name in your profile. Choose a name you’re
              comfortable sharing publicly.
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
