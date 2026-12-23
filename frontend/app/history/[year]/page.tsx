import { notFound } from "next/navigation";
import { origin } from "../../site";
import type { Fact } from "../../game";
import { Ad } from "../../optional";
export const metadata = { robots: { index: false } };
export default async function History({
  params,
}: {
  params: Promise<{ year: string }>;
}) {
  const { year } = await params;
  if (!/^\d{4}$/.test(year)) notFound();
  const r = await fetch(origin + "/api/v1/history/" + year, {
    cache: "no-store",
  });
  if (!r.ok) notFound();
  const list: Fact[] = await r.json();
  return (
    <main>
      <article className="panel">
        <h1 className="heading">What happened in {year}?</h1>
        {list.map((x) => (
          <p key={x.event}>
            <a href={x.url}>{x.event}</a>
          </p>
        ))}
        <a href="/archive">Back to archive</a>
      </article>
      <Ad />
    </main>
  );
}
