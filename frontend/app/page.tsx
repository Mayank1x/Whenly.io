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
          __html: `window.whenlyDaily = fetch("/api/v1/daily", {method:"POST", cache:"no-store",headers:{"X-Whenly":"1","Content-Type":"application/json"},body:"{}"}).catch(()=>null);window.whenlyProfile=window.whenlyDaily.then(r=>r?.ok?r.clone().json():null).then(d=>{
if(d&&!d.result&&d.clues?.length){
 const display=()=>{const el=document.getElementById("opening-clue");if(el)el.textContent=d.clues[d.clues.length-1].text};
 if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",display,{once:true});else display()
}return d?.profile}).catch(()=>null)`,
        }}
      />
      <Game />
    </>
  );
}
