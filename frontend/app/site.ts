const productionHost = process.env.VERCEL_PROJECT_PRODUCTION_URL;
export const base =
  process.env.SITE_URL ||
  (productionHost ? "https://" + productionHost : "http://localhost:3217");
export const origin =
  process.env.API_ORIGIN ||
  (process.env.VERCEL === "1" ? base : "http://127.0.0.1:8317");
export const routes = [
  "",
  "practice",
  "categories",
  "leaderboard",
  "how-to-play",
  "archive",
  "about",
  "privacy",
  "terms",
  "contact",
];
export async function archive(): Promise<
  { date: string; year: number }[] | null
> {
  try {
    const r = await fetch(origin + "/api/v1/archive", { cache: "no-store" });
    return r.ok ? r.json() : null;
  } catch {
    return null;
  }
}
