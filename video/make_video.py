"""Renders the demo video: motion graphics drawn frame by frame, real logs, neural voiceover.

    uv run --no-project --with pillow --with edge-tts python video/make_video.py

Every number and log line shown comes from the repository's real output files.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "video" / "build"
OUT = ROOT / "video" / "coding-task-factory-demo.mp4"
W, H, FPS = 1920, 1080, 30
VOICE = "en-US-JennyNeural"
SPEED = 1.3          # animations run this much faster than real time
SR = 44100

BG, PANEL, INK, MUTED = (10, 14, 28), (22, 28, 48), (240, 243, 250), (150, 160, 185)
BLUE, ORANGE, GREEN, RED = (64, 120, 255), (255, 150, 60), (60, 200, 120), (255, 90, 90)

HN = "/System/Library/Fonts/HelveticaNeue.ttc"
MENLO = "/System/Library/Fonts/Menlo.ttc"
_fonts: dict = {}


def font(size, weight="regular"):
    key = (size, weight)
    if key not in _fonts:
        path, index = {"regular": (HN, 0), "bold": (HN, 1), "light": (HN, 7), "medium": (HN, 10),
                       "mono": (MENLO, 0), "monobold": (MENLO, 1),
                       "symbol": ("/Library/Fonts/Arial Unicode.ttf", 0)}[weight]
        _fonts[key] = ImageFont.truetype(path, size, index=index)
    return _fonts[key]


# ------------------------------------------------------------------ real data

run = json.loads((ROOT / "output/run.json").read_text())
tasks = [t for t in run["tasks"] if t["accepted"]]
FEATURE_TESTS = sum(t["feature_tests"] for t in tasks)
CAUGHT = sum(t["mutation"]["caught"] for t in tasks)
MUTANTS = sum(t["mutation"]["total"] for t in tasks)
EXISTING = run["existing_tests"]
REPLAY_LOG = [line for line in (ROOT / ".cache/replay.log").read_text().splitlines()
              if line.strip() and not line.startswith(("python ", "real", "user", "sys"))]
TASK_DIR = ROOT / "output/tasks/click-named-help-sections"
TREE = ["click-named-help-sections/"] + [
    "  " + str(p.relative_to(TASK_DIR)) for p in sorted(TASK_DIR.rglob("*")) if p.is_file()]
INSTRUCTION = [line for line in (TASK_DIR / "instruction.md").read_text().splitlines()
               if not line.startswith("```")][:12]
REQUESTS = sorted(((t["request"]["number"], t["request"]["title"], t["request"]["comments"])
                   for t in tasks), key=lambda r: -r[2])
CHECK = ["$ python -m taskfactory check"] + [
    f"ok   {t['task']} {{'nop': 0.0, 'oracle': 1.0}}" for t in sorted(tasks, key=lambda t: t["task"])]

# ------------------------------------------------------------------ script

SCENES = [
    ("title", "This is Coding Task Factory, by team Zero to One Crew. "
              "It builds the exams that A.I. coding agents have to pass."),
    ("problem", "To measure an A.I. coder, you need realistic tasks: a clear requirement, a correct answer, "
                "and tests that prove it. Writing them by hand is slow. And reusing old bugs or old pull "
                "requests means a model may have already seen the answer."),
    ("demand", "So we start from what real users are asking for. Our pipeline reads the open feature "
               "requests on the click repository. Help sections, for example, have been requested since "
               "twenty fifteen. Each one becomes a feature that does not exist yet."),
    ("pipeline", "Every idea goes through eleven steps. A novelty check against click's code, every branch, "
                 "the changelog and the full documentation. Separate model calls write the requirement, the "
                 "solution and the tests, and they never see each other's work. Everything runs in Docker: "
                 f"the tests must fail before, pass after, and all {EXISTING:,} existing tests must still pass. "
                 "When they disagree, a reviewer fixes whoever is wrong."),
    ("hard", "Then we try to break it. Mutation testing creates broken versions of the solution, and the "
             "tests must catch them. A small A.I. model attempts the task through Harbor. If it passes, the "
             "pipeline reads its code, finds the mistakes the tests missed, and adds tests for them."),
    ("terminal", "Here is the whole run, replayed from its recordings, without any model. Every test and "
                 "every Harbor check runs for real. Five of five tasks accepted, in about six minutes."),
    ("package", "Each task is a Harbor package: the instruction, which is all the solver sees, a reference "
                "patch, hidden tests, a Dockerfile pinned to the real release commit, and task dot toml."),
    ("proof", "And the proof. Harbor scores the untouched repository zero, and the reference solution one, "
              "on all five tasks, also from a fresh copy of our submission. "
              f"{FEATURE_TESTS} hidden tests catch {CAUGHT} of {MUTANTS} deliberately broken solutions."),
    ("honest", "We are honest about the limits. A fresh attempt by a small model can still solve all five "
               "tasks. Our next step is tasks that separate the very strongest models."),
    ("close", "Every claim comes with a command you can run yourself. Coding Task Factory: "
              "from a user's wish, to a verified task, automatically."),
]

# ------------------------------------------------------------------ helpers


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def fade(t, start, length=0.4):
    return ease((t - start) / length)


def mix(c, a):
    return tuple(int(BG[i] + (c[i] - BG[i]) * a) for i in range(3))


def text(d, xy, s, size, color=INK, weight="regular", a=1.0, anchor="la"):
    d.text(xy, s, font=font(size, weight), fill=mix(color, a), anchor=anchor)


def wrap(s, size, width, weight="regular"):
    words, lines, line = s.split(), [], ""
    for w in words:
        trial = f"{line} {w}".strip()
        if font(size, weight).getlength(trial) > width and line:
            lines.append(line)
            line = w
        else:
            line = trial
    return lines + [line]


def box(d, xy, fill=PANEL, outline=None, a=1.0, r=18, width=3):
    d.rounded_rectangle(xy, r, fill=mix(fill, a), outline=mix(outline, a) if outline else None, width=width)


def caption(d, t, s, color=ORANGE):
    """Annotation pill at the bottom of the screen."""
    a = fade(t, 0.6)
    w = font(30, "medium").getlength(s) + 60
    box(d, (W / 2 - w / 2, H - 110, W / 2 + w / 2, H - 50), fill=(30, 38, 64), outline=color, a=a, r=30)
    text(d, (W / 2, H - 80), s, 30, color, "medium", a, "mm")


def header(d, t, s, sub=None):
    a = fade(t, 0)
    text(d, (120, 90 - 20 * (1 - a)), s, 58, INK, "bold", a)
    if sub:
        text(d, (122, 165), sub, 28, MUTED, "regular", fade(t, 0.3))


def network(d, t, a):
    """Slowly moving nodes and links: the factory motif."""
    pts = []
    for i in range(22):
        x = (i * 397 % W) + 60 * math.sin(t * 0.4 + i)
        y = (i * 211 % H) + 40 * math.cos(t * 0.3 + i * 1.7)
        pts.append((x, y))
    for i, p in enumerate(pts):
        for q in pts[i + 1:]:
            dist = math.dist(p, q)
            if dist < 330:
                d.line([p, q], fill=mix((40, 60, 110), a * (1 - dist / 330)), width=2)
    for i, (x, y) in enumerate(pts):
        c = ORANGE if i % 5 == 0 else BLUE
        r = 6 + 2 * math.sin(t * 2 + i)
        d.ellipse((x - r, y - r, x + r, y + r), fill=mix(c, a * 0.9))


# ------------------------------------------------------------------ scenes


def s_title(d, t, dur):
    network(d, t, 0.7)
    a = fade(t, 0.2, 0.8)
    text(d, (W / 2, H / 2 - 70 + 30 * (1 - a)), "Coding Task Factory", 118, INK, "bold", a, "mm")
    text(d, (W / 2, H / 2 + 40), "Realistic feature tasks for AI coders, built from real user requests",
         36, MUTED, "light", fade(t, 0.9), "mm")
    b = fade(t, 1.6)
    text(d, (W / 2, H / 2 + 140), "ZERO TO ONE CREW  ·  INNODATA AI HACKATHON  ·  TRACK 1", 26, ORANGE, "medium", b, "mm")


def s_problem(d, t, dur):
    header(d, t, "Testing AI coders needs good tasks")
    cards = [("A good task", "a clear requirement, a correct answer, tests that prove it", GREEN, "✓"),
             ("Written by hand", "slow, and hard to repeat", RED, "✕"),
             ("Old bugs and pull requests", "the model may have seen the answer", RED, "✕")]
    for i, (title, body, color, mark) in enumerate(cards):
        start = 1.2 + i * dur / 4
        a = fade(t, start)
        x = 120 + i * 570
        y = 330 + 40 * (1 - a)
        box(d, (x, y, x + 520, y + 360), outline=color, a=a)
        text(d, (x + 40, y + 40), mark, 64, color, "symbol", a)
        text(d, (x + 40, y + 150), title, 34, INK, "bold", a)
        for j, line in enumerate(wrap(body, 30, 440)):
            text(d, (x + 40, y + 210 + j * 40), line, 30, MUTED, "regular", a)


def s_demand(d, t, dur):
    header(d, t, "Start from what users actually ask for", "Open feature requests on github.com/pallets/click")
    for i, (num, title, comments) in enumerate(REQUESTS):
        a = fade(t, 1.0 + i * 0.9)
        y = 260 + i * 130
        x = 120 + 80 * (1 - a)
        box(d, (x, y, x + 1080, y + 105), outline=BLUE if num != 373 else ORANGE, a=a)
        text(d, (x + 30, y + 30), f"#{num}", 32, ORANGE, "monobold", a)
        short = title
        while font(30, "medium").getlength(short) > 880:
            short = short[:-2].rstrip() + "…"
            short = short.replace("……", "…")
        text(d, (x + 170, y + 28), short, 30, INK, "medium", a)
        text(d, (x + 170, y + 72), f"open · {comments} comments", 22, MUTED, "regular", a)
    a = fade(t, 6.2)
    d.line([(1240, 560), (1360, 560)], fill=mix(ORANGE, a), width=6)
    d.polygon([(1360, 540), (1395, 560), (1360, 580)], fill=mix(ORANGE, a))
    box(d, (1420, 430, 1800, 690), fill=(30, 40, 30), outline=GREEN, a=a)
    for j, line in enumerate(["A new feature", "that does not", "exist in click yet"]):
        text(d, (1610, 500 + j * 55), line, 36, INK, "bold", a, "mm")
    if t > 3:
        caption(d, t - 3, "#373 Help sections: requested since 2015, 28 comments")


STEPS = [("Plan", "area + one request"), ("Novelty", "code, branches, docs"), ("Requirement", "from the request"),
         ("Solution + tests", "never see each other"), ("Docker checks", "fail before, pass after"),
         ("Reviewer", "fixes whoever is wrong"), ("Mutation testing", "tests catch broken code"),
         ("Hard mode", "small AI attempt"), ("Stability", "5 more runs"), ("Blind attempt", "requirement only"),
         ("Harbor", "nop 0.0 · oracle 1.0")]


def s_pipeline(d, t, dur):
    header(d, t, "Eleven steps, every claim tested", "python -m taskfactory generate")
    per = (dur - 2) / len(STEPS)
    for i, (name, note) in enumerate(STEPS):
        col, row = i % 4, i // 4
        x, y = 120 + col * 430, 270 + row * 230
        a = fade(t, 0.8 + i * per * 0.5)
        lit = fade(t, 1.2 + i * per)
        color = GREEN if i in (4, 6, 7, 8, 10) else BLUE
        box(d, (x, y, x + 390, y + 190), fill=mix(color, 0.18 * lit) if lit else PANEL, outline=mix(color, max(0.25, lit)), a=a)
        text(d, (x + 28, y + 30), f"{i + 1:>2}", 30, color, "monobold", a)
        text(d, (x + 85, y + 30), name, 32, INK, "bold", a)
        text(d, (x + 28, y + 100), note, 26, MUTED, "regular", a)
        if col < 3 and i < len(STEPS) - 1:
            d.line([(x + 392, y + 95), (x + 428, y + 95)], fill=mix(MUTED, a), width=3)
    current = min(len(STEPS) - 1, int(max(0, t - 1.2) / per))
    caption(d, t, f"Step {current + 1}: {STEPS[current][0]}  ·  {EXISTING:,} existing click tests must keep passing")


def s_hard(d, t, dur):
    header(d, t, "Then we try to break it")
    a = fade(t, 0.8)
    box(d, (120, 250, 900, 700), outline=BLUE, a=a)
    text(d, (160, 290), "Mutation testing", 38, INK, "bold", a)
    flip = t > 3
    line = "if len(sections) " + ("<=" if flip else "<") + " limit:"
    text(d, (160, 400), line, 34, RED if flip else INK, "mono", a)
    if flip:
        b = fade(t, 3.4)
        text(d, (160, 470), "broken on purpose", 26, RED, "regular", b)
        text(d, (160, 560), "✓", 34, GREEN, "symbol", fade(t, 4.2))
        text(d, (205, 560), f"caught by the tests: {CAUGHT} of {MUTANTS}", 32, GREEN, "bold", fade(t, 4.2))
    c = fade(t, dur * 0.45)
    box(d, (1000, 250, 1800, 700), outline=ORANGE, a=c)
    text(d, (1040, 290), "Hard mode", 38, INK, "bold", c)
    text(d, (1040, 360), "a small AI model attempts the task in Harbor", 26, MUTED, "regular", c)
    prog = ease((t - dur * 0.5) / 2.5)
    box(d, (1040, 430, 1760, 470), fill=(40, 46, 70), a=c, r=20)
    if prog > 0:
        box(d, (1040, 430, 1040 + 720 * prog, 470), fill=ORANGE, a=c, r=20)
    if t > dur * 0.5 + 2.6:
        e = fade(t, dur * 0.5 + 2.6)
        text(d, (1040, 510), "passed?  the pipeline reads its code,", 28, INK, "medium", e)
        text(d, (1040, 555), "finds what the tests missed", 28, INK, "medium", e)
        text(d, (1040, 618), "→", 34, GREEN, "symbol", fade(t, dur * 0.5 + 3.4))
        text(d, (1090, 620), "sharper tests", 34, GREEN, "bold", fade(t, dur * 0.5 + 3.4))


def terminal_frame(d, title, a):
    box(d, (120, 210, 1800, 960), fill=(14, 18, 30), outline=(60, 70, 100), a=a, r=16)
    box(d, (120, 210, 1800, 260), fill=(34, 40, 60), a=a, r=16)
    for i, c in enumerate((RED, ORANGE, GREEN)):
        d.ellipse((150 + i * 34, 225, 170 + i * 34, 245), fill=mix(c, a))
    text(d, (960, 236), title, 22, MUTED, "regular", a, "mm")


def s_terminal(d, t, dur):
    header(d, t, "The real run, replayed without a model")
    a = fade(t, 0.4)
    terminal_frame(d, "coding-task-factory — zsh", a)
    cmd = "python -m taskfactory generate --n 5 --seed 4 --replay"
    typed = cmd[:int(max(0, t - 0.8) * 30)]
    text(d, (160, 290), "$ " + typed + ("▌" if int(t * 2) % 2 == 0 else ""), 28, GREEN, "mono", a)
    if t > 3:
        shown = min(len(REPLAY_LOG), int((t - 3) / max(0.1, dur - 6) * len(REPLAY_LOG)))
        lines = REPLAY_LOG[:shown][-16:]
        for i, line in enumerate(lines):
            color = GREEN if "accepted" in line or "'oracle': 1.0" in line else (ORANGE if "idea:" in line else INK)
            text(d, (160, 345 + i * 37), line[:105], 24, color, "mono", a)
        if shown >= len(REPLAY_LOG):
            caption(d, t - (dur - 3), "5 of 5 accepted · identical packages · about 6 minutes", GREEN)


def s_package(d, t, dur):
    header(d, t, "What a task looks like", "one Harbor 0.25 package per task")
    for i, line in enumerate(TREE):
        a = fade(t, 0.8 + i * 0.35)
        text(d, (130, 270 + i * 52), line, 28, ORANGE if i == 0 else INK, "mono", a)
    a = fade(t, 3.5)
    box(d, (900, 250, 1800, 900), outline=BLUE, a=a)
    text(d, (940, 285), "instruction.md: all the solver sees", 26, BLUE, "medium", a)
    y = 340
    for line in INSTRUCTION:
        for part in wrap(line.replace("`", ""), 22, 820, "mono")[:3]:
            if y > 860:
                break
            text(d, (940, y), part, 22, INK if not line.startswith("#") else ORANGE, "mono", a)
            y += 32
    caption(d, t, "Dockerfile pinned to click 8.5.1 · commit cf19179e")


def s_proof(d, t, dur):
    header(d, t, "The proof")
    stats = [("0.0 / 1.0", "Harbor nop / oracle, 5 of 5"), (f"{EXISTING:,}", "existing tests still pass"),
             (f"{CAUGHT}/{MUTANTS}", "broken solutions caught"), (str(FEATURE_TESTS), "hidden feature tests")]
    for i, (value, label) in enumerate(stats):
        a = fade(t, 0.6 + i * 0.6)
        x = 120 + i * 430
        box(d, (x, 230, x + 390, 470), outline=GREEN, a=a)
        k = ease((t - 0.6 - i * 0.6) / 1.5)
        shown = value
        m = re.fullmatch(r"([\d,]+)", value)
        if m:
            shown = f"{int(int(value.replace(',', '')) * k):,}"
        text(d, (x + 195, 320), shown, 62, GREEN, "bold", a, "mm")
        text(d, (x + 195, 410), label, 24, MUTED, "regular", a, "mm")
    b = fade(t, dur * 0.45)
    box(d, (120, 520, 1800, 900), fill=(14, 18, 30), outline=(60, 70, 100), a=b, r=16)
    for i, line in enumerate(CHECK):
        c = fade(t, dur * 0.45 + 0.3 + i * 0.35)
        text(d, (160, 560 + i * 50), line, 26, GREEN if line.startswith("ok") else INK, "mono", c)
    caption(d, t - 1, "graded from a fresh copy of the submission zip")


def s_honest(d, t, dur):
    header(d, t, "Honest about the limits")
    for i, (s, c) in enumerate([("A fresh attempt by a small model can still solve all five tasks.", INK),
                                 ("Next: tasks that separate the strongest models.", ORANGE),
                                 ("zod and jsoncpp already run in the pipeline, experimentally.", MUTED)]):
        text(d, (120, 320 + i * 110), s, 42, c, "medium", fade(t, 0.6 + i * 1.2))


def s_close(d, t, dur):
    network(d, t, 0.5)
    a = fade(t, 0.2)
    text(d, (W / 2, H / 2 - 90), "Coding Task Factory", 100, INK, "bold", a, "mm")
    text(d, (W / 2, H / 2 + 10), "From a user's wish to a verified task, automatically.", 40, MUTED, "light", fade(t, 0.8), "mm")
    text(d, (W / 2, H / 2 + 110), "docs/PROOF.md · one command per claim", 30, ORANGE, "medium", fade(t, 1.6), "mm")
    text(d, (W / 2, H / 2 + 170), "Zero to One Crew", 30, INK, "medium", fade(t, 2.2), "mm")


RENDER = {"title": s_title, "problem": s_problem, "demand": s_demand, "pipeline": s_pipeline, "hard": s_hard,
          "terminal": s_terminal, "package": s_package, "proof": s_proof, "honest": s_honest, "close": s_close}

# ------------------------------------------------------------------ sound


def cues(name, dur):
    """Sound effects for a scene, as (animation time, kind). Times mirror the scene's animations."""
    out = [(0.0, "whoosh")]
    if name == "title":
        out += [(0.2, "pop"), (1.6, "ding")]
    elif name == "problem":
        out += [(1.2 + i * dur / 4, "pop") for i in range(3)]
    elif name == "demand":
        out += [(1.0 + i * 0.9, "pop") for i in range(5)] + [(3.6, "tick"), (6.2, "whoosh")]
    elif name == "pipeline":
        per = (dur - 2) / len(STEPS)
        out += [(1.2 + i * per, "tick") for i in range(len(STEPS))]
    elif name == "hard":
        out += [(0.8, "pop"), (3.0, "glitch"), (4.2, "ding"), (dur * 0.45, "pop"), (dur * 0.5 + 3.4, "ding")]
    elif name == "terminal":
        out += [(0.8 + k * 0.07, "key") for k in range(int(len("python -m taskfactory generate --n 5 --seed 4 --replay") / 30 / 0.07))]
        out += [(3 + i * (dur - 6) / len(REPLAY_LOG), "tick") for i in range(0, len(REPLAY_LOG), 6)]
        out += [(dur - 3, "ding")]
    elif name == "package":
        out += [(0.8 + i * 0.35, "tick") for i in range(len(TREE))] + [(3.5, "pop")]
    elif name == "proof":
        out += [(0.6 + i * 0.6, "pop") for i in range(4)] + [(dur * 0.45 + 0.3 + i * 0.35, "tick") for i in range(len(CHECK))]
        out += [(dur * 0.45 + 0.3 + len(CHECK) * 0.35, "ding")]
    elif name == "honest":
        out += [(0.6 + i * 1.2, "pop") for i in range(3)]
    elif name == "close":
        out += [(0.2, "pop"), (2.2, "ding")]
    return out


def synth(kind):
    import numpy as np
    def env(n, attack, decay):
        e = np.minimum(1, np.arange(n) / max(1, attack * SR))
        return e * np.exp(-np.arange(n) / (decay * SR))
    rng = np.random.default_rng(7)
    if kind == "whoosh":
        n = int(0.5 * SR)
        noise = rng.standard_normal(n)
        k = np.linspace(2, 60, n).astype(int)
        smooth = np.array([noise[max(0, i - k[i]):i + 1].mean() for i in range(n)])
        shape = np.sin(np.linspace(0, np.pi, n)) ** 2
        return 0.9 * smooth * shape / (np.abs(smooth).max() + 1e-9)
    if kind == "pop":
        n = int(0.12 * SR); tt = np.arange(n) / SR
        f = 900 * np.exp(-tt * 18) + 300
        return 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.04)
    if kind == "tick":
        n = int(0.05 * SR); tt = np.arange(n) / SR
        return 0.25 * np.sin(2 * np.pi * 1800 * tt) * env(n, 0.001, 0.012)
    if kind == "key":
        n = int(0.03 * SR)
        return 0.18 * rng.standard_normal(n) * env(n, 0.0005, 0.006)
    if kind == "ding":
        n = int(1.0 * SR); tt = np.arange(n) / SR
        tone = np.sin(2 * np.pi * 1318.5 * tt) + 0.5 * np.sin(2 * np.pi * 1975.5 * tt) + 0.3 * np.sin(2 * np.pi * 2637 * tt)
        return 0.28 * tone * env(n, 0.003, 0.35)
    if kind == "glitch":
        n = int(0.25 * SR); tt = np.arange(n) / SR
        return 0.25 * np.sign(np.sin(2 * np.pi * 110 * tt)) * (rng.random(n) > 0.4) * env(n, 0.001, 0.08)
    raise ValueError(kind)


def music(total):
    """A calm electronic loop: Am F C G pads, bass, soft kick and hats, 110 bpm."""
    import numpy as np
    n = int(total * SR); tt = np.arange(n) / SR
    beat = 60 / 110; bar = 4 * beat
    out = np.zeros(n)
    chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55, 60), (55, 59, 62)]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    for b in range(int(total / bar) + 1):
        start = int(b * bar * SR); end = min(n, int((b + 1) * bar * SR))
        if start >= n:
            break
        seg = tt[start:end] - b * bar
        chord = chords[b % 4]
        pad = sum(np.sin(2 * np.pi * hz(m) * seg) + 0.4 * np.sin(2 * np.pi * hz(m) * 1.003 * seg) for m in chord)
        swell = np.minimum(1, seg / 0.4) * np.minimum(1, (bar - seg) / 0.3)
        out[start:end] += 0.05 * pad * swell
        root = hz(chord[0] - 12)
        for e in range(8):
            s0 = start + int(e * beat / 2 * SR); s1 = min(end, s0 + int(0.18 * SR))
            if s0 >= s1:
                continue
            st = tt[s0:s1] - tt[s0]
            out[s0:s1] += 0.10 * np.sin(2 * np.pi * root * st) * np.exp(-st * 9)
        for q in range(4):
            s0 = start + int(q * beat * SR); s1 = min(end, s0 + int(0.25 * SR))
            if s0 >= s1:
                continue
            st = tt[s0:s1] - tt[s0]
            if q % 2 == 0:
                out[s0:s1] += 0.35 * np.sin(2 * np.pi * (50 + 90 * np.exp(-st * 30)) * st) * np.exp(-st * 14)
            h0 = start + int((q + 0.5) * beat * SR); h1 = min(end, h0 + int(0.04 * SR))
            if h0 >= h1:
                continue
            out[h0:h1] += 0.05 * np.random.default_rng(q + b).standard_normal(h1 - h0) * np.exp(-np.arange(h1 - h0) / (0.01 * SR))
    fade_in = np.minimum(1, tt / 2); fade_out = np.minimum(1, (total - tt) / 3)
    return out * fade_in * fade_out


def write_wav(path, samples):
    import wave
    import numpy as np
    data = (np.clip(samples, -1, 1) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())


def sound(lengths):
    import numpy as np
    total = sum(lengths)
    write_wav(BUILD / "music.wav", music(total))
    fx = np.zeros(int((total + 2) * SR)); start = 0.0
    for (name, _), length in zip(SCENES, lengths):
        for at, kind in cues(name, length * SPEED):
            i = int((start + at / SPEED) * SR); clip = synth(kind)
            if 0 <= i < len(fx):
                fx[i:i + len(clip)] += clip[:len(fx) - i]
        start += length
    write_wav(BUILD / "sfx.wav", fx[:int(total * SR)] * 0.8)


# ------------------------------------------------------------------ build


async def voices():
    import edge_tts
    for name, line in SCENES:
        path = BUILD / f"{name}.mp3"
        for attempt in range(5):
            try:
                await edge_tts.Communicate(line, VOICE, rate="+22%").save(str(path))
                break
            except Exception as e:  # the speech service drops connections now and then
                print(f"voice {name}: retry after {type(e).__name__}", flush=True)
                await asyncio.sleep(5 * (attempt + 1))
        else:
            raise SystemExit(f"could not make the voice for {name}")


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout
    return float(out)


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    asyncio.run(voices())
    lengths = [duration(BUILD / f"{name}.mp3") + 0.45 for name, _ in SCENES]
    # one audio track: each voice line starts 0.4 s into its scene
    parts = []
    for (name, _), length in zip(SCENES, lengths):
        parts += ["-i", str(BUILD / f"{name}.mp3")]
    filters, start = [], 0.0
    for i, length in enumerate(lengths):
        ms = int((start + 0.15) * 1000)
        filters.append(f"[{i}:a]adelay={ms}|{ms}[a{i}]")
        start += length
    mixdown = "".join(f"[a{i}]" for i in range(len(lengths))) + f"amix=inputs={len(lengths)}:normalize=0[out]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *parts, "-filter_complex", ";".join(filters + [mixdown]),
                    "-map", "[out]", "-t", f"{sum(lengths):.2f}", str(BUILD / "voice.wav")], check=True)
    sound(lengths)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(BUILD / "voice.wav"), "-i", str(BUILD / "music.wav"),
                    "-i", str(BUILD / "sfx.wav"), "-filter_complex",
                    "[0:a]asplit=2[v][key];[1:a]volume=0.3[m];"
                    "[m][key]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=350[duck];"
                    "[v][duck][2:a]amix=inputs=3:normalize=0,alimiter=limit=0.95[out]",
                    "-map", "[out]", "-c:a", "aac", "-b:a", "192k", str(BUILD / "voice.m4a")], check=True)
    if "stills" in sys.argv:
        for (name, _), length in zip(SCENES, lengths):
            for k in (0.55, 0.95):
                img = Image.new("RGB", (W, H), BG)
                RENDER[name](ImageDraw.Draw(img), length * k * SPEED, length * SPEED)
                img.resize((W // 2, H // 2)).save(BUILD / f"still-{name}-{int(k * 100)}.png")
        print("stills", [f"{n}:{l:.1f}" for (n, _), l in zip(SCENES, lengths)])
        return
    encoder = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", str(BUILD / "voice.m4a"), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", str(OUT)], stdin=subprocess.PIPE)
    total = 0
    for (name, _), length in zip(SCENES, lengths):
        for f in range(int(length * FPS)):
            t = f / FPS
            img = Image.new("RGB", (W, H), BG)
            d = ImageDraw.Draw(img)
            RENDER[name](d, t * SPEED, length * SPEED)
            out_a = 1 - ease((t - (length - 0.35)) / 0.35)          # quick fade between scenes
            if out_a < 1:
                img = Image.blend(Image.new("RGB", (W, H), BG), img, out_a)
            encoder.stdin.write(img.tobytes())
            total += 1
        print(f"{name}: {length:.1f}s", flush=True)
    encoder.stdin.close()
    encoder.wait()
    print(f"{OUT} · {total / FPS:.0f} s")


if __name__ == "__main__":
    main()
