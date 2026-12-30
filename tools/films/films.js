"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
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
  for (const file of ["final.txt", "jobs.json", "note.md", "speakers-command.txt"]) fs.copyFileSync(path.join(ROOT, "demo", "job", file), path.join(jobDir, file));
  fs.copyFileSync(path.join(ROOT, "demo", "call", "platform-transcript.docx"), path.join(jobDir, "platform-transcript.docx"));
  return jobDir;
}

function words(command) {
  return [...command.matchAll(/"([^"]*)"|(\S+)/g)].map((m) => (m[1] === undefined ? m[2] : m[1]));
}

function output(name) {
  if (outputs[name]) return outputs[name];
  const dir = job();
  let text;
  if (name === "asr") {
    const results = json("demo", "results.json");
    const rows = PASSES.map((pass) => {
      const data = json("demo", "job", "work", `pass_${pass}.json`);
      return `${pass}: ${data.words.length} words in ${data.secs} s`;
    });
    const draft = `draft: work/draft.txt, the text of ${PASSES[0]}, one sentence per line`;
    text = [`audio: ${(results.asr.audio_seconds / 60).toFixed(1)} min`, ...rows, "", draft, "next:  tlab compare work"].join("\n");
  } else if (name === "score") {
    const code = "import json,sys\nfrom transcript_lab.score import report\nreport(json.load(open('jobs.json')), json.load(open('work/scores_jobs.json')))";
    text = run(PYTHON, ["-c", code], dir);
  } else if (name === "note") {
    text = fs.readFileSync(path.join(dir, "note.md"), "utf8");
  } else if (name === "speakers") {
    text = run(TLAB, words(fs.readFileSync(path.join(dir, "speakers-command.txt"), "utf8").trim()).slice(1), dir);
  } else {
    const args = {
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
    caption: "Four transcriptions of one recording, by four different models.",
    command: () => ["$ tlab asr lumavik-q3-2026.mp3 work --prompt \"Lumavik, ...\""],
    lines: (cols) => {
      const p = picker("asr", cols);
      return [...p.one(/^audio/), ...PASSES.flatMap((n) => p.one(new RegExp(`^${n}:`), true)), { text: "" }, ...p.one(/^draft:/), ...p.one(/^next:/)];
    },
  },
  speakers: {
    caption: "The voice models find a caller’s “Okay.” inside an answer. Which caller, you decide.",
    command: () => {
      const [, first] = fs.readFileSync(path.join(ROOT, "demo", "job", "speakers-command.txt"), "utf8").match(/"([^",]+)/);
      return ["$ tlab speakers work --min 0.15", `    --speaker "${first},..." ...`];
    },
    lines: (cols) => {
      const p = picker("speakers", cols);
      return [
        ...p.one(/turns \(reference/),
        ...p.cut(/^Ingrid Dahl +00:01/),
        ...p.cut(/^Marcus Lindqvist +00:25/),
        ...p.cut(/^Helena Brandt +01:38/),
        CUT,
        ...p.one(/^short stretches/),
        ...p.one(/Tom Okafor inside Marcus.*Okay/, true),
        ...p.one(/Sara Whitfield inside Marcus.*Okay/, true),
        CUT,
      ];
    },
  },
  compare: {
    caption: "Where the passes disagree: “year” or “quarter”?",
    command: () => ["$ tlab compare work --platform platform-transcript.docx"],
    lines: (cols) => {
      const p = picker("compare", cols);
      return [CUT, ...p.one(/^00:31/), CUT, ...p.one(/^01:15/), CUT, ...p.one(/^04:00/, true), CUT, ...p.one(/^reference /)];
    },
  },
  score: {
    caption: "Against the audio, “fourth quarter” beats “fourth year”.",
    command: () => ["$ tlab score work jobs.json"],
    lines: (cols) => {
      const [id, job] = shortestClip("fourth quarter", "fourth year");
      const start = find("score", new RegExp(`^== ${id} `));
      const last = job.scores.wv3.length - 1;
      const p = picker("score", cols);
      const wv3 = find("score", /score wv3/, start);
      const qw3 = find("score", /score qw3/, start);
      const all = output("score").map((l) => l.replace(/and we expect to book it in the /i, "... "));
      return [
        CUT,
        { text: all[start] },
        ...PASSES.map((n) => ({ text: clip(all[find("score", new RegExp(`free ${n}:`), start)].replace(/ *\[low:.*$/, " ..."), cols) })),
        ...[wv3, qw3].flatMap((at) => [
          { text: clip(all[at], cols), key: true },
          CUT,
          { text: clip(all[at + last], cols) },
        ]),
        CUT,
      ];
    },
  },
  acoustics: {
    caption: "Three quarters of a second of nothing, inside a sentence.",
    command: () => ["$ tlab acoustics work 02:49.4-02:50.5"],
    lines: () => {
      const all = output("acoustics");
      const row = (t, key) => ({ text: all[find("acoustics", new RegExp(`^ *${t.replace(".", "\\.")} `))], key });
      return [
        { text: all[0] },
        CUT,
        row("169.52"),
        row("169.54"),
        row("169.56", true),
        row("169.58", true),
        CUT,
        row("170.26", true),
        row("170.28", true),
        row("170.30"),
        row("170.32"),
        row("170.34"),
        CUT,
        ...wrap(all[find("acoustics", /^rms 0/)], 60),
      ];
    },
  },
  verify: {
    caption: "Every word that no pass heard is listed, to be defended.",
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
    caption: "The Word file, with the times taken from the passes.",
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
      for (const key of ["voice", "pitch", "truth"]) view.rows[key].row.hidden = true;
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
  await caption(page, "The noise gate cut “un”.\nAll four passes hear “changed”.", { top: true, height: 86, size: 27 });
  await setBench(page, { pps: 124, top: 90 });
  await playBench(reel, { total: 10400, from: 167.45, still: true });
}

const regionAt = (page, start, end, agreed) =>
  page.evaluate(([a, b, all]) => LAB.regions.find((r) => Boolean(r.agreed) === all && r.s < b && r.e > a).id, [start, end, agreed]);

const clipNumber = (page, region, id) => page.evaluate(([r, job]) => LAB.regions.find((x) => x.id === r).jobs.indexOf(job) + 1, [region, id]);

async function showScores(page, region, clip) {
  const number = clip ? await clipNumber(page, region, clip) : 1;
  await page.evaluate((id) => setDispute(id), region);
  const several = await page.evaluate((id) => document.querySelectorAll(`#d-${id} .clipset`).length, region);
  await isolate(page, several ? `#d-${region} .clipset:nth-of-type(${number}) .models` : `#d-${region} .models`);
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
  await playTerm(reel, "asr", look, 4800);
  await playTerm(reel, "speakers", look, 5500);
  await playTerm(reel, "compare", look, 5500);

  await openLab(page);
  await showScores(page, await regionAt(page, 240.4, 241.4, false), shortestClip("fourth quarter", "fourth year")[0]);
  await page.addStyleTag({ content: ".detail { border: 0; box-shadow: none; background: none; font-size: 1.1rem; } .cand { font-size: 1.05rem; margin-bottom: 1.1rem; } h4 { font-size: 1.1rem; } .page { padding: 80px 40px 0; }" });
  await page.evaluate(() => {
    for (const model of document.querySelectorAll(".models > *")) {
      const heading = model.querySelector("h4");
      heading.textContent = heading.textContent.split(":")[0];
      for (const row of [...model.querySelectorAll(".cand")].slice(1, -1)) row.remove();
    }
  });
  await caption(page, "Scored against the audio, “fourth quarter” beats “fourth year”.", band);
  await fadeHold(reel, "dispute", 5200, async () => {});

  await openLab(page);
  await isolate(page, "#bench");
  await caption(page, "Here the noise gate cut the first syllable of “unchanged”.", band);
  await page.addStyleTag({ content: "#bench { --lane: 1.7rem; --label: 10rem; font-size: 16px; } #bench .row > .name { font-size: 16px; }" });
  await setBench(page, { pps: 180, top: 52 });
  await playBench(reel, { total: 8400, from: 167.5, still: true, rate: 0.85 });

  await openLab(page);
  await showScores(page, await regionAt(page, 169.6, 170.5, true));
  await page.addStyleTag({ content: ".detail { border: 0; box-shadow: none; background: none; } .cand { font-size: 1.3rem; margin-bottom: 1.4rem; } h4 { font-size: 1.15rem; } .page { padding: 110px 40px 0; }" });
  await caption(page, "The audio says “changed”, and it cannot settle this.", band);
  await fadeHold(reel, "margin", 5200, async () => {});

  await page.goto(STAGE);
  const note = output("note");
  const at = find("note", /^## Where the audio could not decide/);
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
  const results = json("demo", "results.json");
  const closing = { ...card, title: "Transcript Lab", text: [`Finished transcript: ${results.clean.final.errors} word errors against the answer key of this synthetic call.`, "A real call is harder."] };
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
  walkthrough: { view: [960, 540], scale: 2, scheme: "light", limit: 8e6, play: walkthrough, video: true, width: 960 },
};
const HEIGHTS = { asr: 340, speakers: 480, compare: 455, score: 470, acoustics: 490, verify: 420, docx: 385 };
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
    if (jobDir) fs.rmSync(jobDir, { recursive: true, force: true });
  }
}

main();
