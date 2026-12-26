import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
const baseURL = "http://localhost:3217";
const dir = "../.cache/audit";
await mkdir(dir, { recursive: true });
const browser = await chromium.launch({
  channel:
    process.env.BROWSER_CHANNEL ||
    (process.platform === "win32" ? "msedge" : "chromium"),
});
const errors = [];
const watch = (p) => {
  p.setDefaultTimeout(15000);
  p.on("pageerror", (e) => errors.push(e.message));
  p.on("response", (r) => {
    if (r.status() >= 400)
      errors.push(r.status() + " " + new URL(r.url()).pathname);
  });
};
const snap = async (p, name) => {
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(420);
  const nav = await p.evaluate(() => ({
    rows: new Set(
      [...document.querySelectorAll(".navlink")].map(
        (e) => e.getBoundingClientRect().top,
      ),
    ).size,
    overlap:
      document.querySelector(".logo").getBoundingClientRect().right >
      document.querySelector(".tools").getBoundingClientRect().left,
  }));
  if (nav.rows !== 1 || nav.overlap)
    errors.push("Header " + name + JSON.stringify(nav));
  const over = await p.evaluate(() => [
    document.documentElement.scrollWidth - innerWidth,
    ...[
      ...document.querySelectorAll(
        "button,.topic-text,.paper,.entry,.navlink,dialog[open]",
      ),
    ]
      .filter((e) => e.scrollWidth > e.clientWidth + 3)
      .map((e) => e.className + ":" + e.textContent.slice(0, 20)),
  ]);
  console.log(name, over);
  if (over.length > 1 || over[0] > 1) errors.push("Overflow " + name);
  await p.screenshot({ path: dir + "/" + name + ".png", fullPage: true });
};
try {
  const page = await browser.newPage({
    baseURL,
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
  });
  watch(page);
  const button = (name) => page.getByRole("button", { name, exact: true });
  const guestIdentity = {
    verified: false,
    google: true,
    name: "Guest player",
    needsName: false,
  };
  await page.route("**/api/v1/identity", (r) =>
    r.fulfill({ json: guestIdentity }),
  );
  await page.route("**/api/v1/profile", async (r) => {
    // Keep the real session cookie while simulating a configured Google client.
    const response = await r.fetch();
    await r.fulfill({
      response,
      json: { ...(await response.json()), google: true },
    });
  });
  await page.goto("/categories");
  await snap(page, "categories");
  await button("Sports").click();
  await page.locator(".paper").waitFor();
  for (const i of [1, 2]) {
    await page.locator(".topic-reveals button").nth(i).click();
    await page.locator(".topic-reveals [data-open=true]").nth(i).waitFor();
    assert.equal(await page.locator(".excerpt strong").innerText(), "Sports");
  }
  await page.reload();
  await page.locator(".topic-reveals [data-open=true]").nth(2).waitFor();
  await snap(page, "sports");
  assert.equal(await page.locator(".range span").first().innerText(), "2000");
  await button("Change category").click();
  await button("All years").click();
  await button("Music").click();
  await page.locator(".paper").waitFor();
  assert.equal(await page.locator(".excerpt strong").innerText(), "Music");
  assert.equal(await page.locator(".range span").first().innerText(), "1900");
  await page.goto("/practice");
  await page.locator(".eras span").last().click();
  await page
    .getByPlaceholder("Birth year")
    .fill(String(new Date().getUTCFullYear()));
  await snap(page, "eras");
  await button("Start practice").click();
  await page.locator(".paper").waitFor();
  await snap(page, "mobile");
  for (const name of ["Statistics", "Profile", "How to play"]) {
    if (name === "How to play") {
      await button("Menu").click();
      await page.locator("dialog .menu-help").click();
    } else if (name === "Profile") await page.locator(".player-button").click();
    else await button(name).first().click();
    await page.locator("dialog[open]").waitFor();
    await snap(page, name.toLowerCase().replaceAll(" ", "-") + "-dialog");
    await page.keyboard.press("Escape");
  }
  await button("Menu").click();
  assert.equal(await page.locator("dialog .navlink").count(), 4);
  await page.keyboard.press("Escape");
  const opening = await page.locator(".clue-reveal").first().innerText();
  const points = () =>
    page
      .locator(".points b")
      .innerText()
      .then((v) => Number(v.replace(/[^0-9]/g, "")));
  assert.equal(await points(), 1000);
  const icons = await page
    .locator(".topic-icon svg")
    .evaluateAll((nodes) => nodes.map((n) => n.getAttribute("class")));
  console.log(icons);
  assert.equal(icons.length, 8);
  assert.ok(
    icons[1].includes("cpu") &&
      icons[3].includes("clapperboard") &&
      icons[5].includes("atom"),
  );
  await button("Sound effects").click();
  await button("Sound effects").click();
  await page.getByLabel("Guess the year").fill("1800");
  await page.locator(".guess button").click();
  await page.locator("main").getByRole("alert").waitFor();
  await page.locator(".category[data-open=false]").first().click();
  await page.locator(".category[data-open=true]").nth(1).waitFor();
  await page.getByLabel("Guess the year").fill("1990");
  await page.locator(".guess button").click();
  await page.getByText("Later", { exact: true }).waitFor();
  await page.reload();
  await page.getByText("Later", { exact: true }).waitFor();
  for (const width of [320, 360, 375, 390, 530, 760, 768, 930, 1280]) {
    await page.setViewportSize({ width, height: 850 });
    await snap(page, "guess" + width);
  }
  await page.setViewportSize({ width: 360, height: 780 });
  await button("Appearance").click();
  await page.getByRole("button", { name: "Black", exact: true }).click();
  await page.keyboard.press("Escape");
  assert.equal(await points(), 840);
  await snap(page, "dark");
  await page
    .getByLabel("Guess the year")
    .fill(String(new Date().getUTCFullYear()));
  await page.locator(".guess button").click();
  await button("Share result").waitFor();
  await snap(page, "won");
  await button("Sign in to join the daily leaderboard").click();
  await page.getByText("Continue with Google").waitFor();
  await page.keyboard.press("Escape");
  await button("Share result").click();
  await page.locator("dialog .card-preview").waitFor();
  await snap(page, "share");
  for (const size of ["1200 × 630", "1080 × 1920"]) {
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      button(size).click(),
    ]);
    assert.equal(await download.failure(), null);
    await download.saveAs(dir + "/" + download.suggestedFilename());
  }
  const share = new URL(
    await page.locator('dialog a[href*="wa.me"]').getAttribute("href"),
  ).searchParams.get("text");
  assert.equal(await page.locator(".capsule, .daily-summary").count(), 0);
  assert.equal(await page.getByText("More from this year").count(), 0);
  const url = share.split("\n").at(-1);
  assert.match(url, /\/challenge\//);
  assert.ok(!share.includes(String(new Date().getUTCFullYear()) + "\n"));
  const other = await browser.newPage({
    baseURL,
    viewport: { width: 320, height: 720 },
  });
  watch(other);
  await other.goto(url);
  await other.locator(".paper").waitFor();
  assert.equal(
    await other.locator(".clue-reveal").first().innerText(),
    opening,
  );
  await snap(other, "challenge");
  await other.getByLabel("Guess the year").fill("1901");
  await other.locator(".guess button").click();
  await other.getByText("Later", { exact: true }).waitFor();
  await other.getByLabel("Guess the year").fill("1901");
  await other.locator(".guess button").click();
  await other
    .getByText("You already tried that year.", { exact: false })
    .waitFor();
  for (const y of [1902, 1903, 1904, 1905]) {
    await other.getByLabel("Guess the year").fill(String(y));
    await Promise.all([
      other.waitForResponse((r) => r.url().endsWith("/guess")),
      other.locator(".guess button").click(),
    ]);

    if (y !== 1905)
      await other
        .getByText("than " + y, { exact: false })
        .last()
        .waitFor();
  }
  await other.locator('.result[data-win="false"]').waitFor();
  await snap(other, "loss");
  await other.goto("/leaderboard");
  await snap(other, "leaderboard");
  // Exercise tied places and a long username without creating public players.
  const mockRows = [1, 1, 3, 4].map((rank, i) => ({
    rank,
    score: i < 2 ? 1000 : 940 - i * 60,
    misses: i < 2 ? 0 : 1,
    extras: 0,
    duration: 8200,
    games: 1,
    average: 900,
    name: i === 2 ? "AReallyLongPlayerName" : "Player" + (i + 1),
    mine: i === 2,
  }));
  await other.route("**/api/v1/board**", (route) =>
    route.fulfill({
      json: {
        rows: mockRows,
        me: mockRows[2],
        players: 4,
        remaining: 7200,
        more: false,
      },
    }),
  );
  await other.reload();
  await other.locator(".standing-summary").waitFor();
  await snap(other, "rank-demo");
  assert.equal(await other.locator('.place[data-place="1"]').count(), 2);
  await other.unroute("**/api/v1/board**");
  for (const path of [
    "how-to-play",
    "archive",
    "about",
    "privacy",
    "terms",
    "contact",
  ]) {
    await other.goto("/" + path);
    await snap(other, path);
  }
  await other.goto("/?adPreview=1");
  await other.locator(".paper").waitFor();
  await snap(other, "daily");
  await other.setViewportSize({ width: 1440, height: 900 });
  await snap(other, "desktop");
  await page.locator("dialog").getByRole("button", { name: "Close" }).click();
  await button("Play again").click();
  await button("Start practice").waitFor();
  // Exercise signed-in states without OAuth or modifying another account.
  let member = {
    verified: false,
    google: true,
    name: "Guest player",
    needsName: false,
  };
  for (const endpoint of ["profile", "identity"]) {
    await page.route("**/api/v1/" + endpoint, (r) =>
      r.fulfill({ json: member }),
    );
  }
  await page.route("**/api/v1/profile/name", (r) => {
    member = {
      ...member,
      name: r.request().postDataJSON().name,
      needsName: false,
    };
    return r.fulfill({ json: member });
  });
  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto("/practice");
  await button("Sign in").click();
  await page.getByText("Continue with Google").waitFor();
  await snap(page, "guest-login");
  await page.keyboard.press("Escape");
  member = {
    verified: true,
    google: true,
    name: "Player 12fc45",
    needsName: true,
  };
  await page.route("**/api/v1/daily", async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), profile: member } });
  });
  await page.goto("/#choose-name");
  await page.getByLabel("Leaderboard username").fill("Time_Scout");
  await page.getByText("Achievements", { exact: true }).waitFor();
  await snap(page, "choose-name");
  await button("Save username").click();
  await page.getByText("Username saved").waitFor();
  assert.equal(await page.locator(".tools .player-avatar").innerText(), "TS");
  await page.setViewportSize({ width: 1080, height: 800 });
  await snap(page, "member");
  await button("View statistics").click();
  await page.getByText("Guess distribution").waitFor();
  assert.deepEqual(errors, []);
} finally {
  console.log(errors);
  await browser.close();
}
