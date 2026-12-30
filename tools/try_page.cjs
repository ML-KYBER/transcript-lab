"use strict";

const { spawn } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");
const engines = require(process.env.PLAYWRIGHT || "playwright");

const root = path.join(__dirname, "..");
const folder = fs.mkdtempSync(path.join(os.tmpdir(), "tlab-page-"));
const python = process.env.PYTHON || "python";
const silent = () => {
  const play = HTMLMediaElement.prototype.play;
  HTMLMediaElement.prototype.play = function () { this.muted = true; return play.call(this); };
};
const OWN = /^Refused to apply a stylesheet/;
let failed = 0;

function serve(work) {
  const env = { ...process.env, BROWSER: "/usr/bin/true", PYTHONPATH: path.join(root, "src"), PYTHONUNBUFFERED: "1" };
  const tool = spawn(python, ["-m", "transcript_lab", "edit", work], { env });
  tool.over = new Promise((done) => tool.on("close", done));
  return new Promise((done, fail) => {
    let told = "";
    tool.stdout.on("data", (part) => { told += part; const url = /http:\S+/.exec(told); if (url) done({ tool, url: url[0] }); });
    tool.on("close", () => fail(new Error(`tlab edit stopped: ${told}`)));
  });
}

async function finish(page, work, ok) {
  const read = () => fs.readFileSync(`${work}/final.txt`, "utf8");
  const saved = () => page.waitForFunction(() => document.getElementById("status").textContent === "Saved", null, { timeout: 5000 });
  const speakers = () => page.$$eval("article .who", (all) => all.map((one) => one.value));
  const turn = (n) => page.locator("article").nth(n);
  const word = (n, text) => turn(n).locator(".w", { hasText: text ? new RegExp(`^${text}$`) : /./ }).first();
  const pick = async (label) => { await page.click(`#tools >> text=${label}`); await saved(); };
  const field = page.locator("#voices input").nth(1);

  const before = await speakers();
  const second = await field.inputValue();
  await field.fill("Marcus L.");
  await field.press("Enter");
  await saved();
  ok("a new name changes everywhere", read().split("# Marcus L.\n").length === before.filter((name) => name === second).length + 1);
  await page.click("#undo");
  await saved();
  ok("undo brings the old name back", !read().includes("Marcus L.") && read().includes(`# ${second}\n`));

  await word(1, "Demand").click();
  await pick("New paragraph from here");
  ok("a new paragraph", read().includes("\n\nDemand for"));
  await word(1, "Demand").click();
  await pick("Join with the paragraph above");
  ok("joined again", read().includes(" Demand for") && !read().includes("\n\nDemand for"));
  await word(1, "Demand").click();
  await pick("Someone else speaks from here");
  ok("one more turn", (await speakers()).length === before.length + 1 && read().includes(`# ${before[0]}\nDemand for`));
  await turn(2).locator(".who").selectOption(before[2]);
  await saved();
  ok("the speaker of one turn", read().includes(`# ${before[2]}\nDemand for`));
  await word(2).click();
  await pick("Join with the turn above");
  ok("as many turns as before", (await speakers()).length === before.length);

  const marks = await turn(0).locator(".slot").count();
  await word(0).click();
  await page.click("#tools >> text=Edit the text");
  const text = page.locator(".editor textarea");
  await text.fill((await text.inputValue()).replace("everyone, and welcome", "everybody. A warm welcome").replace("With me today", "\n\nWith me today"));
  await page.click(".editor >> text=Done");
  await saved();
  ok("edited text and a paragraph", read().includes("Good morning, everybody. A warm welcome to") && read().includes("\n\nWith me today"));
  ok("the marks stay where they were", (await turn(0).locator(".slot").count()) === marks);

  await page.locator(".slot:not(.done)").first().click();
  const place = await page.textContent("#place h3");
  const wording = await page.locator("#place .reading .said").nth(1).textContent();
  await page.keyboard.press("2");
  await saved();
  ok(`a wording chosen by its number: ${place}, ${wording}`, read().includes(wording) && (await page.locator(".slot.done").count()) === 1);
  const next = await page.textContent("#place h3");
  await page.keyboard.press("ArrowRight");
  ok("the arrow goes to the next place", (await page.textContent("#place h3")) !== next);
  await page.fill("#place .own input", "words of my own");
  await page.press("#place .own input", "Enter");
  await saved();
  ok("own words", read().includes("words of my own"));
  await page.keyboard.press(process.platform === "darwin" ? "Meta+z" : "Control+z");
  await saved();
  ok("undo by key", !read().includes("words of my own"));
  const caller = page.locator("#voices input").nth(3);
  await caller.fill("Tom Okafor");
  await caller.press("Enter");
  await saved();
  await page.locator('.slot[title="Another voice"]').last().click();
  ok("a mark for another voice has the new name", (await page.textContent("#place")).includes("Tom Okafor is heard here"));
  const count = (await speakers()).length;
  await page.keyboard.press("2");
  await saved();
  ok("the words go to the other voice", read().includes("# Tom Okafor\nUnderstood. ") && (await speakers()).length === count);
  await page.locator('.slot[title="Another voice"]').first().click();
  await page.fill('#place [aria-label="What is said"]', "Quarter.");
  await page.click("text=Put it in as a turn");
  await saved();
  ok("a remark becomes a turn", read().includes("\nQuarter.\n") && (await speakers()).length === count + 2);

  const settled = await page.locator(".slot.done").count();
  await page.reload();
  await page.waitForSelector("article");
  ok("all of it is there after a reload", (await turn(0).textContent()).includes("everybody. A warm welcome") && (await page.locator(".slot.done").count()) === settled);

  await page.selectOption("#place select", "time");
  await page.fill("#title", "Try: the page");
  for (const [label, file] of [["Word file", "docx"], ["Subtitles", "vtt"], ["Page with the sound", "html"]]) {
    await page.click(`#files >> text=${label}`);
    await page.waitForSelector(`#files li:has-text("Try  the page.${file}")`, { timeout: 30000 });
    ok(`${label.toLowerCase()} made`, fs.existsSync(`${work}/Try  the page.${file}`));
  }
  await page.click("text=Check against the passes");
  await page.waitForSelector("#review h3");
  ok("the check gives three lists", (await page.locator("#review h3").count()) === 3);
  await page.focus("#map");
  const at = () => page.evaluate(() => document.getElementById("sound").currentTime);
  const from = await at();
  await page.keyboard.press("ArrowRight");
  await page.waitForTimeout(300);
  ok("the arrows move in the recording", (await at()) > from + 4);
}

async function ends(page, ok) {
  await page.locator(".slot").last().click();
  await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight));
  await page.waitForTimeout(200);
  ok("at the end of the text the panel stays below the bar", await page.evaluate(() =>
    document.querySelector("#place h2").getBoundingClientRect().top >= document.querySelector(".bar").getBoundingClientRect().bottom));
}

async function fits(page, ok, width) {
  await page.getByRole("button", { name: "Start" }).click();
  await page.waitForTimeout(200);
  const seen = await page.evaluate(() => {
    const box = (id) => document.querySelector(id).getBoundingClientRect();
    const [here, panel] = [box(".slot.here"), box("#place")];
    return { wide: document.documentElement.scrollWidth <= innerWidth, both: here.top >= 0 && here.bottom <= (panel.left < here.right ? panel.top : innerHeight) && panel.top < innerHeight - 100 };
  });
  ok(`${width} pixels wide: nothing sticks out`, seen.wide);
  ok(`${width} pixels wide: the place and its choices are both in view`, seen.both);
}

async function run(name) {
  const ok = (what, right) => { failed += !right; console.log(`${name} ${right ? "ok  " : "FAIL"} ${what}`); };
  const work = path.join(folder, name);
  fs.cpSync(path.join(root, "demo", "job", "work"), work, { recursive: true, filter: (name) => !path.basename(name).startsWith("._") });
  const { tool, url } = await serve(work);
  const browser = await engines[name].launch();
  try {
    for (const [width, height] of [[1280, 860], [390, 844], [320, 640]]) {
      const page = await browser.newPage({ viewport: { width, height } });
      const problems = [];
      page.on("console", (told) => { if (["error", "warning"].includes(told.type()) && !(name === "webkit" && OWN.test(told.text()))) problems.push(told.text()); });
      page.on("pageerror", (error) => problems.push(String(error)));
      await page.addInitScript(silent);
      await page.goto(url);
      await page.waitForSelector("article");
      if (width === 1280) {
        await ends(page, ok);
        await finish(page, work, ok);
      } else await fits(page, ok, width);
      ok(`${width} pixels wide: no message in the console ${problems.slice(0, 2).join(" ")}`, !problems.length);
      await page.close();
    }
  } finally {
    await browser.close();
    tool.kill("SIGINT");
  }
  ok("Ctrl-C ends tlab edit cleanly", (await tool.over) === 0);
}

(async () => {
  const wanted = process.argv.slice(2);
  try {
    await Promise.all((wanted.length ? wanted : ["chromium", "webkit"]).map(run));
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
  if (failed) process.exitCode = 1;
})();
