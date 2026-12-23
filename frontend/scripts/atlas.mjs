// Natural Earth land outlines via world-atlas, rendered locally in a period chart style.
import { createRequire } from "node:module";
import { writeFileSync } from "node:fs";
import { feature } from "topojson-client";
const world = createRequire(import.meta.url)("world-atlas/land-110m.json");
const land = feature(world, world.objects.land).features[0].geometry
  .coordinates;
const rep = (n, f) => Array.from({ length: n }, (_, i) => f(i)).join("");
const map = land
  .flatMap((poly) =>
    poly.map((ring) =>
      ring.length < 6
        ? ""
        : "M" +
          ring
            .map(([x, y]) =>
              [(800 + x * 4.6).toFixed(1), (361 - y * 4.25).toFixed(1)].join(
                ",",
              ),
            )
            .join("L") +
          "Z",
    ),
  )
  .join("");
const compass = `<g transform="translate(230 332) rotate(-12)" fill="none" stroke="currentColor">
${[29, 34, 58, 60, 75, 79].map((r) => `<circle r="${r}"/>`).join("")}
${rep(120, (i) => `<path transform="rotate(${i * 3})" d="M0-75v${i % 5 ? 4 : 9}"/>`)}
${[41, 61, 92].map((s, j) => rep(8 / (j === 2 ? 2 : 1), (i) => `<g transform="rotate(${i * (j === 2 ? 90 : 45) + [22.5, 0, 0][j]})"><path d="M0 0L-9 -8 0 -${s} 9 -8Z" fill="#fbf5e3"/><path d="M0 0V-${s}L9 -8Z" fill="currentColor"/></g>`)).join("")}
<circle r="8" fill="#fcf5de"/><circle r="4" fill="currentColor"/>
<g stroke="none" fill="currentColor" text-anchor="middle" font-family="Georgia" font-size="18"><text y="-101">N</text><text y="116">S</text><text x="109" y="7">E</text><text x="-109" y="7">W</text></g></g>`;
const ship = `<g transform="translate(1410 337) rotate(5)" stroke="currentColor" stroke-width="1.6" fill="none">
<path d="M-110 24L-63 65H57L88 39 83 23 45 27 40 37H-77Z" fill="url(#ink)"/>
<path d="M-80 39L78 40M-70 47H77M-64 54H69M-63 60H61M-58 36L-112 10M-44 36V-65L-88 20M13 36V-101L-40-46M14-100L65-41M68 28V-58L89 11"/>
${rep(12, (i) => `<circle cx="${i * 11 - 53}" cy="51" r="2"/>`)}
${[
  [-44, -45, 39],
  [13, -78, 54],
  [65, -37, 27],
]
  .map(
    ([x, y, w]) => `<g transform="translate(${x} ${y})">
<path d="M0 -15Q-7 -23-27 -18L-18 -14 -28 -10Q-8 -14 0 -5Z" fill="currentColor"/>
${rep(2, (i) => `<g transform="translate(0 ${i * (w - 2)})"><path d="M-${w / 2}-3H${w / 2} Q${w * 0.96} ${w * 0.48} ${w * 0.6} ${w - 6} Q0 ${w - 13} -${w * 0.68} ${w} Q-${w * 0.87} ${w * 0.55} -${w / 2}-3Z" fill="#fbf5e3"/>${rep(6, (n) => `<path stroke-width=".8" d="M${n * 3 - w / 2} 0q-9 15 -5 ${w - 9}"/>`)}<path d="M-${w * 0.64} -3h${w * 1.28}"/></g>`)}
</g>`,
  )
  .join("")}
${rep(16, (i) => `<path d="M${-105 + i * 13} ${68 + (i % 3) * 5}l${20 + (i % 5) * 6} 0"/>`)}
</g>`;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="760" viewBox="0 0 1600 760" color="#836339">
<defs>
<pattern id="ink" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 4L4 0" stroke="currentColor" stroke-width=".9"/></pattern>
<pattern id="grid" width="80" height="80" patternUnits="userSpaceOnUse"><path d="M80 0H0V80" fill="none" stroke="currentColor"/></pattern>
<path id="land" d="${map}"/>
</defs>
<rect width="1600" height="760" fill="url(#grid)" opacity=".38"/>
<g fill="none" stroke="currentColor" opacity=".32">
${rep(16, (i) => `<path transform="rotate(${i * 22.5} 230 332)" d="M230 332h1750"/>`)}
${rep(12, (i) => `<path transform="rotate(${i * 30} 1420 560)" d="M1420 560h1750"/>`)}
</g>
<g fill="none" stroke="currentColor" stroke-linejoin="round">
<use href="#land" stroke-width="10" opacity=".10"/>
<use href="#land" stroke-width="5" opacity=".19"/>
<use href="#land" stroke-width="1.5" fill="url(#ink)" opacity=".74"/></g>
<path d="M-20 476Q35 435 130 507T355 418T553 368M1080 350Q1234 167 1298 375T1630 412" fill="none" stroke="currentColor" stroke-dasharray="7 7" stroke-width="2"/>
${compass}${ship}</svg>`;
writeFileSync(new URL("../public/atlas.svg", import.meta.url), svg);
