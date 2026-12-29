"use strict";

const LAB = window.LAB;
const $ = (id) => document.getElementById(id);
const audio = $("audio");
const duration = LAB.meta.duration;
const speakers = LAB.meta.speakers.map((s) => s.name);
const passLabel = { pk2: "Parakeet v2", pk3: "Parakeet v3", wv3: "Whisper large-v3", wtu: "Whisper turbo", pl: "Platform", ref: "Reference" };
const trapText = {
  restart: "Restarted words",
  name: "An invented name",
  notation: "A choice of notation",
  numbers: "A run of figures",
  correction: "A speaker corrects a figure",
  gate: "A syllable cut by the noise gate",
  interjection: "A short interjection",
  overlap: "Two people at once",
};
const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
const narrow = () => $("bench").clientWidth < 736;

const label = (name) => passLabel[name] || name;
const spIndex = (name) => Math.max(0, speakers.indexOf(name));
const spColour = (name) => `var(--sp${spIndex(name) % 5})`;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

function clock(t, tenths = true) {
  const whole = tenths ? Math.round(t * 10) / 10 : Math.floor(t);
  const m = Math.floor(whole / 60);
  const s = whole - m * 60;
  return `${String(m).padStart(2, "0")}:${tenths ? s.toFixed(1).padStart(4, "0") : String(s).padStart(2, "0")}`;
}

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "style") node.style.cssText = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...kids.flat(Infinity).filter((k) => k !== null && k !== undefined && k !== false && k !== ""));
  return node;
}

function svgEl(tag, attrs = {}) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

function lastStarted(list, t) {
  let lo = 0;
  let hi = list.length - 1;
  let found = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (list[mid].s <= t) {
      found = mid;
      lo = mid + 1;
    } else hi = mid - 1;
  }
  return found;
}

const traps = LAB.key.lines.filter((l) => l.trap);
const trapsIn = (s, e) => traps.filter((l) => l.s < e + 0.05 && l.e > s - 0.05);
let cardOn = false;
let stopAt = null;
let pending = null;
let fetching = false;

const time = () => (pending === null ? audio.currentTime : pending);

function seek(t) {
  const target = clamp(t, 0, duration - 0.05);
  stopAt = null;
  if (audio.readyState === 0 || fetching) pending = target;
  else audio.currentTime = target;
  update(true);
}

function play() {
  audio.play().catch(() => {
    $("status").textContent = "The browser could not play the audio file.";
  });
}

function toggle() {
  if (audio.paused) play();
  else audio.pause();
}

function playClip(s, e) {
  seek(s);
  stopAt = Math.min(e, duration);
  play();
}

const overview = $("overview");
const canvas = $("map");
let mapGeo = { left: 0, width: 1 };

function cssColour(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function drawOverview() {
  const width = overview.clientWidth;
  if (!width) return;
  const small = width < 640;
  const gutter = small ? 58 : 140;
  const lane = small ? 14 : 16;
  const top = cardOn ? 18 : 2;
  const waveTop = top + speakers.length * lane + 6;
  const waveHeight = small ? 40 : 56;
  const diffTop = waveTop + waveHeight + 6;
  const silentTop = diffTop + 16;
  const height = silentTop + 16;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  canvas.style.height = `${height}px`;
  const c = canvas.getContext("2d");
  c.scale(ratio, ratio);
  const span = width - gutter - 2;
  mapGeo = { left: gutter, width: span };
  const x = (t) => gutter + (t / duration) * span;
  const ink = cssColour("--ink");
  const muted = cssColour("--muted");
  const rule = cssColour("--rule");
  const accent = cssColour("--accent");
  c.font = `${small ? 11 : 12}px system-ui, sans-serif`;
  c.textBaseline = "middle";

  speakers.forEach((name, i) => {
    const y = top + i * lane;
    const colour = cssColour(`--sp${i % 5}`);
    c.fillStyle = colour;
    c.fillText(small ? name.split(" ")[0] : name, 0, y + lane / 2);
    c.fillStyle = rule;
    c.fillRect(gutter, y + lane / 2, span, 1);
    c.fillStyle = colour;
    for (const turn of LAB.turns) if (turn.sp === name) c.fillRect(x(turn.s), y + 2, Math.max(2, x(turn.e) - x(turn.s)), lane - 4);
  });

  c.fillStyle = muted;
  c.fillText("Sound", 0, waveTop + waveHeight / 2);
  c.fillText("Differ", 0, diffTop + 6);
  c.fillText("Silent", 0, silentTop + 6);
  const loud = Math.max(...LAB.peaks) || 1;
  const columns = Math.floor(span);
  for (let i = 0; i < columns; i += 1) {
    const a = Math.floor((i / columns) * LAB.peaks.length);
    const b = Math.max(a + 1, Math.floor(((i + 1) / columns) * LAB.peaks.length));
    let top_ = 0;
    for (let k = a; k < b; k += 1) top_ = Math.max(top_, LAB.peaks[k]);
    const h = Math.max(1, Math.sqrt(top_ / loud) * waveHeight);
    c.fillRect(gutter + i, waveTop + (waveHeight - h) / 2, 1, h);
  }
  c.fillStyle = accent;
  for (const r of LAB.regions) if (r.differ.length) c.fillRect(x(r.t) - 1, diffTop, 2, 12);
  c.fillStyle = ink;
  for (const [s, e] of LAB.silence) c.fillRect(x(s), silentTop + 2, Math.max(0.6, x(e) - x(s)), 8);

  if (cardOn) {
    c.fillStyle = accent;
    c.fillText("Traps", 0, 8);
    for (const trap of traps) {
      const at = x(trap.s);
      c.fillRect(at - 0.75, 2, 1.5, waveTop + waveHeight - 2);
      c.beginPath();
      c.moveTo(at, 2);
      c.lineTo(at + 9, 6);
      c.lineTo(at, 10);
      c.fill();
    }
    c.strokeStyle = accent;
    c.lineWidth = 2;
    for (const [s, e] of LAB.key.gate) c.strokeRect(x(s) - 2, silentTop, Math.max(5, x(e) - x(s) + 4), 12);
  }
  moveCursor();
}

function moveCursor() {
  $("cursor").style.left = `${mapGeo.left + (time() / duration) * mapGeo.width}px`;
}

function seekFromPointer(event) {
  const box = overview.getBoundingClientRect();
  seek(((event.clientX - box.left - mapGeo.left) / mapGeo.width) * duration);
}

overview.addEventListener("pointerdown", (event) => {
  overview.setPointerCapture(event.pointerId);
  seekFromPointer(event);
});
overview.addEventListener("pointermove", (event) => {
  if (overview.hasPointerCapture(event.pointerId)) seekFromPointer(event);
});
overview.addEventListener("keydown", (event) => {
  const step = { PageUp: 30, PageDown: -30, ArrowUp: 2, ArrowDown: -2 }[event.key];
  if (event.key === "Home") seek(0);
  else if (event.key === "End") seek(duration);
  else if (step) seek(time() + step);
  else return;
  event.preventDefault();
});

const keyLines = LAB.key.lines.map((l, i, all) => ({ ...l, second: all.slice(0, i).some((o) => o.e > l.s && o.s < l.e) }));
const bench = $("bench");
const view = { pps: 90, seconds: 12, from: 1, to: 0, width: 0, lanes: {}, rows: {}, voice: [] };

function voiceRuns() {
  const lead = [...LAB.voice.lead];
  for (let i = 1; i < lead.length; i += 1) {
    if (lead[i] !== -1) continue;
    let j = i;
    while (j < lead.length && lead[j] === -1) j += 1;
    if (j - i <= 4 && j < lead.length && lead[j] === lead[i - 1]) lead.fill(lead[j], i, j);
    i = j;
  }
  const step = duration / lead.length > 0.12 ? duration / lead.length : 0.1;
  const runs = [];
  lead.forEach((who, i) => {
    const sure = LAB.voice.margin[i] >= 2;
    const last = runs[runs.length - 1];
    if (last && last.who === who && last.end === i) {
      last.end = i + 1;
      last.sure += sure ? 1 : 0;
    } else runs.push({ who, start: i, end: i + 1, sure: sure ? 1 : 0 });
  });
  return runs
    .filter((r) => r.who >= 0)
    .map((r) => ({ name: LAB.voice.names[r.who], s: r.start * step, e: r.end * step, unsure: r.sure < (r.end - r.start) / 2 }));
}

function benchRow(key, title, sub) {
  const name = el("div", { class: "name" }, title, sub ? el("small", {}, sub) : null);
  const strip = el("div", { class: "strip" });
  const track = el("div", { class: "track" }, strip);
  track.addEventListener("click", (event) => {
    const box = strip.getBoundingClientRect();
    seek((event.clientX - box.left) / view.pps);
  });
  const row = el("div", { class: `row ${key}` }, name, track);
  view.rows[key] = { row, name, strip, track };
  bench.append(row);
}

function buildBench() {
  view.voice = voiceRuns();
  benchRow("truth", "Answer key", "who really spoke");
  benchRow("voice", "Voice models", " ");
  for (const pass of LAB.passes) benchRow(pass.name, label(pass.name), pass.name === LAB.meta.ref ? "reference pass" : null);
  benchRow("pitch", "Pitch", "60 to 350 Hz");
  benchRow("energy", "Energy", "hatched: digital silence");
  bench.append(el("div", { id: "head", "aria-hidden": "true" }));
  view.rows.truth.row.hidden = !cardOn;
}

function layoutWords(charWidth) {
  for (const pass of LAB.passes) {
    const ends = [-1e9, -1e9];
    const give = view.pps * 0.25;
    view.lanes[pass.name] = pass.words.map((word) => {
      let x = word.s * view.pps;
      const width = word.w.length * charWidth + 4;
      const lane = ends[0] <= x + give ? 0 : ends[1] <= x + give || ends[1] < ends[0] ? 1 : 0;
      x = Math.max(x, ends[lane]);
      ends[lane] = x + width;
      return { x, lane, word };
    });
  }
}

function sizeBench() {
  const width = view.rows.voice.track.clientWidth;
  if (!width) return;
  const probe = el("span", { class: "word", style: "visibility:hidden" }, "0".repeat(20));
  view.rows.voice.track.append(probe);
  const charWidth = (probe.offsetWidth - 2) / 20;
  probe.remove();
  view.width = width;
  view.pps = clamp(width / 7, narrow() ? 130 : 150, 175);
  view.seconds = width / view.pps;
  layoutWords(charWidth);
  view.from = 1;
  view.to = 0;
  drawBench(true);
}

function renderChunk(start) {
  const from = start - view.seconds;
  const to = start + 2 * view.seconds;
  view.from = from;
  view.to = to;
  const pps = view.pps;
  const inside = (s, e) => e >= from && s <= to;
  const place = (s, e) => `left:${s * pps}px;width:${Math.max(3, (e - s) * pps)}px`;

  for (const pass of LAB.passes) {
    const nodes = view.lanes[pass.name]
      .filter((p) => inside(p.word.s, p.word.e))
      .map((p) => {
        const w = p.word;
        const node = el(
          "span",
          {
            class: `word${w.d ? " diff" : ""}${w.p < 0.7 ? " low" : ""}`,
            style: `left:${p.x}px;top:calc(0.25rem + var(--lane) * ${p.lane})`,
            title: `${clock(w.s)}, confidence ${w.p.toFixed(2)}${w.d ? ", passes disagree here" : ""}`,
          },
          w.w,
        );
        node.dataset.s = w.s;
        node.dataset.e = w.e;
        return node;
      });
    view.rows[pass.name].strip.replaceChildren(...nodes);
  }

  const labelled = (s, e, text, extra) => {
    const nodes = [];
    const width = (e - s) * pps;
    for (let at = 0; at < width - 24 || at === 0; at += 260) nodes.push(el("span", { style: `left:${at}px` }, text));
    return nodes.concat(extra || []);
  };
  view.rows.voice.strip.replaceChildren(
    ...view.voice
      .filter((r) => inside(r.s, r.e))
      .map((r) =>
        el(
          "div",
          { class: `block${r.unsure ? " unsure" : ""}`, style: `${place(r.s, r.e)};--c:${spColour(r.name)}`, title: r.unsure ? `${r.name}, small margin` : r.name },
          labelled(r.s, r.e, r.name),
        ),
      ),
  );

  view.rows.truth.strip.replaceChildren(
    ...keyLines
      .filter((l) => inside(l.s, l.e))
      .map((l) =>
        el(
          "div",
          { class: `block${l.trap ? " trap" : ""}${l.second ? " second" : ""}`, style: `${place(l.s, l.e)};--c:${spColour(l.name)}`, title: l.trap ? `${l.name}. ${trapText[l.trap] || l.trap}` : l.name },
          labelled(l.s, l.e, l.name, l.trap ? el("b", {}, `trap: ${l.trap}`) : null),
        ),
      ),
    ...LAB.key.gate.filter(([s, e]) => inside(s, e)).map(([s, e]) => el("div", { class: "gatespan", style: place(s, e), title: "Planted noise gate cut" })),
  );

  drawPitch(from, to);
  drawEnergy(from, to);
}

function drawPitch(from, to) {
  const strip = view.rows.pitch.strip;
  const height = view.rows.pitch.track.clientHeight;
  const step = 0.02;
  const low = Math.log(60);
  const high = Math.log(350);
  let path = "";
  let pen = false;
  const end = Math.min(LAB.pitch.length, Math.ceil(to / step));
  for (let i = Math.max(0, Math.floor(from / step)); i < end; i += 1) {
    const hz = LAB.pitch[i];
    if (hz === null) {
      pen = false;
      continue;
    }
    const y = height - 4 - ((clamp(Math.log(hz), low, high) - low) / (high - low)) * (height - 8);
    path += `${pen ? "L" : "M"}${(i * step * view.pps).toFixed(1)} ${y.toFixed(1)}`;
    pen = true;
  }
  const svg = svgEl("svg", { width: 1, height, "aria-hidden": "true" });
  svg.append(svgEl("path", { class: "f0", d: path }));
  strip.replaceChildren(svg);
}

function drawEnergy(from, to) {
  const strip = view.rows.energy.strip;
  const height = view.rows.energy.track.clientHeight;
  const step = 0.05;
  const loud = Math.max(...LAB.peaks) || 1;
  const first = Math.max(0, Math.floor(from / step));
  const end = Math.min(LAB.peaks.length, Math.ceil(to / step));
  const upper = [];
  const lower = [];
  for (let i = first; i < end; i += 1) {
    const h = Math.sqrt(LAB.peaks[i] / loud) * (height / 2 - 3);
    const x = ((i + 0.5) * step * view.pps).toFixed(1);
    upper.push(`${x} ${(height / 2 - h).toFixed(1)}`);
    lower.unshift(`${x} ${(height / 2 + h).toFixed(1)}`);
  }
  const svg = svgEl("svg", { width: 1, height, "aria-hidden": "true" });
  const defs = svgEl("defs");
  const pattern = svgEl("pattern", { id: "hatch", width: 5, height: 5, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
  pattern.append(svgEl("line", { class: "hatch", x1: 0, y1: 0, x2: 0, y2: 5 }));
  defs.append(pattern);
  svg.append(defs);
  if (upper.length) svg.append(svgEl("path", { class: "wave", d: `M${upper.concat(lower).join("L")}Z` }));
  for (const [s, e] of LAB.silence) {
    if (e < from || s > to) continue;
    svg.append(svgEl("rect", { class: "gap", x: s * view.pps, y: 4, width: Math.max(2, (e - s) * view.pps), height: height - 8 }));
  }
  strip.replaceChildren(svg);
}

function drawBench(force) {
  if (!view.width) return;
  const t = time();
  const page = view.seconds * 0.8;
  const start = reduced.matches ? Math.floor(t / page) * page - view.seconds * 0.05 : t - view.seconds * 0.4;
  if (force || start < view.from || start + view.seconds > view.to) renderChunk(start);
  const shift = `translate3d(${(-start * view.pps).toFixed(1)}px,0,0)`;
  for (const row of Object.values(view.rows)) row.strip.style.transform = shift;
  const track = view.rows.voice.track;
  $("head").style.left = `${track.offsetLeft + (t - start) * view.pps - 1}px`;
  for (const node of bench.querySelectorAll(".word")) node.classList.toggle("now", t >= +node.dataset.s && t < +node.dataset.e);
  const speaking = view.voice.find((r) => t >= r.s && t < r.e);
  view.rows.voice.name.querySelector("small").textContent = speaking ? speaking.name : "no voice";
}

const tabs = [...document.querySelectorAll('[role="tab"]')];

function openTab(tab, focus) {
  for (const other of tabs) {
    const on = other === tab;
    other.setAttribute("aria-selected", String(on));
    other.tabIndex = on ? 0 : -1;
    $(other.getAttribute("aria-controls")).hidden = !on;
  }
  if (focus) tab.focus();
  currentWord = -1;
  update(true);
}

tabs.forEach((tab, i) => {
  tab.addEventListener("click", () => openTab(tab));
  tab.addEventListener("keydown", (event) => {
    const to = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[event.key];
    if (to === undefined) return;
    event.preventDefault();
    openTab(tabs[(to + tabs.length) % tabs.length], true);
  });
});

const chips = (s, e) => trapsIn(s, e).map((l) => el("span", { class: "chip" }, `trap: ${l.trap}`));
const heardText = (text) => text || "(nothing)";
let openRegion = null;
let disputeList = null;

function preview(region) {
  const over = region.overruled;
  if (over) return [`${over.pre} [`, el("em", {}, heardText(over.heard)), " / ", el("em", {}, heardText(over.final)), `] ${over.post}`];
  if (region.agreed) return [`[${region.final}]`];
  const other = region.differ.map((n) => region[n]).find((text) => text !== region.ref);
  return [`${region.pre} [`, el("em", {}, heardText(region.ref)), " / ", el("em", {}, heardText(other)), `] ${region.post}`];
}

function candidateText(text, all) {
  const bare = (word) => word.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
  const sets = all.map((c) => new Set(c.split(/\s+/).map(bare)));
  return text.split(/(\s+)/).map((word) => (word.trim() && !sets.every((set) => set.has(bare(word))) ? el("u", {}, word) : word));
}

function scoreBlock(id, number, ids) {
  const job = LAB.scores[id];
  const models = [...new Set(job.table.flatMap((row) => Object.keys(row.logp)))].sort().reverse();
  const texts = job.table.map((row) => row.text);
  const columns = models.map((model) => {
    const rows = job.table.filter((row) => model in row.logp).sort((a, b) => b.logp[model] - a.logp[model]);
    const worst = Math.max(...rows.map((row) => Math.abs(row.logp[model]))) || 1;
    const gap = rows.length > 1 ? rows[0].logp[model] - rows[1].logp[model] : 0;
    return el(
      "div",
      {},
      el("h4", {}, `${label(model)}: gap ${gap.toFixed(2)}${gap < 1.5 ? ", a close call" : ""}`),
      rows.map((row, i) =>
        el(
          "div",
          { class: `cand${i ? "" : " best"}` },
          el("div", {}, candidateText(row.text, texts)),
          el(
            "div",
            { class: "bar" },
            el("span", { "aria-hidden": "true" }, el("i", { style: `width:${(100 * Math.abs(row.logp[model])) / worst}%` })),
            el("span", {}, `${row.logp[model].toFixed(2)}${i ? "" : " best"}`),
          ),
        ),
      ),
    );
  });
  const many = ids.length > 1;
  return el(
    "div",
    { class: many ? "clipset" : null },
    many
      ? el(
          "div",
          { class: "cliphead" },
          el("h3", {}, `Scored clip ${number + 1} of ${ids.length}`),
          el("button", { type: "button", "aria-label": `Play scored clip ${number + 1}`, onclick: () => playClip(job.span[0], job.span[1]) }, `Play ${clock(job.span[0])} to ${clock(job.span[1])}`),
        )
      : null,
    el("h4", {}, "Candidates scored against the audio"),
    el("p", { class: "hint" }, `Log-likelihood of each wording, given the clip from ${clock(job.span[0])} to ${clock(job.span[1])}. Nearer to zero is more likely, so the shorter bar wins.`),
    el("div", { class: "models" }, columns),
    el("h4", {}, "What each model hears in the clip on its own"),
    el("dl", { class: "heard" }, Object.entries(job.free).map(([model, text]) => [el("dt", {}, label(model)), el("dd", {}, text)])),
  );
}

function detail(region) {
  const names = LAB.passes.map((p) => p.name);
  const rows = region.agreed
    ? []
    : [LAB.meta.ref, ...names.filter((n) => n !== LAB.meta.ref), "pl"]
        .map((n) => [n, n === LAB.meta.ref ? region.ref : region[n]])
        .filter(([, text]) => text !== undefined);
  const trapNotes = trapsIn(region.s, region.e).map((l) =>
    el("p", { class: "chip" }, `Planted trap, ${(trapText[l.trap] || l.trap).toLowerCase()}. Said by ${l.name}: “${l.spoken}”`),
  );
  return el(
    "div",
    { class: "detail", id: `d-${region.id}` },
    el("button", { type: "button", class: "clip", onclick: () => playClip(region.s - 2, region.e + 1.5) }, "Play the clip"),
    trapNotes,
    region.agreed
      ? el("p", {}, region.overruled
          ? `All four passes wrote “${heardText(region.overruled.heard)}”. The finished transcript says “${heardText(region.overruled.final)}”: here the operator overruled them.`
          : "All passes agree here. It was checked anyway, because agreement is not proof.")
      : [el("h4", {}, "What each one heard, normalised"), el("dl", { class: "heard" }, rows.map(([n, text]) => [el("dt", {}, label(n)), el("dd", {}, heardText(text))]))],
    region.jobs.map(scoreBlock),
    el("h4", {}, "In the finished transcript"),
    el("p", { class: "finalwords" }, region.agreed ? region.final : [`${region.final_pre} `, el("strong", {}, heardText(region.final)), ` ${region.final_post}`]),
    region.note.map((text) => el("p", {}, el("strong", {}, "From the operator’s note. "), text)),
  );
}

function setDispute(id, scroll) {
  openRegion = id;
  for (const item of disputeList.children) {
    const button = item.firstElementChild;
    const on = button.dataset.id === id;
    button.setAttribute("aria-expanded", String(on));
    if (item.children.length > 1) item.lastElementChild.remove();
    if (on) {
      item.append(detail(LAB.regions.find((r) => r.id === id)));
      if (scroll) item.scrollIntoView({ block: "start" });
    }
  }
}

function buildDisputes() {
  disputeList = el(
    "ul",
    { class: "disputes" },
    LAB.regions.map((region) =>
      el(
        "li",
        {},
        el(
          "button",
          {
            type: "button",
            class: "row-button",
            "data-id": region.id,
            "aria-expanded": "false",
            onclick: () => {
              const open = openRegion !== region.id;
              if (open) seek(region.s - 2);
              setDispute(open ? region.id : null);
            },
          },
          el("span", { class: "when" }, clock(region.t)),
          el("span", { class: "differs" }, region.overruled ? "All agree, overruled" : region.agreed ? "All agree, checked" : `${region.differ.map(label).join(", ")} differ${region.differ.length > 1 ? "" : "s"}`, chips(region.s, region.e)),
          el("span", { class: "preview" }, preview(region)),
        ),
      ),
    ),
  );
  const count = LAB.regions.filter((r) => !r.agreed).length;
  $("p-disputes").append(
    el("p", { class: "hint" }, `${count} regions where a pass differs from the reference pass, ${label(LAB.meta.ref)}, and any clip scored where they all agree. A region opens to show the evidence.`),
    disputeList,
  );
}

function stepDispute(direction) {
  openTab($("t-disputes"));
  const list = LAB.regions;
  let index = list.findIndex((r) => r.id === openRegion);
  if (index < 0) {
    const t = time();
    index = direction > 0 ? list.findIndex((r) => r.t > t) - 1 : list.filter((r) => r.t < t).length;
    if (direction > 0 && index < -1) index = list.length - 2;
  }
  const region = list[(index + direction + list.length) % list.length];
  seek(region.s - 2);
  setDispute(region.id, true);
  disputeList.querySelector(`[data-id="${region.id}"]`).focus({ preventScroll: true });
}

let finalWords = [];
let currentWord = -1;

function buildTranscript() {
  const seen = new Set();
  const turns = LAB.final.map((turn) =>
    el(
      "article",
      { class: "turn", style: `--c:${spColour(turn.sp)}` },
      el(
        "header",
        {},
        el("span", { class: "who" }, turn.sp),
        el("button", { type: "button", class: "stamp", "aria-label": `Play from ${clock(turn.s, false)}, ${turn.sp}`, onclick: () => (seek(turn.s), play()) }, clock(turn.s, false)),
      ),
      turn.paras.map((para) =>
        el(
          "p",
          {},
          para.map((word) => {
            const hit = traps.find((l) => l.name === turn.sp && word.s >= l.s - 0.15 && word.s < l.e);
            const note = hit && !seen.has(hit) ? el("span", { class: "trapnote" }, `trap: ${hit.trap}`) : null;
            if (hit) seen.add(hit);
            const node = el("span", { class: `w${hit ? " trapped" : ""}` }, word.w);
            node.dataset.s = word.s;
            finalWords.push({ s: word.s, e: word.e, node });
            return [note, node, " "];
          }),
        ),
      ),
    ),
  );
  const box = el("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": "Finished transcript" }, turns);
  box.addEventListener("click", (event) => {
    if (event.target.classList.contains("w")) seek(+event.target.dataset.s + 0.001);
  });
  $("p-transcript").append(el("p", { class: "hint" }, "The finished, clean verbatim transcript of the demo job. Click a word to move there."), box);
}

function followWord(force) {
  let index = lastStarted(finalWords, time() + 0.005);
  if (index >= 0 && time() > finalWords[index].e + 1.5) index = -1;
  if (index === currentWord && !force) return;
  if (currentWord >= 0) finalWords[currentWord].node.classList.remove("now");
  currentWord = index;
  if (index < 0) return;
  const node = finalWords[index].node;
  node.classList.add("now");
  const box = node.closest(".scroll");
  if (!box.offsetParent) return;
  const at = node.getBoundingClientRect().top - box.getBoundingClientRect().top;
  if (at < box.clientHeight * 0.15 || at > box.clientHeight * 0.75) {
    box.scrollTo({ top: box.scrollTop + at - box.clientHeight * 0.3, behavior: "auto" });
  }
}

let saidCount = 0;

function playMark(mark) {
  return el("button", { type: "button", class: "at", "aria-label": `Play from ${clock(mark.s)}`, onclick: () => playClip(mark.s - 1.5, mark.e + 1.5) }, `▶ ${clock(mark.s)}`);
}

function marked(text, marks) {
  const out = [];
  let at = 0;
  for (const mark of marks) {
    const err = LAB.platform.errors.find((e) => e.id === mark.err);
    const id = `said-${(saidCount += 1)}`;
    out.push(text.slice(at, mark.a));
    out.push(
      el("mark", { class: mark.missing ? "missing" : null, "data-err": mark.err, "aria-describedby": id }, mark.missing ? "missing here" : text.slice(mark.a, mark.b)),
      el("span", { class: "said", id }, `${err.what[0].toUpperCase()}${err.what.slice(1)}. ${mark.missing ? "Said" : "Truth"}: ${mark.said}`),
      playMark(mark),
    );
    at = mark.b;
  }
  out.push(text.slice(at));
  return out;
}

function buildPlatform() {
  const lost = LAB.platform.errors.filter((e) => !e.placed);
  const turns = LAB.platform.turns.map((turn) =>
    el(
      "article",
      { class: "turn", style: `--c:${spColour(turn.who)}` },
      el(
        "header",
        {},
        el("span", { class: "who" }, marked(turn.sp, turn.label_marks)),
        el("button", { type: "button", class: "stamp", "aria-label": `Play from ${clock(turn.s, false)}`, onclick: () => (seek(turn.s), play()) }, `${clock(turn.s, false)} to ${clock(turn.e, false)}`),
      ),
      turn.paras.map((para) => el("p", {}, marked(para.text, para.marks))),
    ),
  );
  $("p-platform").append(
    el("p", { class: "hint" }, "The platform transcript as delivered. It was written for this demo, with the faults such transcripts have. Switch the test card on to see each planted error beside what was said, with its time."),
    el(
      "div",
      { class: "scroll", tabindex: "0", role: "region", "aria-label": "Platform transcript" },
      turns,
      lost.length ? el("div", { class: "chip" }, "Not placed in the text: ", lost.map((e) => `${e.what} (${e.platform})`).join("; ")) : null,
    ),
  );
}

const resultOrder = ["platform", "pk2", "pk3", "wv3", "wtu", "voice_models", "final"];

function resultTables(results) {
  const names = { platform: "Platform transcript", voice_models: "Voice models, first run", final: "Finished transcript", ...results.labels };
  const title = (n) => names[n] || label(n);
  const ordered = (object) => resultOrder.filter((n) => n in object).map((n) => [n, object[n]]);
  const table = (caption, columns, rows, extra) =>
    el(
      "div",
      { class: `wide${extra ? ` ${extra}` : ""}`, tabindex: "0", role: "region", "aria-label": caption },
      el(
        "table",
        {},
        el("caption", {}, caption),
        el("thead", {}, el("tr", {}, columns.map((c) => el("th", { scope: "col" }, c)))),
        el("tbody", {}, rows.map(([name, ...cells]) => el("tr", {}, el("th", { scope: "row" }, name), cells.map((c) => el("td", {}, String(c)))))),
      ),
    );
  const percent = (x) => `${(x * 100).toFixed(1)}%`;
  const words = (key) => ordered(results[key]).map(([n, v]) => [title(n), v.errors, percent(v.wer)]);
  const size = results.key_words || {};
  const against = (n) => (n ? `, ${n} words` : "");
  const outcome = (value) => (value === null || value === undefined ? "n/a" : value === true ? "yes" : value === false ? "no" : value);
  const columns = resultOrder.filter((n) => results.traps?.some((t) => n in t.results));
  return [
    el("h3", {}, "Results"),
    el("p", { class: "hint" }, "From demo/results.json, scored against the answer key of this synthetic call."),
    el(
      "div",
      { class: "tables" },
      results.verbatim ? table(`Verbatim${against(size.spoken)}`, ["Transcript", "Errors", "Word error rate"], words("verbatim")) : null,
      results.clean ? table(`Clean verbatim${against(size.clean)}`, ["Transcript", "Errors", "Word error rate"], words("clean")) : null,
      results.speakers
        ? table("Words with the right speaker", ["Transcript", "Right", "Words", "Share"], ordered(results.speakers).map(([n, v]) => [title(n), v.right, v.words, percent(v.share)]))
        : null,
    ),
    columns.length
      ? el("p", { class: "keyed" }, `The timeline marks ${traps.length} lines and the table below has ${results.traps.length} checks, because some checks, such as the invented sentence and the last words of the call, look at places that have no marked line.`)
      : null,
    columns.length ? table("Trap by trap", ["Trap", ...columns.map(title)], results.traps.map((t) => [t.what, ...columns.map((n) => outcome(t.results[n]))]), "keyed") : null,
  ].filter(Boolean);
}

function buildTest() {
  const panel = $("p-test");
  const phones = LAB.meta.speakers.filter((s) => s.line === "phone").length;
  const list = el(
    "ul",
    { class: "traps" },
    traps.map((l) =>
      el(
        "li",
        {},
        el("div", {}, el("strong", {}, trapText[l.trap] || l.trap), el("p", {}, `${clock(l.s)}, ${l.name}: “${l.spoken}”`), l.clean !== l.spoken ? el("p", { class: "note" }, `Clean verbatim: “${l.clean}”`) : null),
        el("button", { type: "button", "aria-label": `Jump to ${clock(l.s)}, ${trapText[l.trap] || l.trap}`, onclick: () => (seek(l.s - 2), play()) }, "Jump"),
      ),
    ),
  );
  list.id = "trap-list";
  panel.append(
    el(
      "div",
      { class: "prose" },
      el("p", {}, `The demo call is made to test the tool. It has ${speakers.length} synthetic voices: ${speakers.length - phones} in one room and ${phones} on their own phone lines. A noise gate cuts the quiet parts to digital silence.`),
      el("p", {}, "A synthetic call is easier than a real one. Read every result here with that in mind."),
      el("ul", {}, LAB.meta.speakers.map((s) => el("li", {}, el("strong", { style: `color:${spColour(s.name)}` }, s.name), s.role ? `, ${s.role}` : ""))),
      el("h3", {}, "Planted traps"),
      el("p", { id: "trap-off" }, "The answer key is hidden. ", el("button", { type: "button", onclick: () => setCard(true) }, "Switch the test card on")),
      list,
    ),
    ...(LAB.results ? resultTables(LAB.results) : []),
  );
  list.hidden = true;
}

function setCard(on) {
  cardOn = on;
  $("card").setAttribute("aria-checked", String(on));
  document.body.classList.toggle("card", on);
  view.rows.truth.row.hidden = !on;
  $("trap-list").hidden = !on;
  $("trap-off").hidden = on;
  drawOverview();
  drawBench(true);
}

function update(force) {
  const t = time();
  $("now").textContent = clock(t);
  overview.setAttribute("aria-valuenow", String(Math.round(t)));
  const turn = LAB.turns.find((x) => t >= x.s && t <= x.e);
  overview.setAttribute("aria-valuetext", `${clock(t)}${turn ? `, ${turn.sp}` : ""}`);
  moveCursor();
  drawBench(false);
  followWord(force);
}

function frame() {
  if (audio.paused) return;
  if (stopAt !== null && audio.currentTime >= stopAt) {
    stopAt = null;
    audio.pause();
  }
  update(false);
  requestAnimationFrame(frame);
}

audio.addEventListener("play", () => {
  $("play").textContent = "Pause";
  $("status").textContent = "";
  requestAnimationFrame(frame);
});
audio.addEventListener("pause", () => ($("play").textContent = "Play"));
audio.addEventListener("timeupdate", () => update(false));
audio.addEventListener("seeked", () => update(false));
audio.addEventListener("error", () => ($("status").textContent = "The audio file could not be loaded."));
async function prepareAudio() {
  const seekable = audio.seekable.length ? audio.seekable.end(audio.seekable.length - 1) : 0;
  const stuck = seekable < duration - 2 && location.protocol.startsWith("http") && !audio.src.startsWith("blob:");
  if (!stuck) {
    if (pending !== null) audio.currentTime = pending;
    pending = null;
    return;
  }
  pending = time();
  fetching = true;
  const response = await fetch(audio.src);
  const blob = response.ok ? await response.blob() : null;
  fetching = false;
  if (!blob) return;
  const playing = !audio.paused;
  audio.src = URL.createObjectURL(blob);
  audio.playbackRate = +$("speed").value;
  if (playing) play();
}

audio.addEventListener("loadedmetadata", prepareAudio);
if (audio.readyState > 0) prepareAudio();

$("play").addEventListener("click", () => {
  stopAt = null;
  toggle();
});
$("speed").addEventListener("change", (event) => {
  audio.defaultPlaybackRate = +event.target.value;
  audio.playbackRate = +event.target.value;
});
$("card").addEventListener("click", () => setCard(!cardOn));

document.addEventListener("keydown", (event) => {
  if (event.defaultPrevented || event.ctrlKey || event.metaKey) return;
  if (event.key === "[" || event.key === "]") {
    event.preventDefault();
    stepDispute(event.key === "]" ? 1 : -1);
    return;
  }
  if (event.altKey || event.target.matches("select, input, textarea")) return;
  if (event.key === " " && !event.target.matches("button, a")) {
    event.preventDefault();
    stopAt = null;
    toggle();
  } else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
    event.preventDefault();
    seek(time() + (event.key === "ArrowRight" ? 2 : -2));
  }
});

$("total").textContent = clock(duration, false);
overview.setAttribute("aria-valuemax", String(Math.round(duration)));
if (LAB.meta.repo) {
  $("repo").href = LAB.meta.repo;
  $("repo").hidden = false;
}
buildBench();
buildDisputes();
buildTranscript();
buildPlatform();
buildTest();

let lastWidth = 0;
new ResizeObserver(() => {
  if (bench.clientWidth === lastWidth) return;
  lastWidth = bench.clientWidth;
  drawOverview();
  sizeBench();
}).observe(bench);
window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawOverview);
reduced.addEventListener("change", () => drawBench(true));
update(true);
