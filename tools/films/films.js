"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync, spawn } = require("child_process");
const { pathToFileURL } = require("url");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.join(ROOT, "docs", "films");
const STAGE = pathToFileURL(path.join(__dirname, "stage.html")).href;
const LAB = pathToFileURL(path.join(ROOT, "lab", "index.html")).href;
const TLAB = process.env.TLAB || "tlab";
const PYTHON = process.env.PYTHON || "python3";
const PASSES = ["co2", "pk3", "wv3", "qw3"];
const STEP = 80;
const STILL_LIMIT = 300e3;

const json = (...parts) => JSON.parse(fs.readFileSync(path.join(ROOT, ...parts), "utf8"));
const run = (program, args, cwd) => execFileSync(program, args, { cwd, encoding: "utf8", maxBuffer: 1 << 26, stdio: ["ignore", "pipe", "pipe"] });

let jobDir = null;
const outputs = {};

function job() {
  if (jobDir) return jobDir;
  jobDir = fs.mkdtempSync(path.join(os.tmpdir(), "film-job-"));
  fs.cpSync(path.join(ROOT, "demo", "job", "work"), path.join(jobDir, "work"), { recursive: true, filter: (p) => !path.basename(p).startsWith("._") });
  for (const file of ["asr.txt", "final.txt", "jobs.json", "note.md"]) fs.copyFileSync(path.join(ROOT, "demo", "job", file), path.join(jobDir, file));
  fs.copyFileSync(path.join(ROOT, "demo", "call", "platform-transcript.docx"), path.join(jobDir, "platform-transcript.docx"));
  return jobDir;
}

function marked() {
  const stretches = {};
  for (const line of json("demo", "key", "timeline.json").lines) {
    const own = (stretches[line.name] ||= []);
    if (line.end - line.start > 4 && own.length < 2) own.push(`${line.start.toFixed(1)}-${line.end.toFixed(1)}`);
  }
  return Object.entries(stretches).map(([name, spans]) => `${name}=${spans.join(",")}`);
}

function output(name) {
  if (outputs[name]) return outputs[name];
  const dir = job();
  let text;
  if (name === "score") {
    const code = "import json,sys\nfrom transcript_lab.score import report\nreport(json.load(open('jobs.json')), json.load(open('work/scores_jobs.json')))";
    text = run(PYTHON, ["-c", code], dir);
  } else if (["asr", "final", "note"].includes(name)) {
    text = fs.readFileSync(path.join(dir, { asr: "asr.txt", final: "final.txt", note: "note.md" }[name]), "utf8");
  } else {
    const args = {
      speakers: ["speakers", "work", ...marked().flatMap((one) => ["--speaker", one])],
      compare: ["compare", "work", "--platform", "platform-transcript.docx"],
      acoustics: ["acoustics", "work", "02:49.4-02:50.5"],
      verify: ["verify", "work", "final.txt"],
      docx: ["docx", "work", "final.txt", "final.docx", "--title", "Lumavik Q3 2026"],
      text: ["text", "final.docx"],
    }[name];
    if (name === "text") output("docx");
    text = run(TLAB, args, dir);
  }
  outputs[name] = text.replace(/\s+$/, "").split("\n");
  return outputs[name];
}

function shortestClip(...wordings) {
  const jobs = Object.entries(json("demo", "job", "work", "scores_jobs.json"));
  const fitting = jobs.filter(([, job]) => wordings.every((w) => job.scores.wv3.some(([, text]) => text.includes(w))));
  return fitting.sort(([, a], [, b]) => a.span[1] - a.span[0] - (b.span[1] - b.span[0]))[0];
}

const CUT = { text: "...", cut: true };
const SLOWLY = 2;

function find(name, pattern, from = 0) {
  const lines = output(name);
  const at = lines.findIndex((l, i) => i >= from && pattern.test(l));
  if (at < 0) throw new Error(`${name}: no line matches ${pattern}`);
  return at;
}

function wrap(text, cols, key) {
  const out = [];
  let rest = text;
  while (rest.length > cols) {
    let at = rest.lastIndexOf(" ", cols);
    if (at < cols * 0.5) at = cols;
    out.push({ text: rest.slice(0, at), key });
    rest = `    ${rest.slice(at).trimStart()}`;
  }
  out.push({ text: rest, key });
  return out;
}

const clip = (text, cols) => (text.length <= cols ? text : `${text.slice(0, cols - 4).trimEnd()} ...`);

function picker(name, cols) {
  const lines = output(name);
  return {
    one: (pattern, key, from) => wrap(lines[find(name, pattern, from)], cols, key),
    cut: (pattern, key, from) => [{ text: clip(lines[find(name, pattern, from)], cols), key }],
    block: (pattern, count, key = () => false) => {
      const at = find(name, pattern);
      return lines.slice(at, at + count).map((l, i) => ({ text: clip(l, cols), key: key(l, i) }));
    },
  };
}

const TERMS = {
  asr: {
    caption: "Four models write the call down, and the tool finds out who speaks.",
    command: () => ["$ tlab asr lumavik-q3-2026.mp3 \\", "    --material lumavik-q3-2026-factsheet.md"],
    lines: (cols) => {
      const p = picker("asr", cols);
      const end = ["draft.txt", "worksheet.md", "next: "].flatMap((part) => p.one(new RegExp(part)));
      return [...p.one(/^audio/), ...PASSES.flatMap((n) => p.one(new RegExp(`^${n}:`), true)), ...p.one(/^speakers:/, true), { text: "" }, ...end];
    },
  },
  speakers: {
    caption: "Voices learnt from the stretches you mark. An “Understood.” inside an answer is listed.",
    command: () => ["$ tlab speakers work \\", `    --speaker "${marked()[0]}" ...`],
    lines: (cols) => {
      const p = picker("speakers", cols);
      return [
        ...p.one(/turns \(reference/),
        ...p.cut(/^Ingrid Dahl +00:01/),
        ...p.cut(/^Marcus Lindqvist +00:25/),
        ...p.cut(/^Helena Brandt +01:38/),
        CUT,
        ...p.one(/^short stretches/),
        ...p.one(/Tom Okafor inside Helena.*Understood/, true),
        ...p.one(/Tom Okafor inside Helena.*Perfect/, true),
        CUT,
      ];
    },
  },
  compare: {
    caption: "Where the models disagree: “year” or “quarter”?",
    command: () => ["$ tlab compare work --platform platform-transcript.docx"],
    lines: (cols) => {
      const p = picker("compare", cols);
      return [CUT, ...p.one(/^00:31/), CUT, ...p.one(/^01:20/), CUT, ...p.one(/^04:00/, true), CUT, ...p.one(/^reference /)];
    },
  },
  score: {
    caption: "“Fourth quarter” fits the sound better than “fourth year”.",
    command: () => ["$ tlab score work jobs.json"],
    lines: (cols) => {
      const [id, job] = shortestClip("fourth quarter", "fourth year");
      const start = find("score", new RegExp(`^== ${id} `));
      const scored = ["wv3", "qw3"].map((n) => find("score", new RegExp(`score ${n}`), start));
      const all = output("score").map((l) => l.replace(/and we expect to book it in the /i, "... "));
      return [
        CUT,
        { text: all[start] },
        ...PASSES.map((n) => ({ text: clip(all[find("score", new RegExp(`free ${n}:`), start)].replace(/ *\[low:.*$/, " ..."), cols) })),
        ...scored.flatMap((at) => job.scores.wv3.map((_, k) => ({ text: clip(all[at + k], cols), key: all[at + k].includes("fourth quarter") }))),
        CUT,
      ];
    },
  },
  acoustics: {
    caption: "Three quarters of a second of nothing, inside a sentence.",
    command: () => ["$ tlab acoustics work 02:49.4-02:50.5"],
    lines: () => {
      const all = output("acoustics");
      const row = (t, key) => ({ text: all[find("acoustics", new RegExp(`^${t.replace(".", "\\.")} `))], key });
      return [
        { text: all[0] },
        CUT,
        row("02:49.52"),
        row("02:49.54"),
        row("02:49.56", true),
        row("02:49.58", true),
        CUT,
        row("02:50.26", true),
        row("02:50.28", true),
        row("02:50.30"),
        row("02:50.32"),
        row("02:50.34"),
        CUT,
        ...wrap(all[find("acoustics", /^rms 0/)], 60),
      ];
    },
  },
  verify: {
    caption: "Every word that no model heard is listed, to be defended.",
    command: () => ["$ tlab verify work final.txt"],
    lines: (cols) => {
      const p = picker("verify", cols);
      return [
        ...p.one(/in the final text but heard by no pass/),
        CUT,
        ...p.one(/\[unchanged\]/, true),
        CUT,
        ...p.one(/heard by both/),
        CUT,
        ...p.one(/\[-changed\]/, true),
        CUT,
        ...p.one(/heard by no pass\.$/),
      ];
    },
  },
  docx: {
    caption: "The Word file, with the times taken from the models.",
    command: () => ["$ tlab docx work final.txt final.docx", "    --title \"Lumavik Q3 2026\""],
    lines: (cols) => {
      const p = picker("docx", cols);
      return [...p.block(/^Ingrid Dahl/, 6), CUT, ...p.one(/-> final\.docx/, true)];
    },
  },
};

class Reel {
  constructor(page, dir) {
    this.page = page;
    this.dir = dir;
    this.frames = [];
    this.last = null;
    this.still = null;
  }

  async add(key, ms, draw) {
    const previous = this.frames[this.frames.length - 1];
    if (previous && key === this.last) {
      previous.ms += ms;
      return previous;
    }
    await draw();
    const file = `f${String(this.frames.length).padStart(5, "0")}.png`;
    await this.page.screenshot({ path: path.join(this.dir, file), animations: "disabled", caret: "hide" });
    this.last = key;
    const frame = { file, ms };
    this.frames.push(frame);
    return frame;
  }
}

async function stageShot(reel, state, ms) {
  return reel.add(JSON.stringify(state), ms, async () => {
    const over = await reel.page.evaluate((s) => window.show(s), state);
    if (over > 0 && state.kind !== "doc") throw new Error(`stage overflows by ${over}px: ${state.caption || state.title}`);
  });
}

async function playTerm(reel, name, look, total, still) {
  const spec = TERMS[name];
  const command = spec.command();
  const lines = spec.lines(look.cols);
  const length = command.join("").length;
  const base = { kind: "term", command, lines, caption: spec.caption, size: look.size, big: look.big, band: look.band, ...look.over };
  const typing = look.fade ? Math.min(1200, length * 25) : Math.min(1800, length * 40);
  const listing = Math.min(900, lines.length * 90);
  let frame = null;
  for (let t = 0; t < total; t += STEP) {
    const typed = Math.min(length, Math.max(0, Math.round(((t - 400) / typing) * length)));
    const since = t - 400 - typing - 400;
    const shown = since < 0 ? 0 : Math.min(lines.length, Math.ceil(((since + 1) / listing) * lines.length));
    const picked = since > listing + 500;
    const opacity = look.fade ? Math.min(1, 0.4 + t / 400) : 1;
    frame = await stageShot(reel, { ...base, typed, shown, picked, opacity: Number(opacity.toFixed(1)) }, STEP);
  }
  if (still) reel.still = frame.file;
}

const LAB_CSS = `
html, body { overflow: hidden; }
.film-hide { display: none !important; }
.page { padding: 0 18px; max-width: none; }
section, main > section { border: 0; padding: 0; }
.film-caption { position: fixed; left: 0; right: 0; display: flex; align-items: center; justify-content: center; text-align: center; text-wrap: balance; font-weight: 600; line-height: 1.25; white-space: pre-line; padding: 0 16px; background: var(--paper); z-index: 9; }
#bench .track { z-index: 1; }
.film-gap { position: absolute; border: 3px solid var(--accent); border-radius: 4px; pointer-events: none; z-index: 0; }
.word.film-hit { background: var(--accent); color: var(--on-accent); border-radius: 3px; }
#bench { font-size: 13px; }
`;

async function openLab(page) {
  await page.goto(LAB);
  await page.addStyleTag({ content: LAB_CSS });
  await page.evaluate(() => {
    audio.removeAttribute("src");
    audio.load();
  });
}

async function isolate(page, selector) {
  await page.evaluate((sel) => {
    const keep = [...document.querySelectorAll(sel)];
    for (const node of document.querySelectorAll(".page *")) {
      const wanted = keep.some((k) => k === node || k.contains(node) || node.contains(k));
      node.classList.toggle("film-hide", !wanted);
    }
  }, selector);
}

async function caption(page, text, { top, height, size }) {
  await page.evaluate(
    (c) => {
      let node = document.querySelector(".film-caption");
      if (!node) {
        node = document.createElement("div");
        node.className = "film-caption";
        document.body.append(node);
      }
      node.style.cssText = `${c.top ? "top" : "bottom"}:0;height:${c.height}px;font-size:${c.size}px`;
      node.textContent = c.text;
    },
    { text, top, height, size },
  );
}

async function setBench(page, { pps, top }) {
  await page.evaluate(
    (o) => {
      for (const key of ["voice", "truth"]) view.rows[key].row.hidden = true;
      for (const pass of LAB.passes) view.rows[pass.name].name.querySelector("small")?.remove();
      view.rows.energy.name.querySelector("small").textContent = "hatched: digital silence";
      document.querySelector(".page").style.paddingTop = `${o.top}px`;
      const probe = el("span", { class: "word", style: "visibility:hidden" }, "0".repeat(20));
      view.rows.wv3.track.append(probe);
      const charWidth = (probe.offsetWidth - 2) / 20;
      probe.remove();
      view.pps = o.pps;
      view.seconds = view.rows.wv3.track.clientWidth / o.pps;
      layoutWords(charWidth);
    },
    { pps, top },
  );
}

async function benchFrame(page, state) {
  await page.evaluate((s) => {
    renderChunk(s.from);
    for (const row of Object.values(view.rows)) row.strip.style.transform = `translate3d(${(-s.from * view.pps).toFixed(1)}px,0,0)`;
    const track = view.rows.wv3.track;
    const left = (t) => track.offsetLeft + (t - s.from) * view.pps;
    const head = document.getElementById("head");
    head.style.left = `${left(s.t) - 1}px`;
    head.style.opacity = s.head ? 1 : 0;
    for (const node of bench.querySelectorAll(".word")) {
      node.style.visibility = +node.dataset.s < s.from ? "hidden" : "visible";
      node.classList.toggle("now", s.head && s.t >= +node.dataset.s && s.t < +node.dataset.e);
      node.classList.toggle("film-hit", s.heard && /^changed/.test(node.textContent));
    }
    bench.querySelector(".film-gap")?.remove();
    if (!s.gap) return;
    const first = view.rows[LAB.passes[0].name].row;
    const last = view.rows.energy.row;
    const box = el("div", { class: "film-gap" });
    box.style.cssText = `left:${left(s.cut[0]) - 3}px;width:${(s.cut[1] - s.cut[0]) * view.pps + 6}px;top:${first.offsetTop + 2}px;height:${last.offsetTop + last.offsetHeight - first.offsetTop - 2}px;opacity:${s.gap}`;
    bench.append(box);
  }, state);
}

function gateCut() {
  const [start] = json("demo", "key", "timeline.json").planted_gate[0];
  const silences = JSON.parse(fs.readFileSync(path.join(ROOT, "lab", "data.js"), "utf8").slice("window.LAB = ".length, -2)).silence;
  return silences.find(([s, e]) => s <= start + 0.1 && e >= start);
}

async function playBench(reel, { total, from, still, rate = 0.75 }) {
  const cut = gateCut();
  const begin = from + 0.15;
  const end = from + 4.7;
  const stop = cut[1] + 0.05;
  const lead = 500;
  const pause = 1800;
  const reach = lead + ((stop - begin) / rate) * 1000;
  const finish = reach + pause + ((end - stop) / rate) * 1000;
  let best = null;
  for (let ms = 0; ms < total; ms += STEP) {
    let t = begin;
    if (ms > lead) t = ms < reach ? begin + ((ms - lead) / 1000) * rate : ms < reach + pause ? stop : Math.min(end, stop + ((ms - reach - pause) / 1000) * rate);
    const out = ms > total - 320 ? (total - ms) / 400 : 1;
    const gap = ms < reach ? 0 : Math.min(1, (ms - reach + STEP) / 320) * out;
    const state = { from, cut, t: Number(t.toFixed(3)), head: ms < finish && ms < total - 320, gap: Number(gap.toFixed(2)), heard: ms > reach + 500 && out === 1 };
    const frame = await reel.add(JSON.stringify(state), STEP, () => benchFrame(reel.page, state));
    if (ms > finish && !best && state.heard) best = frame;
  }
  if (still && best) reel.still = best.file;
}

async function benchFilm(reel) {
  const page = reel.page;
  await openLab(page);
  await isolate(page, "#bench");
  await caption(page, "The noise gate cut “un”.\nAll four models hear “changed”.", { top: true, height: 86, size: 27 });
  await setBench(page, { pps: 124, top: 90 });
  await playBench(reel, { total: 10400, from: 167.45, still: true });
}

async function fadeHold(reel, key, ms, draw) {
  for (const opacity of [0.35, 0.65, 1]) {
    await reel.add(`${key}-${opacity}`, STEP, async () => {
      await draw();
      await reel.page.evaluate((o) => {
        for (const node of document.querySelectorAll("main, header.top")) node.style.opacity = o;
      }, opacity);
    });
  }
  reel.frames[reel.frames.length - 1].ms += ms - 3 * STEP;
}

async function walkthrough(reel) {
  const page = reel.page;
  const look = { cols: 84, size: 17, big: 27, band: 92, fade: true, over: {} };
  const band = { top: false, height: 92, size: 27 };
  const card = { kind: "card", big: 27 };
  await page.goto(STAGE);
  const opening = { ...card, title: "Transcript Lab", text: ["One demo call, from audio to Word file.", "The call is synthetic: an invented company and invented voices."] };
  await stageShot(reel, opening, 4000);

  await openLab(page);
  await isolate(page, "section[aria-labelledby=h-overview]");
  await page.evaluate(() => {
    document.querySelector(".page").style.paddingTop = "70px";
    document.querySelector("#h-overview").textContent = "The whole call";
    document.querySelector("section[aria-labelledby=h-overview] .hint").textContent = "Who speaks, the sound, where the passes differ and where the recording is silent.";
    drawOverview();
  });
  await caption(page, "Six minutes, five voices, and traps planted for the tool.", band);
  for (let i = 0; i <= 45; i += 1) {
    const t = (i / 45) * 360;
    await reel.add(`overview-${i}`, STEP, () => page.evaluate((at) => seek(at), t));
  }
  reel.frames[reel.frames.length - 1].ms += 900;

  await page.goto(STAGE);
  await playTerm(reel, "asr", look, 5600);

  const wide = await page.context().browser().newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5, colorScheme: "light", locale: "en-GB" });
  reel.page = await wide.newPage();
  await editScene(new Hand(reel, 116));
  reel.page = page;
  await wide.close();

  await openLab(page);
  await isolate(page, "#bench");
  await caption(page, "What happened there: the noise gate cut the first syllable of “unchanged”.", band);
  await page.addStyleTag({ content: "#bench { --lane: 1.7rem; --label: 10rem; font-size: 16px; } #bench .row > .name { font-size: 16px; }" });
  await setBench(page, { pps: 180, top: 52 });
  await playBench(reel, { total: 8400, from: 167.5, still: true, rate: 0.85 });

  await page.goto(STAGE);
  const note = output("note");
  const at = find("note", /^## Places the audio could not decide/);
  const lines = [CUT, ...note.slice(at, at + 3).flatMap((l) => wrap(l.replaceAll("**", ""), 84)), CUT];
  for (const line of lines) line.key = /was chosen|stays where|fact sheet/.test(line.text);
  const noteState = { kind: "term", command: ["$ cat note.md"], typed: 13, lines, shown: lines.length, picked: true, size: 17, big: 27, band: 92 };
  await stageShot(reel, { ...noteState, caption: "The sentence and the fact sheet decide, and the note says so." }, 6500);

  await openLab(page);
  await page.click("#t-transcript");
  await isolate(page, "#p-transcript .scroll");
  await page.addStyleTag({ content: ".scroll { max-height: 448px; overflow: hidden; } .turn { max-width: 56rem; font-size: 1.1rem; margin-left: auto; margin-right: auto; } .page { padding-top: 10px; }" });
  await caption(page, "The final text: clean verbatim, each turn with its speaker.", band);
  await fadeHold(reel, "transcript", 4200, async () => {});

  await page.goto(STAGE);
  await playTerm(reel, "verify", look, 5500);
  await playTerm(reel, "docx", look, 4200);
  await stageShot(reel, { kind: "doc", title: "Lumavik Q3 2026", parts: docParts(), caption: "And the Word file is ready.", big: 27, band: 92 }, 3800);
  const [made, real] = [json("demo", "results.json"), json("bench", "finished.json")];
  const closing = { ...card, title: "Transcript Lab", text: [
    `This synthetic call: ${made.clean.final.errors} word errors in the finished transcript.`,
    `${Math.round(real.minutes)} minutes of a real call: ${real.errors.finished} errors in ${real.words.toLocaleString("en-GB")} words, of ${real.errors.co2} in the draft.`] };
  await stageShot(reel, closing, 4000);
}

function docParts() {
  const parts = [];
  for (const line of output("text")) {
    const text = line.replace(/^(\*\*|\[[^\]]*\]) */, "").trim();
    if (!text || /^Transcript for /.test(text) || text === "Lumavik Q3 2026") continue;
    parts.push({ head: /\(\d\d:\d\d(:\d\d)? *- *\d\d:\d\d(:\d\d)?\)$/.test(text), text });
    if (parts.length > 14) break;
  }
  return parts;
}

const POINTER = `<svg id="pointer" viewBox="0 0 24 24" width="30" height="30"><path d="M4 2l15 12-7 .8 4 7.2-3 1.6-4-7.3-5 4.7z" fill="#1b1d1f" stroke="#fff" stroke-width="1.6"/></svg>`;
let editing = null;

function editServer() {
  if (editing) return editing;
  const work = path.join(job(), "Lumavik Q3 2026");
  fs.cpSync(path.join(jobDir, "work"), work, { recursive: true });
  const env = { ...process.env, BROWSER: "/usr/bin/true", PYTHONPATH: path.join(ROOT, "src"), PYTHONUNBUFFERED: "1" };
  const tool = spawn(PYTHON, ["-m", "transcript_lab", "edit", work], { env, stdio: ["ignore", "pipe", "inherit"] });
  editing = { tool, work, url: new Promise((done, fail) => {
    let told = "";
    tool.stdout.on("data", (part) => { told += part; const url = /http:\S+/.exec(told); if (url) done(url[0]); });
    tool.on("close", () => fail(new Error(`tlab edit stopped: ${told}`)));
  }) };
  return editing;
}

class Hand {
  constructor(reel, band = 0) {
    Object.assign(this, { reel, page: reel.page, band, count: 0 });
  }

  async open() {
    const { url, work } = editServer();
    for (const file of ["final.txt", "edit.json"]) fs.rmSync(path.join(work, file), { force: true });
    await this.page.goto(await url);
    await this.page.waitForSelector("article");
    await this.page.evaluate((pointer) => {
      const film = { t: 0, on: false };
      const tell = (name) => sound.dispatchEvent(new Event(name));
      Object.defineProperties(sound, {
        currentTime: { get: () => film.t, set: (t) => { film.t = t; follow(); } },
        paused: { get: () => !film.on },
        play: { value: () => { film.on = true; tell("play"); return Promise.resolve(); } },
        pause: { value: () => { film.on = false; tell("pause"); } },
      });
      window.tick = (seconds) => { if (film.on) sound.currentTime = film.t + seconds; };
      const holder = document.createElement("div");
      holder.innerHTML = pointer;
      document.body.append(holder.firstChild);
      Object.assign(document.getElementById("pointer").style, { position: "fixed", zIndex: 99, pointerEvents: "none" });
      document.documentElement.style.overflow = "hidden";
    }, POINTER);
    await this.point(700, 470);
  }

  async shot(ms = STEP) {
    this.count += 1;
    await this.page.evaluate((seconds) => window.tick(seconds), ms / 1000);
    return this.reel.add(`hand-${this.count}`, ms, async () => {});
  }

  async point(x, y) {
    Object.assign(this, { x, y });
    await this.page.mouse.move(x, y);
    await this.page.evaluate(([left, top]) => Object.assign(document.getElementById("pointer").style, { left: `${left - 5}px`, top: `${top - 2}px` }), [x, y]);
  }

  async say(text) {
    if (!this.band) return;
    await this.page.evaluate(([told, band]) => {
      const node = document.getElementById("band") || document.body.appendChild(Object.assign(document.createElement("div"), { id: "band" }));
      Object.assign(node.style, {
        position: "fixed", inset: "auto 0 0", height: `${band}px`, zIndex: 9, display: "flex", alignItems: "center", justifyContent: "center",
        textAlign: "center", fontSize: "36px", fontWeight: 600, lineHeight: 1.25, background: "var(--paper)", padding: "0 20px",
      });
      node.textContent = told;
      document.querySelector(".top").hidden = true;
    }, [text, this.band]);
  }

  async listen(ms) {
    for (let t = 0; t < ms; t += STEP) await this.shot();
  }

  async reach(target) {
    const floor = this.page.viewportSize().height - this.band - 24;
    for (let turns = 0; turns < 40; turns += 1) {
      const box = await target.boundingBox();
      const under = box.y + box.height - floor;
      if (under <= 0) return;
      await this.page.mouse.wheel(0, Math.min(60, Math.ceil(under)));
      await this.shot();
    }
    throw new Error("the page does not scroll that far");
  }

  async click(target, ms = 480, side = 0.35) {
    const box = await target.boundingBox();
    const [x, y, right, down] = [this.x, this.y, box.x + box.width * side, box.y + box.height * 0.6];
    for (let t = STEP; t <= ms; t += STEP) {
      const way = 0.5 - Math.cos((Math.PI * t) / ms) / 2;
      await this.point(x + (right - x) * way, y + (down - y) * way);
      await this.shot();
    }
    await this.shot(2 * STEP);
    await this.page.mouse.down();
    await this.page.mouse.up();
    await this.shot();
  }

  async type(text) {
    await this.page.keyboard.press("Meta+a");
    for (const letter of text) {
      await this.page.keyboard.type(letter);
      await this.shot();
    }
  }
}

const heard = (page, final) => page.evaluate((text) => {
  const spot = slots().find((s) => s.item.m === at);
  const { words, i, j } = neighbours(spot);
  const near = (own) => [...words.slice(Math.max(0, i - 2), i), [own], ...words.slice(j, j + 2)].map((w) => w[0]).filter(Boolean).join(" ").toLowerCase();
  return Math.max(0, (spot.mark.options || []).findIndex((option) => text.includes(near(option.text))));
}, final);

async function editScene(hand) {
  const { page } = hand;
  const place = page.locator("#place");
  await hand.open();
  await hand.say("The page goes from one doubtful place to the next. Click what was said.");
  await hand.shot(hand.band ? 1800 : 700);
  await hand.click(place.getByRole("button", { name: "Start" }));
  const final = output("final").join(" ").toLowerCase();
  for (let k = 0; k < SLOWLY; k += 1) {
    await hand.listen(1700);
    await hand.click(place.locator(".reading").nth(await heard(page, final)));
  }
  while (!(await place.locator("h3").textContent()).startsWith("Silence")) {
    await page.keyboard.press(String((await heard(page, final)) + 1));
    await hand.shot(3 * STEP);
  }
  await hand.say("No sound at all, and then “changed”. The sentence says otherwise.");
  await hand.listen(hand.band ? 3600 : 2600);
  await hand.click(place.locator(".own input"), 480, 0.3);
  await hand.type("unchanged.");
  const speaker = await page.evaluate(() => names().indexOf(doc.turns[slots().find((s) => s.item.m === at).t].sp));
  await hand.click(place.getByRole("button", { name: "Use this" }));
  await page.evaluate(() => sound.pause());
  await hand.say("Type a name once, and it changes everywhere.");
  await hand.reach(page.locator("#voices input").nth(speaker));
  await hand.click(page.locator("#voices input").nth(speaker));
  await hand.type("Helena Brandt");
  await page.keyboard.press("Enter");
  return hand.shot(2400);
}

async function editFilm(reel) {
  const last = await editScene(new Hand(reel));
  reel.still = last.file;
}

async function termFilm(reel, name) {
  await reel.page.goto(STAGE);
  const tall = { asr: 1, speakers: 1, compare: 1, score: 1, acoustics: 1, verify: 1 };
  const look = { cols: 62, size: tall[name] ? 14 : 15, big: 23, band: 80, over: {} };
  await playTerm(reel, name, look, name === "score" || name === "acoustics" ? 11000 : 9600, true);
}

const size = (file) => fs.statSync(file).size;

function webp(dir, frames, target, limit) {
  const tries = [["-lossless", "-m", "4"], ["-lossy", "-q", "86", "-m", "5"], ["-lossy", "-q", "74", "-m", "5"], ["-lossy", "-q", "60", "-m", "6"]];
  for (const options of tries) {
    const args = ["-loop", "0"];
    for (const f of frames) args.push("-d", String(f.ms), ...options, f.file);
    args.push("-o", target);
    run("img2webp", args, dir);
    if (size(target) <= limit) return;
  }
  throw new Error(`${path.basename(target)} stays above ${limit / 1e6} MB`);
}

function still(source, target) {
  fs.copyFileSync(source, target);
  if (size(target) <= STILL_LIMIT) return;
  const filter = "split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none";
  run("ffmpeg", ["-v", "error", "-y", "-i", source, "-vf", filter, "-map_metadata", "-1", "-fflags", "+bitexact", target]);
  if (size(target) > STILL_LIMIT) throw new Error(`${path.basename(target)} stays above ${STILL_LIMIT / 1e3} kB`);
}

function mp4(dir, frames, target) {
  const list = frames.map((f) => `file '${f.file}'\nduration ${(f.ms / 1000).toFixed(3)}`);
  list.push(`file '${frames[frames.length - 1].file}'`);
  fs.writeFileSync(path.join(dir, "list.txt"), `${list.join("\n")}\n`);
  const total = frames.reduce((sum, f) => sum + f.ms, 0) / 1000;
  run("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt",
    "-vf", "fps=25,scale=1920:1080:out_color_matrix=bt709:out_range=tv,format=yuv420p", "-t", total.toFixed(3),
    "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-threads", "4", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-bsf:v", "filter_units=remove_types=6", "-an", "-map_metadata", "-1", "-metadata:s:v:0", "encoder=", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-movflags", "+faststart", target], dir);
}

const FILMS = {
  "bench-light": { view: [640, 505], scale: 1.875, scheme: "light", limit: 3e6, play: benchFilm },
  "bench-dark": { view: [640, 505], scale: 1.875, scheme: "dark", limit: 3e6, play: benchFilm },
  "edit-light": { view: [1280, 800], scale: 1.5, scheme: "light", limit: 4e6, play: editFilm },
  "edit-dark": { view: [1280, 800], scale: 1.5, scheme: "dark", limit: 4e6, play: editFilm },
  walkthrough: { view: [960, 540], scale: 2, scheme: "light", limit: 8e6, play: walkthrough, video: true, width: 960 },
};
const HEIGHTS = { asr: 400, speakers: 480, compare: 480, score: 470, acoustics: 490, verify: 420, docx: 385 };
for (const name of Object.keys(TERMS)) FILMS[name] = { view: [600, HEIGHTS[name]], scale: 2, scheme: "light", limit: 1e6, play: (reel) => termFilm(reel, name) };

async function make(browser, name) {
  const film = FILMS[name];
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `film-${name}-`));
  const [width, height] = film.view;
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: film.scale, colorScheme: film.scheme, locale: "en-GB" });
  try {
    const page = await context.newPage();
    page.on("pageerror", (e) => {
      throw e;
    });
    const reel = new Reel(page, dir);
    await film.play(reel);
    fs.mkdirSync(OUT, { recursive: true });
    still(path.join(dir, reel.still), path.join(OUT, `${name}.png`));
    let frames = reel.frames;
    if (film.video) {
      mp4(dir, frames, path.join(OUT, `${name}.mp4`));
      frames = frames.map((f) => ({ ms: f.ms, file: `s${f.file}` }));
      run("ffmpeg", ["-v", "error", "-i", "f%05d.png", "-vf", `scale=${film.width}:-2:flags=lanczos`, "-start_number", "0", "sf%05d.png"], dir);
    }
    webp(dir, frames, path.join(OUT, `${name}.webp`), film.limit);
    const seconds = reel.frames.reduce((sum, f) => sum + f.ms, 0) / 1000;
    console.log(`${name}: ${seconds.toFixed(1)} s, ${reel.frames.length} frames drawn, webp ${(size(path.join(OUT, `${name}.webp`)) / 1000).toFixed(0)} kB`);
  } finally {
    await context.close();
    if (!process.env.KEEP_FRAMES) fs.rmSync(dir, { recursive: true, force: true });
  }
}

async function main() {
  const asked = process.argv.slice(2);
  const names = asked.includes("all") ? Object.keys(FILMS) : asked;
  if (!names.length || names.some((n) => !FILMS[n])) {
    console.log(`usage: node tools/films/films.js all | NAME ...\nfilms: ${Object.keys(FILMS).join(", ")}`);
    process.exitCode = 2;
    return;
  }
  const browser = await chromium.launch({ args: ["--mute-audio"] });
  try {
    for (const name of names) await make(browser, name);
  } finally {
    await browser.close();
    if (editing) editing.tool.removeAllListeners("close").kill("SIGINT");
    if (jobDir) fs.rmSync(jobDir, { recursive: true, force: true });
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
