"use strict";

const $ = (id) => document.getElementById(id);
const sound = $("sound");
const makers = { co2: "Cohere", ed2: "Edda", pk3: "Parakeet", wv3: "Whisper", qw3: "Qwen" };
const kinds = {
  number: "A number", not: "A \"not\"", name: "A name", silence: "Silence in a sentence", "another voice": "Another voice",
  word: "A word", "small word": "A small word",
};
const order = Object.keys(kinds);

let job = null;
let places = new Map();
let doc = null;
let past = [];
let at = null;
let sorted = "importance";
let checked = null;
let made = [];
let flat = [];
let views = new WeakMap();
let cursor = null;
let editing = null;
let stopAt = null;
let saving = null;
let unsaved = false;
let gone = false;

function make(tag, props = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else if (key in node && typeof value !== "string") node[key] = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...kids.flat(Infinity).filter((kid) => kid !== null && kid !== undefined && kid !== false && kid !== ""));
  return node;
}

const button = (text, onclick, props = {}) => make("button", { type: "button", onclick, ...props }, text);
const pad = (n) => String(n).padStart(2, "0");

function clock(t, tenths = false) {
  const s = Math.floor(t);
  const front = s >= 3600 ? `${Math.floor(s / 3600)}:` : "";
  return `${front}${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}${tenths ? `.${Math.floor((t - s) * 10)}` : ""}`;
}

const isSlot = (item) => !Array.isArray(item);
const wordsOf = (items) => items.flatMap((item) => (isSlot(item) ? item.words : [item]));
const textOf = (items) => wordsOf(items).map((w) => w[0]).join(" ");
const split = (text) => text.split(/\s+/).filter(Boolean);
const bare = (word) => word.toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}%]+$/gu, "");

function spread(texts, start, end) {
  const size = texts.reduce((n, w) => n + w.length + 1, 0) || 1;
  let done = 0;
  return texts.map((w) => {
    const s = start + ((end - start) * done) / size;
    done += w.length + 1;
    return [w, Math.round(s * 100) / 100, Math.round((start + ((end - start) * (done - 1)) / size) * 100) / 100];
  });
}

function firstDocument() {
  const marks = job.marks;
  const heads = new Set(marks.filter((m) => m.i1 > m.i0).map((m) => m.i0));
  let k = 0;
  const turns = job.turns.map((turn) => ({
    sp: turn.sp,
    paras: turn.paras.map(([a, b]) => {
      const items = [];
      let i = a;
      while (i < b || (k < marks.length && marks[k].i0 <= b && marks[k].i1 <= b && b === job.words.length)) {
        const mark = marks[k];
        if (mark && mark.i0 <= i) {
          const wide = mark.kind === "silence" && !heads.has(mark.i0) && mark.i0 === i && i < b ? 1 : 0;
          const end = Math.min(b, Math.max(i, mark.i1 + wide));
          items.push({ m: mark.id, words: job.words.slice(i, end), done: Boolean(mark.settled) });
          i = end;
          k += 1;
        } else if (i < b) {
          items.push(job.words[i]);
          i += 1;
        } else break;
      }
      return items;
    }),
  }));
  return { turns, called: {} };
}

function slots() {
  const out = [];
  doc.turns.forEach((turn, t) => turn.paras.forEach((para, p) => para.forEach((item, k) => {
    if (isSlot(item)) out.push({ t, p, k, item, mark: places.get(item.m) });
  })));
  return out;
}

function listed() {
  const all = slots();
  if (sorted === "importance") all.sort((a, b) => order.indexOf(a.mark.kind) - order.indexOf(b.mark.kind));
  return all;
}

function change(turns, next = at, called = doc.called) {
  past.push({ doc, at });
  if (past.length > 300) past.shift();
  doc = { turns, called };
  at = next;
  checked = null;
  render();
  save();
}

function replaced(list, k, ...items) {
  return [...list.slice(0, k), ...items, ...list.slice(k + 1)];
}

function withItem(spot, item) {
  const turn = doc.turns[spot.t];
  const para = replaced(turn.paras[spot.p], spot.k, item);
  return replaced(doc.turns, spot.t, { ...turn, paras: replaced(turn.paras, spot.p, para) });
}

function neighbours(spot) {
  const words = [];
  let i = 0;
  doc.turns[spot.t].paras.forEach((para, p) => para.forEach((item, k) => {
    if (p === spot.p && k === spot.k) i = words.length;
    words.push(...(isSlot(item) ? item.words : [item]));
  }));
  return { words, i, j: i + spot.item.words.length };
}

function settle(spot, text) {
  const mark = spot.mark;
  const said = split(text);
  const words = text === textOf(spot.item.words) ? spot.item.words : spread(said, mark.t, Math.max(mark.e, mark.t + 0.05 * said.length));
  const open = listed().filter((s) => !s.item.done);
  const here = open.findIndex((s) => s.item.m === spot.item.m);
  const next = open[here + 1] || open.find((s) => s.item.m !== spot.item.m);
  change(withItem(spot, { ...spot.item, words, done: true }), next ? next.item.m : null);
  if (next) hear();
}

const speaking = (mark) => doc.called[mark.who] || mark.who;

function under(spot) {
  const rest = doc.turns[spot.t].paras[spot.p].slice(spot.k + 1);
  const end = rest.findIndex((item) => isSlot(item) || (item[1] + item[2]) / 2 > spot.mark.e + 0.1);
  return end < 0 ? rest : rest.slice(0, end);
}

function putIn(spot, name, words, taken = 0) {
  const turn = doc.turns[spot.t];
  const para = turn.paras[spot.p];
  const said = (paras) => wordsOf(paras.flat()).length > 0;
  const before = [...turn.paras.slice(0, spot.p), para.slice(0, spot.k)].filter((p) => p.length);
  const after = [[{ ...spot.item, done: true }, ...para.slice(spot.k + 1 + taken)], ...turn.paras.slice(spot.p + 1)];
  const own = { sp: name, paras: [[...(said(before) ? [] : before.flat()), ...words, ...(said(after) ? [] : after.flat())]] };
  const turns = replaced(doc.turns, spot.t, ...[said(before) && { ...turn, paras: before }, own, said(after) && { ...turn, paras: after }].filter(Boolean));
  let k = turns.indexOf(own);
  if (k && turns[k - 1].sp === name) {
    k -= 1;
    turns.splice(k, 2, together(turns[k], own));
  }
  if (turns[k + 1] && turns[k + 1].sp === name) turns.splice(k, 2, together(turns[k], turns[k + 1]));
  const open = listed().filter((s) => !s.item.done && s.item.m !== spot.item.m);
  change(turns, open.length ? open[0].item.m : null);
}

function together(above, below) {
  return { ...above, paras: [...above.paras.slice(0, -1), [...above.paras[above.paras.length - 1], ...below.paras[0]], ...below.paras.slice(1)] };
}

function step(way) {
  const all = listed();
  if (!all.length) return;
  const here = all.findIndex((s) => s.item.m === at);
  at = all[(here + way + all.length) % all.length].item.m;
  render();
  hear();
}

function select(id) {
  at = id;
  render();
  hear();
}

function hear() {
  const spot = slots().find((s) => s.item.m === at);
  if (!spot) return;
  const { words, i, j } = neighbours(spot);
  const from = words[Math.max(0, i - 6)] || [0, spot.mark.t];
  const to = words[Math.min(words.length - 1, j + 3)] || [0, 0, spot.mark.e];
  play(Math.max(from[1], spot.mark.t - 4) - 0.1, Math.min(Math.max(to[2], spot.mark.e), spot.mark.e + 3) + 0.15);
}

function play(from, to = null) {
  sound.currentTime = Math.max(0, from);
  stopAt = to;
  sound.play().catch(() => {});
}

function toggle() {
  if (sound.paused) {
    stopAt = null;
    sound.play().catch(() => {});
  } else sound.pause();
}

const names = () => [...new Set(doc.turns.map((turn) => turn.sp))];
const colour = (name) => `v${names().indexOf(name) % 5}`;

function rename(from, to) {
  const name = to.trim().replace(/\s+/g, " ");
  if (!name || name === from) return render();
  const called = { ...doc.called };
  for (const mark of job.marks) if (mark.who && speaking(mark) === from) called[mark.who] = name;
  return change(doc.turns.map((turn) => (turn.sp === from ? { ...turn, sp: name } : turn)), at, called);
}

function matches(a, b) {
  const wide = b.length + 1;
  const best = new Uint16Array((a.length + 1) * wide);
  for (let i = a.length - 1; i >= 0; i -= 1) {
    for (let j = b.length - 1; j >= 0; j -= 1) {
      best[i * wide + j] = a[i] === b[j] ? best[(i + 1) * wide + j + 1] + 1 : Math.max(best[(i + 1) * wide + j], best[i * wide + j + 1]);
    }
  }
  const pairs = [];
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    if (a[i] === b[j]) pairs.push([i++, j++]);
    else if (best[(i + 1) * wide + j] >= best[i * wide + j + 1]) i += 1;
    else j += 1;
  }
  return pairs;
}

function retimed(items, texts) {
  const old = [];
  const held = [];
  for (const item of items) {
    const from = old.length;
    old.push(...(isSlot(item) ? item.words : [item]));
    if (isSlot(item)) held.push({ item, from, to: old.length });
  }
  const start = old.length ? old[0][1] : 0;
  const end = old.length ? old[old.length - 1][2] : start;
  const place = new Map(matches(old.map((w) => bare(w[0])), texts.map(bare)));
  const words = texts.map(() => null);
  for (const [i, j] of place) words[j] = [texts[j], old[i][1], old[i][2]];
  for (let j = 0; j < words.length; j += 1) {
    if (words[j]) continue;
    let k = j;
    while (k < words.length && !words[k]) k += 1;
    const from = j ? words[j - 1][2] : start;
    const to = k < words.length ? words[k][1] : end;
    spread(texts.slice(j, k), from, Math.max(from, to)).forEach((w, d) => { words[j + d] = w; });
    j = k;
  }
  const out = [];
  let done = 0;
  for (const { item, from, to } of held) {
    const kept = item.words.every((w, d) => place.has(from + d) && texts[place.get(from + d)] === w[0] && place.get(from + d) === place.get(from) + d);
    const spot = to > from ? place.get(from) : place.has(from) ? place.get(from) : place.has(from - 1) ? place.get(from - 1) + 1 : undefined;
    if (!kept || spot === undefined || spot < done) continue;
    out.push(...words.slice(done, spot), { ...item, words: words.slice(spot, spot + to - from) });
    done = spot + to - from;
  }
  return [...out, ...words.slice(done)];
}

function finishEdit(text) {
  const { t, p } = editing;
  editing = null;
  const turn = doc.turns[t];
  if (text === null || text.trim() === textOf(turn.paras[p])) return render();
  const blocks = text.split(/\n\s*\n/).map(split).filter((words) => words.length);
  const items = retimed(turn.paras[p], blocks.flat());
  const paras = [];
  let k = 0;
  for (const block of blocks) {
    const para = [];
    let n = 0;
    while (k < items.length && (n < block.length || (isSlot(items[k]) && !items[k].words.length))) {
      n += isSlot(items[k]) ? items[k].words.length : 1;
      para.push(items[k]);
      k += 1;
    }
    paras.push(para);
  }
  const next = replaced(turn.paras, p, ...paras);
  return change(next.length ? replaced(doc.turns, t, { ...turn, paras: next }) : replaced(doc.turns, t));
}

function cut(spot, what) {
  const turn = doc.turns[spot.t];
  const para = turn.paras[spot.p];
  const paras = [...turn.paras.slice(0, spot.p), para.slice(0, spot.k)].filter((p) => p.length);
  const rest = [para.slice(spot.k), ...turn.paras.slice(spot.p + 1)];
  if (what === "paragraph") return change(replaced(doc.turns, spot.t, { ...turn, paras: [...paras, ...rest] }));
  const other = names().find((name) => name !== turn.sp) || "Speaker 2";
  return change(replaced(doc.turns, spot.t, ...[paras.length && { ...turn, paras }, { sp: other, paras: rest }].filter(Boolean)));
}

function join(spot) {
  const turn = doc.turns[spot.t];
  if (spot.p) {
    const paras = [...turn.paras.slice(0, spot.p - 1), [...turn.paras[spot.p - 1], ...turn.paras[spot.p]], ...turn.paras.slice(spot.p + 1)];
    return change(replaced(doc.turns, spot.t, { ...turn, paras }));
  }
  const above = doc.turns[spot.t - 1];
  return change([...doc.turns.slice(0, spot.t - 1), { ...above, paras: [...above.paras, ...turn.paras] }, ...doc.turns.slice(spot.t + 1)]);
}

function openTools(node, spot) {
  cursor = spot;
  const first = spot.k === 0;
  const box = node.getBoundingClientRect();
  $("tools").replaceChildren(...[
    !first && button("New paragraph from here", () => cut(spot, "paragraph")),
    !(first && spot.p === 0) && button("Someone else speaks from here", () => cut(spot, "turn")),
    first && spot.p > 0 && button("Join with the paragraph above", () => join(spot)),
    first && spot.p === 0 && spot.t > 0 && button("Join with the turn above", () => join(spot)),
    button("Edit the text", () => { editing = { t: spot.t, p: spot.p }; render(); }),
  ].filter(Boolean));
  $("tools").hidden = false;
  const width = $("tools").offsetWidth;
  $("tools").style.left = `${Math.max(8, Math.min(box.left, document.documentElement.clientWidth - width - 8)) + scrollX}px`;
  $("tools").style.top = `${box.bottom + scrollY + 6}px`;
}

function closeTools() {
  cursor = null;
  $("tools").hidden = true;
}

function speakerMenu(turn, t) {
  const menu = make("select", { class: `who ${colour(turn.sp)}`, "aria-label": "Speaker of this turn" },
    names().map((name) => make("option", { selected: name === turn.sp }, name)), make("option", { value: "" }, "Someone else"));
  menu.addEventListener("change", () => {
    let k = 1;
    while (names().includes(`Speaker ${k}`)) k += 1;
    change(replaced(doc.turns, t, { ...turn, sp: menu.value || `Speaker ${k}` }));
  });
  return menu;
}

function drawTurn(turn, t) {
  const words = [];
  const paras = turn.paras.map((para, p) => {
    if (editing && editing.t === t && editing.p === p) return drawEditor(para);
    const node = make("p");
    para.forEach((item, k) => {
      if (k) node.append(" ");
      const spot = { t, p, k };
      if (!isSlot(item)) {
        const word = make("span", { class: "w" }, item[0]);
        word.addEventListener("click", () => { play(item[1] - 0.05); openTools(word, { ...spot, t: doc.turns.indexOf(turn) }); });
        words.push({ s: item[1], node: word });
        node.append(word);
        return;
      }
      const mark = places.get(item.m);
      const label = item.words.length ? item.words.map((w) => w[0]).join(" ") : mark.kind === "another voice" ? speaking(mark) : "\u2026";
      const slot = make("span", { class: `slot${item.done ? " done" : ""}${item.words.length ? "" : " empty"}`, title: kinds[mark.kind] }, label);
      slot.dataset.m = item.m;
      slot.addEventListener("click", () => select(item.m));
      words.push({ s: item.words.length ? item.words[0][1] : mark.t, node: slot });
      node.append(slot);
    });
    return node;
  });
  const start = (wordsOf(turn.paras.flat())[0] || [0, 0])[1];
  const node = make("article", { class: colour(turn.sp) }, make("header", {}, speakerMenu(turn, t),
    button(clock(start), () => play(start - 0.05), { class: "when", "aria-label": `Play from ${clock(start)}` })), paras);
  return { node, words, colour: colour(turn.sp), names: names().join("\n") };
}

function drawEditor(para) {
  const field = make("textarea", { "aria-label": "The text of this paragraph", spellcheck: "true" });
  field.value = textOf(para);
  const grow = () => { field.style.height = "auto"; field.style.height = `${field.scrollHeight + 4}px`; };
  field.addEventListener("input", grow);
  field.addEventListener("keydown", (event) => {
    if (event.key === "Escape") finishEdit(null);
    else if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) finishEdit(field.value);
    else return;
    event.preventDefault();
  });
  requestAnimationFrame(() => { grow(); field.focus(); });
  return make("div", { class: "editor" }, field, make("p", { class: "hint" }, "A blank line starts a new paragraph."),
    button("Done", () => finishEdit(field.value), { class: "strong" }), button("Cancel", () => finishEdit(null)));
}

function drawText() {
  const root = $("text");
  const everyone = names().join("\n");
  const nodes = doc.turns.map((turn, t) => {
    const edited = editing && editing.t === t;
    let view = views.get(turn);
    if (!view || edited || view.edited || view.t !== t || view.names !== everyone) {
      view = { ...drawTurn(turn, t), t, edited };
      views.set(turn, view);
    }
    return view;
  });
  const have = [...root.children];
  let a = 0;
  while (a < have.length && a < nodes.length && have[a] === nodes[a].node) a += 1;
  let b = 0;
  while (b < have.length - a && b < nodes.length - a && have[have.length - 1 - b] === nodes[nodes.length - 1 - b].node) b += 1;
  for (const node of have.slice(a, have.length - b)) node.remove();
  const after = b ? nodes[nodes.length - b].node : null;
  for (const view of nodes.slice(a, nodes.length - b)) root.insertBefore(view.node, after);
  flat = nodes.flatMap((view) => view.words);
  for (const node of root.querySelectorAll(".slot.here")) node.classList.remove("here");
  const here = at === null ? null : root.querySelector(`.slot[data-m="${at}"]`);
  if (here) here.classList.add("here");
  return here;
}

function reading(spot, option, k) {
  const text = option.text || "nothing";
  return button([make("b", {}, String(k + 1)), make("span", { class: option.text ? "said" : "said soft" }, text),
    make("small", {}, option.by.map((n) => makers[n] || n).join(", "))], () => settle(spot, option.text), { class: "reading" });
}

function around(spot) {
  const { words, i, j } = neighbours(spot);
  return make("p", { class: "around" }, `\u2026${words.slice(Math.max(0, i - 9), i).map((w) => w[0]).join(" ")} `,
    make("mark", {}, words.slice(i, j).map((w) => w[0]).join(" ") || "\u2026"), ` ${words.slice(j, j + 6).map((w) => w[0]).join(" ")}\u2026`);
}

function drawPlace() {
  const all = listed();
  const open = all.filter((s) => !s.item.done);
  const here = all.findIndex((s) => s.item.m === at);
  const total = job.marks.length;
  const done = total - open.length;
  const head = make("div", { class: "row" }, make("h2", {}, open.length ? `${open.length} places to hear` : "Every place is settled"),
    make("select", { "aria-label": "Order of the places", onchange: (event) => { sorted = event.target.value; render(); save(); } },
      make("option", { value: "importance", selected: sorted === "importance" }, "Most important first"),
      make("option", { value: "time", selected: sorted === "time" }, "In the order of the call")));
  const bar = make("progress", { max: total || 1, value: done, "aria-label": "Places settled" });
  if (here < 0) {
    $("place").replaceChildren(head, bar, make("p", {}, open.length ? `Listen to each place and choose what was said.${job.demo ? "" : " The text is saved as you go."}`
      : "Read the text once from top to bottom, then check it below."),
    open.length ? button("Start", () => select(open[0].item.m), { class: "strong" }) : "");
    return;
  }
  const spot = all[here];
  const { mark, item } = spot;
  const own = make("input", { type: "text", "aria-label": "Your own words", autocomplete: "off" });
  own.value = item.words.map((w) => w[0]).join(" ");
  const use = make("form", { class: "row own", onsubmit: (event) => { event.preventDefault(); settle(spot, own.value); } },
    own, make("button", {}, "Use this"));
  const body = [];
  if (mark.kind === "another voice") {
    const voice = speaking(mark);
    const theirs = under(spot);
    const who = make("select", { "aria-label": "Who says it" }, [...new Set([...names(), voice])].map((n) => make("option", { selected: n === voice }, n)));
    const said = make("input", { type: "text", "aria-label": "What is said", placeholder: "What is said", autocomplete: "off" });
    const typed = () => spread(split(said.value), mark.t, mark.e);
    body.push(make("p", {}, `${voice} is heard here for ${(mark.e - mark.t).toFixed(1)} seconds, inside another turn.`),
      button([make("b", {}, "1"), make("span", { class: "said soft" }, "Leave it as it is")], () => settle(spot, own.value), { class: "reading" }),
      theirs.length ? button([make("b", {}, "2"), make("span", { class: "said" }, textOf(theirs)), make("small", {}, `said by ${voice}`)],
        () => putIn(spot, voice, theirs, theirs.length), { class: "reading" }) : "",
      make("form", { class: "own", onsubmit: (event) => { event.preventDefault(); if (split(said.value).length) putIn(spot, who.value, typed()); } },
        make("div", { class: "row" }, who, said), make("button", {}, "Put it in as a turn")));
  } else if (mark.kind === "silence") {
    body.push(make("p", {}, `The recording holds no sound here for ${(mark.e - mark.t).toFixed(1)} seconds. Part of a word can be missing. Read what the sentence says.`),
      button([make("b", {}, "1"), make("span", { class: "said" }, own.value || "It is fine as it is")], () => settle(spot, textOf(item.words)), { class: "reading" }), use);
  } else body.push(mark.options.map((option, k) => reading(spot, option, k)), use);
  $("place").replaceChildren(head, bar, make("div", { class: "row" }, make("h3", {}, `${kinds[mark.kind]} at ${clock(mark.t)}${item.done ? ", settled" : ""}`),
    make("span", { class: "row" }, button("Hear it", hear), button("\u2190", () => step(-1), { "aria-label": "Previous place" }),
      button("\u2192", () => step(1), { "aria-label": "Next place" }))), around(spot), ...body.flat(),
  make("p", { class: "hint" }, "Keys: 1 to 9 choose, 0 keeps the text, space plays, the arrows move."));
}

function drawVoices() {
  const rows = names().map((name) => {
    const own = doc.turns.filter((turn) => turn.sp === name).map((turn) => ({ turn, n: wordsOf(turn.paras.flat()).length }));
    const longest = own.reduce((a, b) => (b.n > a.n ? b : a)).turn;
    const start = (wordsOf(longest.paras.flat())[0] || [0, 0])[1];
    const field = make("input", { type: "text", class: colour(name), "aria-label": `Name of ${name}`, autocomplete: "off", spellcheck: "false",
      onchange: (event) => rename(name, event.target.value), onkeydown: (event) => { if (event.key === "Enter") event.target.blur(); } });
    field.value = name;
    return make("div", { class: "row" }, field, button("Hear", () => play(start, start + 7), { "aria-label": `Hear ${name}` }),
      make("small", {}, `${own.reduce((sum, x) => sum + x.n, 0)} words`));
  });
  $("voices").replaceChildren(make("h2", {}, "Who speaks"), make("p", { class: "hint" }, "Type the name once and it changes everywhere."), ...rows);
}

function drawReview() {
  if (job.demo) {
    $("review").replaceChildren(make("h2", {}, "Check the text"),
      make("p", {}, "On your own Mac this compares the text with all four passes. It lists the words nobody heard and the words that were left out."));
    return;
  }
  const parts = [make("h2", {}, "Check the text"), button("Check against the passes", review)];
  if (checked && checked.problem) parts.push(make("p", { class: "bad" }, checked.problem));
  else if (checked) {
    const list = (title, items, words) => [make("h3", {}, `${title} (${items.length})`),
      make("ul", {}, items.map((x) => make("li", {}, button([make("span", { class: "when" }, clock(x.t)), ` ${x.pre} `, make("mark", {}, words(x)), ` ${x.post}`],
        () => play(x.t - 1.5, x.t + 3.5), { class: "found" }))))];
    parts.push(list("You wrote it and no pass heard it", checked.unheard, (x) => x.words), list("Two passes heard it and it is left out", checked.left_out, (x) => x.words),
      list("Only one pass heard it", checked.alone, (x) => x.words), make("p", { class: "hint" }, "Each line needs a reason: a name you know, a filler, a restart."));
  }
  $("review").replaceChildren(...parts.flat(Infinity));
}

function drawFiles() {
  if (job.demo) {
    $("files").replaceChildren(make("h2", {}, "Files"), make("p", {}, "On your own Mac this makes a Word file, subtitles and a page with the sound."),
      make("p", {}, make("a", { href: job.demo.home }, "Use it on your own recording")));
    return;
  }
  const files = made.map((file) => make("li", {}, make("span", {}, file.name || file.problem), file.name && button("Show in Finder", () => ask("show", { file: file.name }))));
  $("files").replaceChildren(make("h2", {}, "Files"), make("div", { class: "row" }, button("Word file", () => build("word")), button("Subtitles", () => build("subtitles")),
    button("Page with the sound", () => build("page"))), make("ul", {}, files), make("p", { class: "hint" }, `The text itself: ${job.file}`));
}

function render() {
  closeTools();
  const here = drawText();
  drawPlace();
  drawVoices();
  drawReview();
  drawFiles();
  $("undo").disabled = !past.length;
  drawMap();
  if (here) {
    const box = here.getBoundingClientRect();
    const panel = $("place").getBoundingClientRect();
    const [from, to] = panel.left < box.right ? [0, panel.top] : [140, innerHeight - 80];
    if (box.top < from || box.bottom > to) scrollBy(0, (box.top + box.bottom - from - to) / 2);
  }
}

const shade = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

function drawMap() {
  const canvas = $("wave");
  const width = $("map").clientWidth;
  if (!width) return;
  const height = 56;
  canvas.width = width * devicePixelRatio;
  canvas.height = height * devicePixelRatio;
  const c = canvas.getContext("2d");
  c.scale(devicePixelRatio, devicePixelRatio);
  const x = (t) => (t / job.duration) * width;
  const loud = Math.max(...job.peaks) || 1;
  const starts = doc.turns.map((turn) => ({ s: (wordsOf(turn.paras.flat())[0] || [0, 0])[1], c: shade(`--${colour(turn.sp)}`) }));
  let turn = 0;
  for (let i = 0; i < width; i += 1) {
    const t = (i / width) * job.duration;
    while (turn + 1 < starts.length && starts[turn + 1].s <= t) turn += 1;
    const from = Math.floor((i / width) * job.peaks.length);
    const top = Math.max(...job.peaks.slice(from, Math.max(from + 1, Math.floor(((i + 1) / width) * job.peaks.length))));
    const h = Math.max(1, Math.sqrt(top / loud) * 36);
    c.fillStyle = starts[turn] ? starts[turn].c : shade("--muted");
    c.fillRect(i, 19 - h / 2, 1, h);
  }
  for (const spot of slots()) {
    c.fillStyle = spot.item.done ? shade("--rule") : shade("--accent");
    c.fillRect(x(spot.mark.t) - 1, 42, 2, 12);
  }
}

let shown = null;

function follow() {
  const t = sound.currentTime;
  $("now").textContent = clock(t, true);
  $("head").style.left = `${(t / job.duration) * 100}%`;
  $("map").setAttribute("aria-valuenow", Math.round(t));
  $("map").setAttribute("aria-valuetext", clock(t));
  let lo = 0;
  let hi = flat.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (flat[mid].s <= t + 0.02) lo = mid + 1;
    else hi = mid;
  }
  const node = lo ? flat[lo - 1].node : null;
  if (node !== shown) {
    if (shown) shown.classList.remove("now");
    if (node) node.classList.add("now");
    shown = node;
  }
  if (stopAt !== null && t >= stopAt) {
    stopAt = null;
    sound.pause();
  }
  if (!sound.paused) requestAnimationFrame(follow);
}

function say(text, bad = false) {
  $("status").textContent = text;
  $("status").className = bad ? "bad" : "";
}

async function ask(name, body) {
  const answer = await fetch(name, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await answer.json();
  if (data.problem) throw new Error(data.problem);
  return data;
}

async function saveNow() {
  clearTimeout(saving);
  if (job.demo) return;
  const turns = doc.turns.map((turn) => ({ sp: turn.sp, paras: turn.paras.map(textOf) }));
  await ask("save", { title: $("title").value.trim() || job.title, turns, state: { ...doc, sorted } });
  unsaved = false;
  say("Saved");
}

function save() {
  if (job.demo) return;
  unsaved = true;
  clearTimeout(saving);
  if (!gone) say("Saving");
  saving = setTimeout(() => saveNow().catch(() => lost()), 500);
}

function lost() {
  if (unsaved) say("Not saved: the program in Terminal has stopped. Start tlab edit again and copy your last change over.", true);
  else say("The program in Terminal has stopped. Everything is saved. Start tlab edit again to go on.", true);
}

const told = () => (unsaved || gone ? lost() : say("Saved"));

async function stay() {
  const reader = await fetch("open").then((page) => page.body.getReader()).catch(() => null);
  let there = Boolean(reader);
  while (there) there = await reader.read().then((part) => !part.done, () => false);
  gone = true;
  lost();
}

async function review() {
  say("Checking");
  try {
    await saveNow();
    checked = await ask("check", {});
  } catch (problem) {
    checked = { problem: problem.message };
  }
  told();
  drawReview();
}

async function build(what) {
  say(what === "page" ? "Making the page, this takes a moment" : "Making the file");
  try {
    await saveNow();
    const { files } = await ask("make", { what, title: $("title").value.trim() || job.title });
    made = [...files.map((name) => ({ name })), ...made.filter((file) => file.name && !files.includes(file.name))];
  } catch (problem) {
    made = [{ problem: problem.message }, ...made.filter((file) => file.name)];
  }
  told();
  drawFiles();
}

function undo() {
  const before = past.pop();
  if (!before) return;
  doc = before.doc;
  at = before.at;
  editing = null;
  checked = null;
  render();
  save();
}

function wire() {
  $("play").addEventListener("click", toggle);
  $("undo").addEventListener("click", undo);
  $("speed").addEventListener("change", () => { sound.playbackRate = Number($("speed").value); });
  $("title").addEventListener("change", save);
  sound.addEventListener("play", () => { $("play").textContent = "Pause"; follow(); });
  sound.addEventListener("pause", () => { $("play").textContent = "Play"; });
  sound.addEventListener("seeked", follow);
  const seek = (event) => { const box = $("map").getBoundingClientRect(); sound.currentTime = Math.max(0, Math.min(1, (event.clientX - box.left) / box.width)) * job.duration; stopAt = null; };
  $("map").addEventListener("pointerdown", (event) => { $("map").setPointerCapture(event.pointerId); seek(event); });
  $("map").addEventListener("pointermove", (event) => { if ($("map").hasPointerCapture(event.pointerId)) seek(event); });
  addEventListener("resize", drawMap);
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawMap);
  document.addEventListener("pointerdown", (event) => { if (cursor && !event.target.closest("#tools, .w")) closeTools(); });
  addEventListener("beforeunload", (event) => { if (unsaved && !gone) event.preventDefault(); });
  addEventListener("keydown", keys);
}

function keys(event) {
  if (event.target.closest("input, textarea, select")) return;
  if ((event.metaKey || event.ctrlKey) && event.key === "z" && !event.shiftKey) undo();
  else if (event.metaKey || event.ctrlKey || event.altKey) return;
  else if (event.key === " " && !event.target.closest("button")) {
    if (sound.paused && at !== null) hear();
    else toggle();
  } else if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
    if (event.target === $("map")) sound.currentTime += event.key === "ArrowRight" ? 5 : -5;
    else step(event.key === "ArrowRight" ? 1 : -1);
  } else if (event.key === "Escape") closeTools();
  else if (/^\d$/.test(event.key)) {
    const spot = slots().find((s) => s.item.m === at);
    const options = $("place").querySelectorAll(".reading");
    if (!spot) return;
    if (event.key === "0") settle(spot, textOf(spot.item.words));
    else if (options[event.key - 1]) options[event.key - 1].click();
  } else return;
  event.preventDefault();
}

async function start() {
  say("Reading the call");
  job = await (await fetch("data.json")).json();
  places = new Map(job.marks.map((mark) => [mark.id, mark]));
  document.title = job.title;
  $("title").value = job.title;
  $("total").textContent = clock(job.duration);
  $("map").setAttribute("aria-valuemax", Math.round(job.duration));
  sound.src = job.demo ? job.demo.sound : "sound.wav";
  doc = job.state ? { turns: job.state.turns, called: job.state.called } : firstDocument();
  sorted = job.state ? job.state.sorted : sorted;
  wire();
  render();
  say(job.demo ? "A demo call of an invented company. Nothing is saved." : job.state ? "Saved" : "Nothing is changed yet");
  if (!job.demo) stay();
}

start().catch((problem) => say(`The call could not be read: ${problem.message}`, true));
