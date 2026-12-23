// Pen-and-ink skyline, drawn in a fixed coordinate system around the counter.
const repeat = (n: number, f: (i: number) => React.ReactNode) =>
  Array.from({ length: n }, (_, i) => <g key={i}>{f(i)}</g>);
export function Skyline() {
  return (
    <svg
      aria-hidden
      className="sky"
      viewBox="0 0 720 148"
      fill="var(--bg)"
      stroke="currentColor"
      strokeWidth=".95"
      strokeLinejoin="round"
    >
      <defs>
        <pattern id="etch" width="3" height="3" patternUnits="userSpaceOnUse">
          <path d="M0 3L3 0" strokeWidth=".7" />
        </pattern>
        <g id="tower">
          <path d="M-4 0L-2 -44H2L4 0ZM-4 -44h8l-1 -5q-3 -7 -6 0ZM0 -52v-5M-5 -29H5M-5 -14H5M0 -40V0" />
          <path d="M0 -44H2L4 0H0" fill="url(#etch)" />
        </g>
        <g id="cloud" fill="none" strokeWidth=".65">
          <path d="M0 0h83M7 -2q2-4 8-3 3-4 9-2 5-15 18-10 7 2 8 8 8-4 14 3 5-1 10 4M24 3h46M27-8q6-10 14-6M44-4h19M17-3h12" />
        </g>
      </defs>
      <g opacity=".6">
        <use href="#cloud" x="12" y="66" />
        <use href="#cloud" x="122" y="45" />
        <use href="#cloud" x="594" y="60" />
        <use href="#cloud" x="495" y="81" />
        <path
          d="M2 129L24 117 32 119 66 89 83 98 137 78 187 105 229 92V132H2M483 119L580 80 649 105 668 98 720 132H485"
          fill="url(#etch)"
        />
      </g>
      {repeat(43, (i) => {
        let x = 8 + i * 16,
          y =
            126 -
            Math.round(Math.abs(Math.sin(i * 7) * Math.sin(i * 0.27)) * 28);
        return (
          <g transform={"translate(" + x + " " + y + ")"}>
            <path d="M0 8l8-5 8 5v8H0Z M3 8v6m4-6v6m4-6v6" />
          </g>
        );
      })}
      <g transform="translate(110 0)">
        <path
          d="M-40 133Q-6 98 -2 27H2Q6 98 40 133H26Q0 94 -26 133Z"
          fill="url(#etch)"
        />
        <path
          d="M-35 133L-16 100 -6 67 0 25 6 67 16 100 35 133M0 10V28M-3 24H3V29H-3ZM-10 67H10V71H-10ZM-23 99H23V104H-23ZM-5 64L4 54 -3 46 2 39M-12 96L9 82 -6 71M12 96L-9 82 6 71M-18 105H18M-23 111H23"
          fill="none"
          strokeWidth="1.6"
        />
      </g>
      <g transform="translate(14 87)">
        <path d="M0 45L52 0 105 45Z" />
        <path d="M52 0L69 45H105Z" fill="url(#etch)" />
        {repeat(12, (i) => (
          <path
            d={`M${51 - i * 4} ${2 + i * 3.6}h${i * 2 + 2}m5 0h${i * 2}`}
            strokeWidth=".6"
          />
        ))}
      </g>
      <g transform="translate(134 68)">
        <path d="M0 64V21Q37 25 69 0L82 8V64Z" />
        <path d="M69 0V64H82V8Z" fill="url(#etch)" />
        {repeat(3, (j) => (
          <g transform={"translate(0 " + j * 14 + ")"}>
            <path d="M0 20Q34 23 69 1M0 23Q34 26 69 4" fill="none" />
            {repeat(8, (i) => (
              <path
                transform={`translate(${3 + 8 * i} ${26 - i * i * 0.27})`}
                d="M0 9V3a2.5 3 0 0 1 5 0V9Z"
                fill="url(#etch)"
              />
            ))}
          </g>
        ))}
      </g>
      <g transform="translate(553 42)">
        <path d="M-13 90V23H-16L-9 13 -6 12 0-18 6 12 9 13 16 23H13V90Z" />
        <path d="M0-24V12L13 23H7V90H13V23L6 12Z" fill="url(#etch)" />
        <circle cy="35" r="10" />
        <path d="M0 27V35L6 38M-14 46H14M-14 50H14M-13 24H13M-10 13H10M-6 10H6" />
        {repeat(7, (i) => (
          <path d={`M${-10 + i * 3} 52v38`} />
        ))}
      </g>
      <g transform="translate(634 131)">
        <path d="M-55 0V-27H55V0Z" />
        {repeat(11, (i) => (
          <path
            d="M0 0V-14Q0-18 3-20Q6-18 6-14V0Z"
            transform={`translate(${i * 10 - 53} 0)`}
            fill="url(#etch)"
          />
        ))}
        <path
          d="M-22 0V-39H22V0ZM-15 0V-21Q-15-27 0-34Q15-27 15-21V0Z"
          fillRule="evenodd"
        />
        <path d="M-12 0V-19Q-12-26 0-30Q12-26 12-19V0Z" fill="url(#etch)" />
        <path d="M-18-39C-32-60 -6-62 0-75C6-62 32-60 18-39ZM0-75V-84" />
        <path d="M0-75Q21-55 9-39H18C32-60 6-62 0-75Z" fill="url(#etch)" />
        {[-56, -25, 25, 56].map((x) => (
          <use href="#tower" key={x} x={x} />
        ))}
      </g>
      <path d="M0 133H720M24 136H174M555 136H701M55 139H118M614 139H667" />
      <g transform="translate(594 26) rotate(-12)">
        <path d="M-85 3H-18" strokeDasharray="4 3" />
        <path
          d="M-17 0L-20-6H-16L-10-1H0L-7-13H-2L9-1Q25-1 19 3H8L-3 13H-8L0 3H-13Z"
          fill="currentColor"
        />
      </g>
    </svg>
  );
}
