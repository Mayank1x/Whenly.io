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
      <Game />
    </>
  );
}
