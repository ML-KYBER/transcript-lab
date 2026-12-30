import argparse
import difflib
import html
import json
import re
import shutil
import subprocess
import tempfile
import wave
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
from PIL import Image, ImageDraw, ImageFont

from transcript_lab.passes import ORDER, load_all, norm, ts

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"
WORK = DEMO / "job" / "work"
OUT = ROOT / "docs" / "images"
WIDTH = 760
WIDE = 1000
SANS = "DejaVu Sans"
MONO = "DejaVu Sans Mono"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def palettes():
    css = (ROOT / "lab" / "lab.css").read_text(encoding="utf8")
    blocks = re.findall(r":root\s*\{(.*?)\}", css, flags=re.S)
    light = dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", blocks[0]))
    return {"light": light, "dark": {**light, **dict(re.findall(r"--([\w-]+):\s*(#[0-9a-fA-F]{6})", blocks[1]))}}


class Canvas:
    def __init__(self, height, colours, width=WIDTH):
        self.c = colours
        self.height = height
        self.width = width
        self.fig = plt.figure(figsize=(width / 100, height / 100), dpi=100, facecolor=colours["paper"])
        self.ax = self.fig.add_axes((0, 0, 1, 1))
        self.ax.set_xlim(0, width)
        self.ax.set_ylim(height, 0)
        self.ax.axis("off")

    def text(self, x, y, s, size=23, colour="ink", bold=False, mono=False, ha="left", va="baseline"):
        return self.ax.text(x, y, s, fontsize=size * 0.72, color=self.c.get(colour, colour), ha=ha, va=va, zorder=5,
                            family=MONO if mono else SANS, weight="bold" if bold else "normal", parse_math=False)

    def rect(self, x, y, w, h, fill="none", edge="none", lw=0, radius=0, dash=None, z=1):
        fill, edge = self.c.get(fill, fill), self.c.get(edge, edge)
        kw = {"facecolor": fill, "edgecolor": edge, "linewidth": lw * 0.72, "zorder": z}
        if dash:
            kw["linestyle"] = (0, dash)
        if radius:
            p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}", **kw)
        else:
            p = Rectangle((x, y), w, h, **kw)
        self.ax.add_patch(p)

    def line(self, xs, ys, colour="rule", lw=2, z=2):
        self.ax.plot(xs, ys, color=self.c.get(colour, colour), linewidth=lw * 0.72, zorder=z, solid_capstyle="butt")

    def dot(self, x, y, r, fill, edge, lw=2.5):
        self.ax.add_patch(Circle((x, y), r, facecolor=self.c[fill], edgecolor=self.c[edge], linewidth=lw * 0.72, zorder=4))

    def arrow(self, start, end, colour="muted"):
        self.ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=16, color=self.c[colour],
                                          linewidth=1.6, shrinkA=0, shrinkB=0, zorder=2))

    def check(self, name):
        self.fig.canvas.draw()
        renderer = self.fig.canvas.get_renderer()
        boxes = [(t.get_text(), t.get_window_extent(renderer)) for t in self.ax.texts]
        for i, (s, a) in enumerate(boxes):
            if a.x0 < 4 or a.x1 > self.width - 4 or a.y0 < 2 or a.y1 > self.height - 2:
                print(f"  {name}: text leaves the figure: {s!r}")
            for u, b in boxes[i + 1:]:
                if min(a.x1, b.x1) - max(a.x0, b.x0) > 1 and min(a.y1, b.y1) - max(a.y0, b.y0) > 1:
                    print(f"  {name}: text overlaps: {s!r} and {u!r}")

    def save(self, name, theme, suffix):
        self.check(f"{name}-{theme}")
        path = OUT / f"{name}-{theme}.{suffix}"
        meta = {"Date": None, "Creator": None, "Format": None, "Type": None} if suffix == "svg" else {"Software": None}
        self.fig.savefig(path, dpi=100 if suffix == "svg" else 200, facecolor=self.c["paper"], metadata=meta)
        plt.close(self.fig)
        if suffix == "svg":
            path.write_text(re.sub(r"[ \t]*<!--.*?-->\n?", "", path.read_text(encoding="utf8"), flags=re.S), encoding="utf8")
        return path


def pipeline(theme, colours):
    steps = [
        ("in", "The recording", None),
        ("tool", "Four passes with four models", "tlab asr"),
        ("tool", "Who speaks", "tlab speakers"),
        ("tool", "Where the passes disagree", "tlab compare"),
        ("tool", "Score each dispute against the audio", "tlab score"),
        ("tool", "A closer look", "tlab words, tlab acoustics"),
        ("you", "The operator writes the final text", "final.txt, not written by the tool"),
        ("tool", "Check the text against the passes", "tlab verify"),
        ("tool", "The Word file", "tlab docx"),
    ]
    box, gap, top = 86, 30, 74
    cv = Canvas(top + len(steps) * (box + gap) - gap + 16, colours)
    cv.rect(24, 20, 34, 28, fill="raise", edge="accent", lw=2.5, radius=6)
    cv.text(70, 42, "The tool", 23)
    cv.rect(232, 20, 34, 28, fill="accent-soft", edge="accent", lw=2.5, radius=6, dash=(3, 2))
    cv.text(278, 42, "The operator", 23)
    y = top
    for i, (kind, title, command) in enumerate(steps):
        if kind == "tool":
            cv.rect(24, y, WIDTH - 48, box, fill="raise", edge="accent", lw=2.5, radius=10)
        elif kind == "you":
            cv.rect(24, y, WIDTH - 48, box, fill="accent-soft", edge="accent", lw=3, radius=10, dash=(3, 2))
        else:
            cv.rect(24, y, WIDTH - 48, box, edge="rule", lw=2.5, radius=10)
        if command:
            cv.text(WIDTH / 2, y + 37, title, 27, bold=True, ha="center")
            cv.text(WIDTH / 2, y + 70, command, 23, colour="ink" if kind == "you" else "accent", mono=kind == "tool", ha="center")
        else:
            cv.text(WIDTH / 2, y + 53, title, 27, bold=True, ha="center")
        if i < len(steps) - 1:
            cv.arrow((WIDTH / 2, y + box + 3), (WIDTH / 2, y + box + gap - 3))
        y += box + gap
    return cv.save("pipeline", theme, "svg")


def pipeline_wide(theme, colours):
    models = [("Cohere", "Transcribe 2.0"), ("Parakeet", "v3"), ("Whisper", "large-v3"), ("Qwen3-ASR", "1.7B")]
    cv = Canvas(474, colours, WIDE)

    def box(x, y, w, h, lines, kind="tool"):
        style = {"tool": {"fill": "raise", "edge": "accent", "lw": 2},
                 "you": {"fill": "accent-soft", "edge": "accent", "lw": 2.5, "dash": (3, 2)},
                 "in": {"edge": "muted", "lw": 1.5}}[kind]
        cv.rect(x, y, w, h, radius=8, **style)
        pitch = 22
        first = y + h / 2 - pitch * (len(lines) - 1) / 2
        for i, (text, role) in enumerate(lines):
            colour = "accent" if role == "cmd" and kind == "tool" else "ink"
            cv.text(x + w / 2, first + i * pitch, text, 15 if role == "cmd" else 17, colour=colour, bold=role == "head",
                    mono=role == "cmd", ha="center", va="center")

    cv.rect(16, 16, 24, 20, fill="raise", edge="accent", lw=2, radius=4)
    cv.text(48, 32, "The tool", 16)
    cv.rect(146, 16, 24, 20, fill="accent-soft", edge="accent", lw=2, radius=4, dash=(3, 2))
    cv.text(178, 32, "The operator", 16)
    mid = 248
    box(12, mid - 44, 104, 88, [("The", "head"), ("recording", "head")], "in")
    cv.arrow((118, mid), (134, mid))
    cv.text(214, 78, "Four passes", 17, bold=True, ha="center")
    cv.text(214, 100, "tlab asr", 15, colour="accent", mono=True, ha="center")
    for i, lines in enumerate(models):
        box(136, 116 + i * 68, 156, 60, [(line, "plain") for line in lines])
    cv.arrow((294, mid), (312, mid))
    cv.text(421, 78, "The evidence", 17, bold=True, ha="center")
    steps = [("Who speaks", ["tlab speakers"]), ("Where they disagree", ["tlab compare"]), ("Score against audio", ["tlab score"]),
             ("A closer look", ["tlab words", "tlab acoustics"])]
    y = 92
    for i, (title, commands) in enumerate(steps):
        h = 58 + 22 * (len(commands) - 1)
        box(314, y, 214, h, [(title, "head"), *[(c, "cmd") for c in commands]])
        if i < len(steps) - 1:
            cv.arrow((421, y + h + 2), (421, y + h + 22))
        y += h + 24
    cv.arrow((530, mid), (548, mid))
    box(550, mid - 66, 146, 132, [("The operator", "head"), ("writes the", "head"), ("final text", "head"), ("final.txt", "cmd")], "you")
    cv.arrow((698, mid), (718, mid))
    box(720, mid - 52, 130, 104, [("Check", "head"), ("against", "head"), ("the passes", "head"), ("tlab verify", "cmd")])
    cv.line([785, 785], [mid + 54, mid + 100], "accent", 2)
    cv.line([785, 623], [mid + 100, mid + 100], "accent", 2)
    cv.arrow((623, mid + 101), (623, mid + 69), "accent")
    cv.text(704, mid + 124, "Back to the operator until", 15, ha="center")
    cv.text(704, mid + 145, "every finding has a reason", 15, ha="center")
    cv.arrow((852, mid), (872, mid))
    box(874, mid - 44, 114, 88, [("Word file", "head"), ("tlab docx", "cmd")])
    return cv.save("pipeline-wide", theme, "svg")


def platform_turns(cast):
    x = zipfile.ZipFile(DEMO / "call" / "platform-transcript.docx").read("word/document.xml").decode("utf8")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S):
        text = html.unescape("".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", p))).strip()
        m = re.match(r"^(.+?)\s*\((\d\d):(\d\d)\s*-\s*(\d\d):(\d\d)\)$", text)
        if m and "<w:b/>" in p:
            who = difflib.get_close_matches(m.group(1), cast, n=1, cutoff=0.5)[0]
            a, b, c, d = map(int, m.groups()[1:])
            out.append((who, a * 60 + b, c * 60 + d))
    return out


def merge(spans, join=0.6):
    out = []
    for who, s, e in sorted(spans, key=lambda v: v[1]):
        if out and out[-1][0] == who and s - out[-1][2] < join:
            out[-1][2] = max(out[-1][2], e)
        else:
            out.append([who, s, e])
    return out


def bands():
    key = read(DEMO / "key" / "timeline.json")
    lines = key["lines"]
    cast = [v["name"] for v in key["cast"].values()]
    truth = [(x["name"], x["start"], x["end"]) for x in lines]
    words = read(DEMO / "job" / "speakers-first-run.json")["words"]
    voice = [(w["sp"], w["s"], w["e"]) for w in words]
    voice_wrong = []
    for who, s, e in voice:
        here = [n for n, a, b in truth if a <= (s + e) / 2 <= b]
        if here and who not in here:
            voice_wrong.append(("x", s, e))
    platform = platform_turns(cast)
    platform_wrong = []
    for who, s, e in truth:
        here = [n for n, a, b in platform if a <= (s + e) / 2 < b + 1]
        if who not in here:
            platform_wrong.append(("x", s, e))
    return cast, key["duration"], [
        ("Answer key", None, merge(truth, 1.5), []),
        ("Voice models, first run", "voice_models", merge(voice, 1.5), merge(voice_wrong, 2)),
        ("Platform transcript", "platform", merge(platform, 1.5), merge(platform_wrong, 2)),
    ]


def speakers(theme, colours, wide=False):
    shares = read(DEMO / "results.json")["speakers"]
    cast, duration, rows = bands()
    width = WIDE if wide else WIDTH
    lane, head, gap, top, size = (19, 28, 4, 50, 15) if wide else (29, 44, 54, 126, 22)
    block = head + lane * (len(cast) + 1) + gap - (0 if wide else lane)
    if wide:
        height = top + block * len(rows) - lane + 48
    else:
        height = top + block * len(rows) + 46
    cv = Canvas(height, colours, width)
    x0, x1 = 100 if wide else 128, width - 24

    def px(t):
        return x0 + (x1 - x0) * t / duration

    voice, platform = (round(shares[k]["share"] * 100) for k in ("voice_models", "platform"))
    finding = f"Voice models {voice}%, platform transcript {platform}%"
    if wide:
        cv.text(24, 32, "Who speaks: words under the right name", 22, bold=True)
        cv.text(x1, 32, finding, 18, ha="right")
    else:
        cv.text(24, 42, "Who speaks: words under the right name", 29, bold=True)
        cv.text(24, 80, finding, 27)
    for title, share, spans, wrong in rows:
        label = title if share is None else f"{title}: {round(shares[share]['share'] * 100)}% right"
        cv.text(24, top + (18 if wide else 22), label, 16 if wide else 25, bold=True)
        y = top + head
        for i, name in enumerate(cast):
            cv.text(24, y + i * lane + lane / 2, name.split()[0], size, colour=f"sp{i}", va="center")
            cv.line([x0, x1], [y + i * lane + lane / 2] * 2, "rule", 1)
        for who, s, e in spans:
            i = cast.index(who)
            cv.rect(px(s), y + i * lane + 2, max(px(e) - px(s), 4), lane - 4, fill=f"sp{i}", z=3)
        y += lane * len(cast)
        if share:
            cv.text(24, y + lane / 2, "Wrong", size, bold=True, va="center")
            cv.line([x0, x1], [y + lane / 2] * 2, "rule", 1)
            for _, s, e in wrong:
                cv.rect(px(s), y + 3, max(px(e) - px(s), 5), lane - 5, fill="ink", z=3)
        top += block
    y = height - (30 if wide else 66)
    cv.line([x0, x1], [y, y], "muted", 1.5)
    for m in range(int(duration // 60) + 1):
        cv.line([px(m * 60), px(m * 60)], [y, y + 6], "muted", 1.5)
        cv.text(px(m * 60), y + (23 if wide else 34), str(m), size, colour="muted", ha="center")
    cv.text(24, y + (23 if wide else 34), "Minutes", size, colour="muted")
    return cv.save("speakers-wide" if wide else "speakers", theme, "png")


def samples():
    with wave.open(str(WORK / "audio16k.wav")) as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16), w.getframerate()


def longest_silence(a, rate, start, end, step=0.02):
    frames = range(int(round(start / step)), int(round(end / step)))
    quiet = [False]
    for k in frames:
        chunk = a[int(k * step * rate):int((k + 1) * step * rate)].astype(float)
        quiet.append(bool(np.sqrt((chunk**2).mean()) < 0.5))
    quiet.append(False)
    edges = np.flatnonzero(np.diff(np.array(quiet, dtype=int))).reshape(-1, 2)
    s, e = max(edges, key=lambda v: v[1] - v[0])
    return (frames[0] + s) * step, (frames[0] + e) * step


def clock(t):
    return ts(t).split(".")[0]


def scored_pairs(one, other):
    found = []
    for path in sorted(WORK.glob("scores_jobs*.json")):
        for job in read(path).values():
            tables = {model: {text: p for p, text in rows} for model, rows in job["scores"].items()}
            text = next((t for t in tables["wv3"] if one in t and t.replace(one, other) in tables["wv3"]), None)
            if text:
                found.append((job["span"], {m: (t[text], t[text.replace(one, other)]) for m, t in tables.items()}))
    return sorted(found, key=lambda x: x[0][1])


def gate_data():
    key = read(DEMO / "key" / "timeline.json")
    line = next(x for x in key["lines"] if x.get("trap") == "gate")
    said = norm(line["spoken"])[0]
    start, end = key["planted_gate"][0][0] - 1.75, key["planted_gate"][0][1] + 0.8
    passes = load_all(WORK)
    heard = {}
    for name, words in passes.items():
        heard[name] = next(w for w in words if line["start"] - 0.5 <= w["e"] <= line["end"] + 0.5 and w["n"].endswith("changed"))["n"]
    common = max(set(heard.values()), key=list(heard.values()).count)
    count = list(heard.values()).count(common)
    a, rate = samples()
    gap0, gap1 = longest_silence(a, rate, start, end)
    title = f"All {count} passes hear “{common}”" if count == len(heard) else f"{count} of {len(heard)} passes hear “{common}”"
    words = []
    for w in passes[ORDER[0]]:
        if start <= w["s"] and w["e"] <= end + 0.1:
            if words and (w["s"] < gap0) == (words[-1][1] < gap0):
                words[-1] = [f"{words[-1][0]} {w['raw']}", words[-1][1], w["e"]]
            else:
                words.append([w["raw"], w["s"], w["e"]])
    _, tables = next(x for x in scored_pairs(" changed", " unchanged") if x[0][0] < start)
    scored = {model: dict(zip(("changed", "unchanged"), pair, strict=True)) for model, pair in tables.items()}
    return title, said, a[int(start * rate):int(end * rate)].astype(float), start, end, gap0, gap1, words, scored


def gate(theme, colours, wide=False):
    title, said, part, start, end, gap0, gap1, words, scored = gate_data()
    width = WIDE if wide else WIDTH
    cv = Canvas(468 if wide else 764, colours, width)
    x0, x1 = 24, width - 24

    def px(t):
        return x0 + (x1 - x0) * (t - start) / (end - start)

    cv.text(x0, 34 if wide else 42, title, 24 if wide else 31, bold=True)
    cv.text(x0, 62 if wide else 80, f"The speaker said “{said}” (answer key)", 18 if wide else 25)
    small = 15 if wide else 22
    cv.text(x0, 100 if wide else 130, clock(start), small, colour="muted")
    cv.text(x1, 100 if wide else 130, clock(end), small, colour="muted", ha="right")
    centre = px((gap0 + gap1) / 2)
    silence = f"{gap1 - gap0:.2f} s of digital"
    if wide:
        cv.text(centre, 100, f"{silence} silence", 17, colour="accent", bold=True, ha="center")
    else:
        cv.text(centre, 164, silence, 23, colour="accent", bold=True, ha="center")
        cv.text(centre, 192, "silence", 23, colour="accent", bold=True, ha="center")
    top, height = (112, 148) if wide else (208, 160)
    mid = top + height / 2
    cv.rect(px(gap0), top, px(gap1) - px(gap0), height, fill="accent-soft", edge="accent", lw=2, dash=(3, 2))
    peak = np.abs(part).max()
    reach = height / 2 - 4
    for k, chunk in enumerate(np.array_split(part, (x1 - x0) // 3)):
        x = x0 + 3 * k + 1.5
        cv.line([x, x], [mid - chunk.max() / peak * reach, mid - chunk.min() / peak * reach + 1], "ink", 2)
    for label, s, e in words:
        half = len(label) * (5.4 if wide else 6.9)
        cv.line([px(s), px(e) - 3], [top + height + 10] * 2, "muted", 4)
        cv.text(min(max((px(s) + px(e)) / 2, x0 + half), x1 - half), top + height + (34 if wide else 44), label,
                18 if wide else 23, ha="center")
    cv.text(x0, 322 if wide else 458, "Words and times as Cohere Transcribe wrote them", small, colour="muted")
    y = 340 if wide else 494
    cv.line([x0, x1], [y, y], "rule", 2)
    cv.text(x0, y + (34 if wide else 38), "Score against the audio", 19 if wide else 26, bold=True)
    cv.text(x0, y + (60 if wide else 70), "Log-likelihood: closer to zero is better", small, colour="muted")
    if wide:
        columns = [(700, "wv3", "Whisper"), (880, "qw3", "Qwen")]
        word_x, note_x, heads, first, step, size, box = 390, 516, y + 28, y + 64, 36, 19, (120, 30, 22)
    else:
        columns = [(470, "wv3", "Whisper"), (650, "qw3", "Qwen")]
        word_x, note_x, heads, first, step, size, box = x0, 224, y + 140, y + 188, 46, 27, (140, 42, 31)
    for x, _, label in columns:
        cv.text(x, heads, label, small, colour="muted", ha="center")
    for row, word in enumerate(("changed", "unchanged")):
        yy = first + row * step
        cv.text(word_x, yy, f"“{word}”", size, bold=True)
        for x, model, _ in columns:
            table = scored[model]
            best = table[word] == max(table.values())
            if best:
                cv.rect(x - box[0] / 2, yy - box[2], box[0], box[1], fill="raise", edge="ink", lw=2, radius=7)
            cv.text(x, yy, f"{table[word]:.2f}", size, bold=best, ha="center")
        if all(scored[m][word] == max(scored[m].values()) for m in scored):
            cv.text(note_x, yy, "scores higher", small, colour="muted")
    return cv.save("gate-wide" if wide else "gate", theme, "png")


def dispute(theme, colours, wide=False):
    second = next(x["start"] for x in read(DEMO / "key" / "timeline.json")["lines"] if x.get("trap") == "overlap")
    fitting = scored_pairs("fourth quarter", "fourth year")
    clips = [(span, tables, "Clip ends as the second voice starts" if span[1] < second + 0.6 else "Clip with both voices")
             for span, tables in (fitting[0], fitting[-1])]
    models = [("wv3", "Whisper large-v3"), ("qw3", "Qwen3-ASR 1.7B")]
    data = {(k, model, w): value for k, (_, tables, _) in enumerate(clips) for model, _ in models
            for w, value in zip(("quarter", "year"), tables[model], strict=True)}
    low = int(np.floor(min(data.values()) / 4) * 4)
    wins = all(data[k, m, "quarter"] > data[k, m, "year"] for k in range(len(clips)) for m, _ in models)
    title = "“Fourth quarter” beats “fourth year”" if wins else "“Fourth quarter” against “fourth year”"
    at = clock(clips[0][0][1])
    width = WIDE if wide else WIDTH
    cv = Canvas(394 if wide else 814, colours, width)
    cv.text(24, 34 if wide else 42, title, 24 if wide else 31, bold=True)
    cv.text(24, 62 if wide else 80, f"Log-likelihood of each wording at about {at}", 17 if wide else 24)
    legend, size = ((650, 34), (842, 34)) if wide else ((36, 122), (316, 122)), 17 if wide else 24
    for (x, y), fill, edge, label in zip(legend, ("sp0", "paper"), ("sp0", "sp1"), ("“fourth quarter”", "“fourth year”"), strict=True):
        cv.dot(x, y - 7, 9 if wide else 11, fill, edge, 3 if wide else 4)
        cv.text(x + (16 if wide else 20), y, label, size)

    def panel(x0, x1, left, y, clip, label):
        cv.text(left, y, label, 19 if wide else 26, bold=True)
        y += 34 if wide else 36
        for model, name in models:
            cv.text(left, y, name, 15 if wide else 22, colour="muted")
            axis = y + (26 if wide else 28)
            cv.line([x0, x1], [axis, axis], "rule", 2)
            q, other = data[clip, model, "quarter"], data[clip, model, "year"]
            qx, ox = (x0 + (x1 - x0) * (v - low) / -low for v in (q, other))
            cv.line([ox, qx], [axis, axis], "muted", 3)
            cv.dot(qx, axis, 10 if wide else 12, "sp0", "sp0")
            cv.dot(ox, axis, 9 if wide else 11, "paper", "sp1", 3 if wide else 4)
            below = 30 if wide else 39
            cv.text(qx, axis + below, f"{q:.1f}", 17 if wide else 24, bold=True, ha="center")
            cv.text(ox, axis + below, f"{other:.1f}", 17 if wide else 24, ha="center")
            y += 92 if wide else 112

    def scale(x0, x1, axis):
        cv.line([x0, x1], [axis, axis], "muted", 1.5)
        for v in range(low, 1, 4):
            x = x0 + (x1 - x0) * (v - low) / -low
            cv.line([x, x], [axis, axis + 6], "muted", 1.5)
            cv.text(x, axis + (24 if wide else 34), str(v), 15 if wide else 22, colour="muted", ha="center")

    if wide:
        for k, ((x0, x1, left), (*_, label)) in enumerate(zip(((52, 462, 24), (540, 950, 512)), clips, strict=True)):
            panel(x0, x1, left, 104, k, label)
            scale(x0, x1, 316)
        cv.text(WIDE - 24, 376, "Closer to zero is better →", 16, bold=True, ha="right")
    else:
        for k, (y, (*_, label)) in enumerate(zip((184, 468), clips, strict=True)):
            panel(60, WIDTH - 60, 24, y, k, label)
        scale(60, WIDTH - 60, 732)
        cv.text(WIDTH - 24, 804, "Closer to zero is better →", 23, bold=True, ha="right")
    return cv.save("dispute-wide" if wide else "dispute", theme, "png")


def errors(theme, colours):
    results = read(DEMO / "results.json")
    clean, labels = results["clean"], results["labels"]
    rates = {k: clean[k]["wer"] * 100 for k in clean}
    top_rate = max(rates.values())
    cv = Canvas(800, colours)
    x0, x1 = 24, WIDTH - 130
    cv.text(x0, 42, "Word errors against the clean transcript", 29, bold=True)
    low, high = min(rates[p] for p in ORDER), max(rates[p] for p in ORDER)
    cv.text(x0, 80, f"Single passes {low:.1f} to {high:.1f}%, finished {rates['final']:.1f}%", 25)

    def bar(y, key, fill, edge="none"):
        cv.text(x0, y, labels[key], 25, bold=key == "final")
        width = (x1 - x0) * rates[key] / top_rate
        if width:
            cv.rect(x0, y + 12, width, 30, fill=fill, edge=edge, lw=2)
        cv.line([x0, x0], [y + 8, y + 46], "ink", 3)
        cv.text(x0 + width + 14, y + 37, f"{rates[key]:.1f}%", 26, bold=True)

    y = 134
    for key in ORDER:
        bar(y, key, "muted")
        y += 76
    bar(y, "final", "accent")
    cv.text(x0, y + 74, f"{clean['final']['errors']} errors. Written by the operator from the passes.", 22, colour="muted")
    y += 106
    cv.line([x0, WIDTH - 24], [y, y], "rule", 3)
    bar(y + 46, "platform", "accent-soft", "accent")
    y += 130
    note = ["Set apart: written for this demo, with", "planted errors. Its score shows what was",
            "planted, and nothing about any real platform."]
    for i, part in enumerate(note):
        cv.text(x0, y + i * 32, part, 23)
    cv.text(x0, y + 110, f"Synthetic call, {results['key_words']['clean']} words.", 22, colour="muted")
    return cv.save("errors", theme, "png")


def errors_wide(theme, colours):
    results = read(DEMO / "results.json")
    clean, labels = results["clean"], results["labels"]
    rates = {k: clean[k]["wer"] * 100 for k in clean}
    top_rate = max(rates.values())
    cv = Canvas(466, colours, WIDE)
    x0, x1 = 230, WIDE - 90
    low, high = min(rates[p] for p in ORDER), max(rates[p] for p in ORDER)
    cv.text(24, 34, "Word errors against the clean transcript", 24, bold=True)
    cv.text(24, 62, f"Single passes {low:.1f} to {high:.1f}%, finished {rates['final']:.1f}%", 18)
    cv.text(WIDE - 24, 62, f"Synthetic call, {results['key_words']['clean']} words.", 15, colour="muted", ha="right")

    def bar(y, key, fill, edge="none"):
        cv.text(24, y + 20, labels[key], 18, bold=key == "final")
        length = (x1 - x0) * rates[key] / top_rate
        if length:
            cv.rect(x0, y + 2, length, 26, fill=fill, edge=edge, lw=2)
        cv.line([x0, x0], [y - 2, y + 32], "ink", 2)
        cv.text(x0 + length + 12, y + 21, f"{rates[key]:.1f}%", 19, bold=True)

    y = 86
    for key in ORDER:
        bar(y, key, "muted")
        y += 44
    bar(y, "final", "accent")
    cv.text(x0 + 90, y + 21, f"{clean['final']['errors']} errors. Written by the operator from the passes.", 15, colour="muted")
    y += 52
    cv.line([24, WIDE - 24], [y, y], "rule", 3)
    bar(y + 20, "platform", "accent-soft", "accent")
    y += 82
    note = ["Set apart: written for this demo, with planted errors. Its score shows what was planted,",
            "and nothing about any real platform."]
    for i, part in enumerate(note):
        cv.text(24, y + i * 24, part, 16)
    return cv.save("errors-wide", theme, "png")


def whole_lines(page, gap=14):
    blank = (np.asarray(page.convert("L")) > 250).all(axis=1)
    if blank[-gap:].all():
        return page
    y = next((y for y in range(len(blank) - gap, 0, -1) if blank[y:y + gap].all()), len(blank) - gap)
    return page.crop((0, 0, page.width, y + gap))


def before_after(colours):
    if not shutil.which("qlmanage"):
        print("qlmanage not found: before-after.png skipped")
        return None
    sources = [("Platform transcript", DEMO / "call" / "platform-transcript.docx"), ("Finished transcript", DEMO / "job" / "final.docx")]
    pages = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (label, source) in enumerate(sources):
            folder = Path(tmp) / str(i)
            folder.mkdir()
            subprocess.run(["qlmanage", "-t", "-s", "2000", "-o", str(folder), str(source)], check=False, capture_output=True, timeout=90)
            found = sorted(folder.glob("*.png"))
            if not found:
                print(f"Quick Look made no rendering of {source.name}: before-after.png skipped")
                return None
            pages.append((label, Image.open(found[0]).convert("RGB")))
    width, pad, head = 760, 24, 90
    pages = [(label, whole_lines(page)) for label, page in pages]
    height = min(page.height for _, page in pages)
    pages = [(label, page.crop((0, 0, page.width, height))) for label, page in pages]
    page_w = (width * 2 - pad * 3) // 2
    scaled = [(label, page.resize((page_w, round(page.height * page_w / page.width)), Image.LANCZOS)) for label, page in pages]
    sheet = Image.new("RGB", (width * 2, head + max(p.height for _, p in scaled) + pad), colours["paper"])
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(matplotlib.font_manager.findfont(f"{SANS}:bold"), 44)
    for i, (label, page) in enumerate(scaled):
        x = pad + i * (page_w + pad)
        draw.text((x, 22), label, font=font, fill=colours["ink"])
        sheet.paste(page, (x, head))
        draw.rectangle((x - 1, head - 1, x + page.width, head + page.height), outline=colours["muted"], width=2)
    path = OUT / "before-after.png"
    sheet.quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)
    return path


def main():
    argparse.ArgumentParser(description="Draw the figures in docs/images from the files in demo/.").parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"svg.fonttype": "path", "svg.hashsalt": "transcript-lab", "text.hinting": "none"})
    colours = palettes()
    made = []
    for theme in ("light", "dark"):
        made += [draw(theme, colours[theme]) for draw in (pipeline, speakers, gate, dispute, errors, pipeline_wide, errors_wide)]
        made += [draw(theme, colours[theme], wide=True) for draw in (speakers, gate, dispute)]
    made.append(before_after(colours["light"]))
    for path in filter(None, made):
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1000} kB")


if __name__ == "__main__":
    main()
