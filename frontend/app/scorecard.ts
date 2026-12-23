import type { GameData } from "./game";

// Only non-spoiler fields are drawn. The same bitmap is previewed and downloaded.
export async function scoreCard(g: GameData, label: string, story: boolean) {
  const canvas = document.createElement("canvas");
  const width = (canvas.width = story ? 1080 : 1200),
    height = (canvas.height = story ? 1920 : 630);
  const c = canvas.getContext("2d")!;
  await document.fonts.ready;
  const mark = new Image();
  mark.src = "/icon.svg";
  await mark.decode();
  c.fillStyle = "#124535";
  c.fillRect(0, 0, width, height);
  c.translate(width / 2, height / 2);
  if (story) c.scale(1.25, 1.25);
  const half = story ? 380 : 553,
    top = story ? -550 : -270;
  const box = (
    x: number,
    y: number,
    w: number,
    h: number,
    r: number,
    color: string,
  ) => {
    c.fillStyle = color;
    c.beginPath();
    c.roundRect(x, y, w, h, r);
    c.fill();
  };
  const line = (
    text: string,
    y: number,
    size: number,
    color: string,
    font = "DM Sans Variable",
    weight = 700,
  ) => {
    c.fillStyle = color;
    c.font = weight + " " + size + 'px "' + font + '",sans-serif';
    c.textAlign = "center";
    c.fillText(text, 0, y, half * 2 - 60);
  };
  box(-half, top, half * 2, -2 * top, 24, "#ffffff");
  c.fillStyle = "#99b8aa";
  const ticks = story ? 15 : 25;
  for (let i = -ticks; i <= ticks; i++) {
    // Leave space for the wordmark between the two halves of the ruler.
    if (Math.abs(i) < 10) continue;
    const len = i % 5 === 0 ? 28 : 12;
    c.fillRect(i * 20 - 1, top + 58 - len / 2, 2, len);
  }
  const green = "#144d3c",
    ink = "#14382f",
    rust = "#a64b22";
  c.drawImage(mark, -162, top + 31, 54, 54);
  c.save();
  c.translate(33, 0);
  line("Whenly.fun", top + 76, 46, green, "Fraunces Variable");
  c.restore();
  line(label, top + 124, 24, rust, "DM Sans Variable", 600);
  if (story) line(g.result!.title, -290, 52, green, "Fraunces Variable");
  line(
    g.score.toLocaleString("en-US"),
    story ? -86 : -9,
    story ? 176 : 126,
    ink,
    "Fraunces Variable",
  );
  line("Points out of 1,000", story ? -26 : 30, 22, green, "DM Sans Variable", 600);
  const y = story ? 48 : 54;
  for (let i = 0; i < 5; i++) {
    const hint = g.guesses[i]?.hint,
      x = (i - 2) * 78;
    box(
      x - 32,
      y,
      64,
      64,
      14,
      !hint ? "#e6e6dc" : hint === "Correct" ? green : "#f1cf91",
    );
    if (hint) {
      c.save();
      c.translate(x, 0);
      line(
        hint === "Correct" ? "✓" : hint === "Earlier" ? "↓" : "↑",
        y + 47,
        42,
        hint === "Correct" ? "#fff" : ink,
        "Arial",
      );
      c.restore();
    }
  }
  line(
    g.guesses.length +
      "/5 guesses   ·   " +
      g.clues.length +
      (g.clues.length === 1 ? " clue" : " clues"),
    story ? 188 : 161,
    28,
    ink,
  );
  if (story) line("Can you find the year?", 304, 38, rust, "Fraunces Variable");
  const sep = -top - (story ? 162 : 84);
  c.strokeStyle = "#b6bdb1";
  c.lineWidth = 2;
  c.setLineDash([9, 8]);
  c.beginPath();
  c.moveTo(-half + 30, sep);
  c.lineTo(half - 30, sep);
  c.stroke();
  line(
    story
      ? "Play at Whenly.fun"
      : g.score
        ? "Beat my score at Whenly.fun"
        : "Try this puzzle at Whenly.fun",
    -top - (story ? 65 : 31),
    story ? 40 : 30,
    green,
    "Fraunces Variable",
  );
  return canvas.toDataURL();
}
