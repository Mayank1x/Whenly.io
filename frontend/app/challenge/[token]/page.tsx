import Game from "../../game";
export const metadata = { robots: { index: false }, referrer: "no-referrer" };
export default async function Invite({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  return <Game token={/^[a-f0-9]{32}$/.test(token) ? token : "invalid"} />;
}
