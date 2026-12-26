import Game from "./game";
import { base } from "./site";
export default function Home() {
  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{
          __html: JSON.stringify({
            "@context": "https://schema.org",
            "@graph": [
              {
                "@type": "WebSite",
                name: "Whenly",
                url: base,
                inLanguage: "en",
                mainEntity: { "@id": base + "/#game" },
              },
              {
                "@type": "VideoGame",
                "@id": base + "/#game",
                name: "Whenly",
                url: base,
                genre: "History puzzle",
                gamePlatform: "Web browser",
                isAccessibleForFree: true,
              },
            ],
          }),
        }}
      />
      <script
        dangerouslySetInnerHTML={{
          __html: `window.whenlyDaily = fetch("/api/v1/daily", {method:"POST", cache:"no-store",headers:{"X-Whenly":"1","Content-Type":"application/json"},body:"{}"}).catch(()=>null);window.whenlyProfile=window.whenlyDaily.then(r=>r?.ok?r.clone().json():null).then(d=>{
if(d&&!d.result&&d.clues?.length){
 const display=()=>{const el=document.getElementById("opening-clue");if(el)el.textContent=d.clues[d.clues.length-1].text};
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",display,{once:true});else display()
}return d?.profile}).catch(()=>null)`,
        }}
      />
      <Game />
      <section className="game-guide" aria-labelledby="daily-guide">
        <h2 id="daily-guide">Whenly, the daily history quiz</h2>
        <p>
          Guess the year from real events. A song, a World Cup win and a space
          launch might all point to the same year. After a miss, Whenly tells
          you whether to go earlier or later.
        </p>
        <p>
          Three new rounds start at midnight UTC. See{" "}
          <a href="/how-to-play">how scoring works</a>, try a{" "}
          <a href="/practice">practice round</a> or{" "}
          <a href="/categories">play by category</a>.
        </p>
      </section>
    </>
  );
}
