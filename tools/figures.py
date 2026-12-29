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

from transcript_lab.passes import load_all, norm, ts

ROOT = Path(__file__).resolve().parent.parent
DEMO = ROOT / "demo"
WORK = DEMO / "job" / "work"
OUT = ROOT / "docs" / "images"
WIDTH = 760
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
    def __init__(self, height, colours):
        self.c = colours
        self.height = height
        self.fig = plt.figure(figsize=(WIDTH / 100, height / 100), dpi=100, facecolor=colours["paper"])
        self.ax = self.fig.add_axes((0, 0, 1, 1))
        self.ax.set_xlim(0, WIDTH)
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

    def arrow(self, x, y0, y1):
        self.ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle="-|>", mutation_scale=16, color=self.c["muted"],
                                          linewidth=1.6, shrinkA=0, shrinkB=0, zorder=2))

    def check(self, name):
        self.fig.canvas.draw()
        renderer = self.fig.canvas.get_renderer()
        boxes = [(t.get_text(), t.get_window_extent(renderer)) for t in self.ax.texts]
        for i, (s, a) in enumerate(boxes):
            if a.x0 < 4 or a.x1 > WIDTH - 4 or a.y0 < 2 or a.y1 > self.height - 2:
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
        return path


def pipeline(theme, colours):
    steps = [
        ("in", "The recording", None),
        ("tool", "Four passes, two model families", "tlab asr"),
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
            cv.arrow(WIDTH / 2, y + box + 3, y + box + gap - 3)
        y += box + gap
    return cv.save("pipeline", theme, "svg")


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
    words = read(WORK / "speakers.json")["words"]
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
        ("Voice models", "voice_models", merge(voice, 1.5), merge(voice_wrong, 2)),
        ("Platform transcript", "platform", merge(platform, 1.5), merge(platform_wrong, 2)),
    ]


def speakers(theme, colours):
    shares = read(DEMO / "results.json")["speakers"]
    cast, duration, rows = bands()
    lane, head = 29, 44
    block = head + lane * len(cast) + 54
    top = 126
    cv = Canvas(top + block * len(rows) + 46, colours)
    x0, x1 = 128, WIDTH - 24

    def px(t):
        return x0 + (x1 - x0) * t / duration

    voice, platform = (round(shares[k]["share"] * 100) for k in ("voice_models", "platform"))
    cv.text(24, 42, "Who speaks: words under the right name", 29, bold=True)
    cv.text(24, 80, f"Voice models {voice}%, platform transcript {platform}%", 27)
    for title, share, spans, wrong in rows:
        label = title if share is None else f"{title}: {round(shares[share]['share'] * 100)}% right"
        cv.text(24, top + 22, label, 25, bold=True)
        y = top + head
        for i, name in enumerate(cast):
            cv.text(24, y + i * lane + 22, name.split()[0], 22, colour=f"sp{i}")
            cv.line([x0, x1], [y + i * lane + 14] * 2, "rule", 1)
        for who, s, e in spans:
            i = cast.index(who)
            cv.rect(px(s), y + i * lane + 3, max(px(e) - px(s), 4), lane - 6, fill=f"sp{i}", z=3)
        y += lane * len(cast)
        if share:
            cv.text(24, y + 23, "Wrong", 22, bold=True)
            cv.line([x0, x1], [y + 15] * 2, "rule", 1)
            for _, s, e in wrong:
                cv.rect(px(s), y + 6, max(px(e) - px(s), 5), 19, fill="ink", z=3)
        top += block
    y = top - 20
    cv.line([x0, x1], [y, y], "muted", 1.5)
    for m in range(int(duration // 60) + 1):
        cv.line([px(m * 60), px(m * 60)], [y, y + 8], "muted", 1.5)
        cv.text(px(m * 60), y + 34, str(m), 22, colour="muted", ha="center")
    cv.text(24, y + 34, "Minutes", 22, colour="muted")
    return cv.save("speakers", theme, "png")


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


def gate(theme, colours):
    line = next(x for x in read(DEMO / "key" / "timeline.json")["lines"] if x.get("trap") == "gate")
    said = norm(line["spoken"])[0]
    job = read(WORK / "scores_jobs-2.json")["guidance-short"]
    start, end = job["span"][0], job["span"][1] + 0.2
    passes = load_all(WORK)
    heard = {}
    for name, words in passes.items():
        heard[name] = next(w for w in words if line["start"] - 0.5 <= w["e"] <= line["end"] + 0.5 and w["n"].endswith("changed"))["n"]
    common = max(set(heard.values()), key=list(heard.values()).count)
    count = list(heard.values()).count(common)
    a, rate = samples()
    gap0, gap1 = longest_silence(a, rate, start, end)
    cv = Canvas(742, colours)
    x0, x1 = 24, WIDTH - 24

    def px(t):
        return x0 + (x1 - x0) * (t - start) / (end - start)

    how = "All" if count == len(heard) else f"{count} of {len(heard)}"
    cv.text(x0, 42, f"{how} {len(heard) if how == 'All' else ''} passes hear “{common}”".replace("  ", " "), 31, bold=True)
    cv.text(x0, 80, f"The speaker said “{said}” (answer key)", 25)
    cv.text(x0, 130, f"{clock(start)}", 22, colour="muted")
    cv.text(x1, 130, f"{clock(end)}", 22, colour="muted", ha="right")
    cv.text(px((gap0 + gap1) / 2), 164, f"{gap1 - gap0:.2f} s of digital", 23, colour="accent", bold=True, ha="center")
    cv.text(px((gap0 + gap1) / 2), 192, "silence", 23, colour="accent", bold=True, ha="center")
    top, height = 208, 160
    mid = top + height / 2
    cv.rect(px(gap0), top, px(gap1) - px(gap0), height, fill="accent-soft", edge="accent", lw=2, dash=(3, 2))
    part = a[int(start * rate):int(end * rate)].astype(float)
    peak = np.abs(part).max()
    for k, chunk in enumerate(np.array_split(part, (x1 - x0) // 3)):
        x = x0 + 3 * k + 1.5
        cv.line([x, x], [mid - chunk.max() / peak * 76, mid - chunk.min() / peak * 76 + 1], "ink", 2)
    words = [w for w in passes["pk2"] if start <= w["s"] and w["e"] <= end + 0.1]
    groups = []
    for w in words:
        if groups and (w["s"] < gap0) == (groups[-1][1] < gap0):
            groups[-1] = [f"{groups[-1][0]} {w['raw']}", groups[-1][1], w["e"]]
        else:
            groups.append([w["raw"], w["s"], w["e"]])
    for label, s, e in groups:
        half = len(label) * 6.9
        cv.line([px(s), px(e) - 3], [top + height + 10] * 2, "muted", 4)
        cv.text(min(max((px(s) + px(e)) / 2, x0 + half), x1 - half), top + height + 44, label, 23, ha="center")
    cv.text(x0, 458, "Words and times as Parakeet v2 wrote them", 22, colour="muted")
    y = 494
    cv.line([x0, x1], [y, y], "rule", 2)
    cv.text(x0, y + 38, "Score against the audio", 26, bold=True)
    cv.text(x0, y + 70, "Log-likelihood: closer to zero is better", 22, colour="muted")
    columns = [(470, "wv3", "large-v3"), (650, "wtu", "turbo")]
    cv.text(560, y + 112, "Whisper", 22, colour="muted", ha="center")
    for x, _, label in columns:
        cv.text(x, y + 140, label, 22, colour="muted", ha="center")
    for row, word in enumerate(("changed", "unchanged")):
        yy = y + 188 + row * 46
        cv.text(x0, yy, f"“{word}”", 27, bold=True)
        for x, model, _ in columns:
            table = {norm(c)[-1]: p for p, c in job["scores"][model]}
            best = table[word] == max(table.values())
            if best:
                cv.rect(x - 70, yy - 31, 140, 42, fill="raise", edge="ink", lw=2.5, radius=8)
            cv.text(x, yy, f"{table[word]:.2f}", 27, bold=best, ha="center")
        if row == 0:
            cv.text(224, yy, "scores higher", 22, colour="muted")
    return cv.save("gate", theme, "png")


def dispute(theme, colours):
    scores = read(WORK / "scores_jobs.json")
    clips = [("fourth-only", "Clip ends before the second voice"), ("fourth-quarter-overlap", "Clip with both voices")]
    models = [("wv3", "Whisper large-v3"), ("wtu", "Whisper turbo")]
    words = ("quarter", "year")
    data = {}
    for clip, _ in clips:
        for model, _ in models:
            for word in words:
                data[clip, model, word] = max(p for p, c in scores[clip]["scores"][model] if f"fourth {word}" in c)
    low = int(np.floor(min(data.values()) / 4) * 4)
    wins = all(data[c, m, "quarter"] > data[c, m, "year"] for c, _ in clips for m, _ in models)
    cv = Canvas(782, colours)
    x0, x1 = 60, WIDTH - 60

    def px(v):
        return x0 + (x1 - x0) * (v - low) / -low

    title = "“Fourth quarter” beats “fourth year”" if wins else "“Fourth quarter” against “fourth year”"
    cv.text(24, 42, title, 31, bold=True)
    at = clock(scores["fourth-only"]["span"][1])
    cv.text(24, 80, f"Log-likelihood of each wording at about {at}", 24)
    cv.dot(36, 114, 11, "sp0", "sp0")
    cv.text(56, 122, "“fourth quarter”", 24)
    cv.dot(316, 114, 10, "paper", "sp1", 4)
    cv.text(336, 122, "“fourth year”", 24)
    y = 184
    for clip, label in clips:
        cv.text(24, y, label, 26, bold=True)
        y += 36
        for model, name in models:
            cv.text(24, y, name, 22, colour="muted")
            axis = y + 36
            cv.line([x0, x1], [axis, axis], "rule", 2)
            q, other = data[clip, model, "quarter"], data[clip, model, "year"]
            cv.line([px(other), px(q)], [axis, axis], "muted", 3)
            cv.dot(px(q), axis, 12, "sp0", "sp0")
            cv.dot(px(other), axis, 11, "paper", "sp1", 4)
            cv.text(px(q), axis + 39, f"{q:.1f}", 24, bold=True, ha="center")
            cv.text(px(other), axis + 39, f"{other:.1f}", 24, ha="center")
            y += 104
        y += 24
    axis = y - 28
    cv.line([x0, x1], [axis, axis], "muted", 1.5)
    for v in range(low, 1, 4):
        cv.line([px(v), px(v)], [axis, axis + 8], "muted", 1.5)
        cv.text(px(v), axis + 34, str(v), 22, colour="muted", ha="center")
    cv.text(WIDTH - 24, axis + 72, "Closer to zero is better →", 23, bold=True, ha="right")
    return cv.save("dispute", theme, "png")


def errors(theme, colours):
    results = read(DEMO / "results.json")
    clean, labels = results["clean"], results["labels"]
    passes = ["pk2", "pk3", "wv3", "wtu"]
    rates = {k: clean[k]["wer"] * 100 for k in clean}
    top_rate = max(rates.values())
    cv = Canvas(800, colours)
    x0, x1 = 24, WIDTH - 130
    cv.text(x0, 42, "Word errors against the clean transcript", 29, bold=True)
    low, high = min(rates[p] for p in passes), max(rates[p] for p in passes)
    cv.text(x0, 80, f"Single passes {low:.1f} to {high:.1f}%, finished {rates['final']:.1f}%", 25)

    def bar(y, key, fill, edge="none"):
        cv.text(x0, y, labels[key], 25, bold=key == "final")
        width = (x1 - x0) * rates[key] / top_rate
        if width:
            cv.rect(x0, y + 12, width, 30, fill=fill, edge=edge, lw=2)
        cv.line([x0, x0], [y + 8, y + 46], "ink", 3)
        cv.text(x0 + width + 14, y + 37, f"{rates[key]:.1f}%", 26, bold=True)

    y = 134
    for key in passes:
        bar(y, key, "muted")
        y += 76
    bar(y, "final", "accent")
    cv.text(x0, y + 74, f"{clean['final']['errors']} errors. Written by the operator from the passes.", 22, colour="muted")
    y += 106
    cv.line([x0, WIDTH - 24], [y, y], "rule", 3)
    bar(y + 46, "platform", "accent-soft", "accent")
    y += 130
    note = ["Set apart: written by hand for this demo, with", "planted errors. Its score says how many were",
            "planted, and nothing about any real platform."]
    for i, part in enumerate(note):
        cv.text(x0, y + i * 32, part, 23)
    cv.text(x0, y + 110, f"Synthetic call, {results['key_words']['clean']} words.", 22, colour="muted")
    return cv.save("errors", theme, "png")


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
        made += [draw(theme, colours[theme]) for draw in (pipeline, speakers, gate, dispute, errors)]
    made.append(before_after(colours["light"]))
    for path in filter(None, made):
        print(f"{path.relative_to(ROOT)}  {path.stat().st_size // 1000} kB")


if __name__ == "__main__":
    main()
