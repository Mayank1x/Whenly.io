import Game from "./game";
export default function Home() {
  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify({
            "@context": "https://schema.org",
            "@type": "VideoGame",
            name: "Whenly",
            genre: "History puzzle",
            gamePlatform: "Web browser",
            isAccessibleForFree: true,
          }),
        }}
      />
      <script
        dangerouslySetInnerHTML={{
          __html: `window.whenlyDaily = fetch("/api/v1/daily", {method:"POST", cache:"no-store",headers:{"X-Whenly":"1","Content-Type":"application/json"},body:"{}"}).catch(()=>null);window.whenlyProfile=window.whenlyDaily.then(r=>r?.ok?r.clone().json():null).then(d=>d?.profile).catch(()=>null)`,
        }}
      />
      <Game />
    </>
  );
}
