import type { Fact } from "./game";
import { ExternalLink } from "lucide-react";

function Source({ fact }: { fact: Fact }) {
  return (
    <p>
      <a href={fact.url} target="_blank" rel="noreferrer">
        {fact.event}{" "}
        <ExternalLink
          className="inline"
          style={{ width: 14, height: 14 }}
          aria-hidden
        />
      </a>
    </p>
  );
}
export function TimeCapsule({ facts }: { facts: Fact[] }) {
  const highlights: Fact[] = [];
  const groups = new Map<string, Fact[]>();
  for (const fact of facts) {
    const key = fact.category || "Other events";
    if (
      highlights.length < 4 &&
      !highlights.some((x) => x.category === fact.category)
    )
      highlights.push(fact);
    else groups.set(key, [...(groups.get(key) || []), fact]);
  }
  return (
    <div className="mb-5">
      {highlights.map((f) => (
        <Source key={f.event} fact={f} />
      ))}
      {groups.size > 0 && (
        <h3 className="mt-6 mb-2 font-semibold">More from this year</h3>
      )}
      {[...groups.entries()].map(([name, items]) => (
        <details key={name}>
          <summary className="py-2 font-semibold">
            {name} · {items.length}
          </summary>
          {items.map((f) => (
            <Source key={f.event} fact={f} />
          ))}
        </details>
      ))}
    </div>
  );
}
