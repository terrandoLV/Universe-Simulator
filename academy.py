# SPDX-License-Identifier: GPL-3.0-only
"""Offline, chapter-based tours layered over the existing atlas."""

import atexit
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pygame as pg

import gallery
from interface import EDGE, GOLD, SUB, WHITE, distance, wrap
from settings import PROFILE

MODES = ["Manual", "Automatic", "Cinematic"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]
BOOK = PROFILE.with_name("academy.json")
GLOSSARY = [
    (
        "AU",
        "The astronomical unit is about 150 million km, close to the mean Earth–Sun distance.",
    ),
    (
        "Light-year",
        "Distance light travels through vacuum in one year, about 9.46 trillion kilometers.",
    ),
    (
        "Parsec",
        "A distance of about 3.26 light-years, defined from the geometry of parallax.",
    ),
    (
        "Luminosity",
        "Total energy radiated per unit time. Apparent brightness also depends on distance.",
    ),
    (
        "Redshift",
        "Fractional change in wavelength toward longer waves. Cosmic expansion stretches light.",
    ),
    ("Lookback time", "Time since the light arriving today began its journey."),
    (
        "Comoving distance",
        "Separation measured on a grid expanding with the universe, normalized to today.",
    ),
    (
        "Event horizon",
        "A boundary beyond which even outward-directed light cannot escape.",
    ),
    (
        "Lensing",
        "Deflection of light by gravity, sometimes producing several images of one source.",
    ),
    (
        "Habitable zone",
        "Orbital region where suitable atmospheric conditions might allow liquid surface water.",
    ),
    (
        "Transit",
        "Passage in front of another object. A planet crossing a star blocks some of its light.",
    ),
    ("Tides", "Unequal gravitational pulls across an extended body."),
    ("Fusion", "Combining light nuclei into heavier ones can release energy."),
    ("Void", "A region containing far fewer galaxies than average."),
    (
        "Filament",
        "A long concentration of matter linking dense knots of the cosmic web.",
    ),
]


def clean(s):
    return s.replace("[", "").replace("]", "")


class Academy:
    def __init__(self, a):
        self.a = a
        self.books = json.loads(
            (Path(__file__).parent / "data/academy.json").read_text("utf8")
        )
        self.active = self.paused = False
        self.proc = None
        self.page = self.filter = self.mode = self.tab = self.idx = self.step = 0
        self.voice = False
        self.offset = None
        self.dragging = None
        self.confirm = False
        self.state = {"resume": {}, "done": [], "pins": [], "scores": {}}
        if not a.test:
            try:
                saved = json.loads(BOOK.read_text("utf8"))
                if all(type(saved[k]) == type(v) for k, v in self.state.items()):
                    self.state = saved
            except (OSError, ValueError, KeyError, TypeError):
                pass
            atexit.register(self.silence)

    def save(self):
        if self.a.test:
            return
        try:
            BOOK.parent.mkdir(parents=True, exist_ok=True)
            tmp = BOOK.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state), "utf8")
            tmp.replace(BOOK)
        except OSError:
            self.a.notice("Progress could not be saved")

    def silence(self):
        if self.proc:
            if self.proc.poll() is None:
                self.proc.terminate()
            self.proc = None
            if self.a.audio_ok and pg.mixer.get_init():
                pg.mixer.music.set_volume(self.a.prefs["music"] / 100)

    def speak(self):
        if sys.platform != "win32":
            self.voice = False
            return
        try:
            self.proc = subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; [Console]::InputEncoding=[Text.Encoding]::UTF8; $v.Speak([Console]::In.ReadToEnd())",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            self.proc.stdin.write(
                (self.ch["name"] + ". " + self.steps[self.part][1]).encode("utf8")
            )
            self.proc.stdin.close()
            if self.a.audio_ok:
                pg.mixer.music.set_volume(self.a.prefs["music"] / 400)
        except OSError:
            self.voice = False
            self.silence()

    def stop(self):
        self.silence()
        self.active = self.paused = False

    def visit(self, i, j):
        a = self.a
        self.silence()
        a.cosmos.stop()
        self.idx = i
        self.book = self.books[i]
        self.rows = self.book["chapters"]
        if j >= len(self.rows):
            if i not in self.state["done"]:
                self.state["done"].append(i)
            self.state["resume"][str(i)] = 0
            self.save()
            self.stop()
            a.overlay = "review"
            a.panel_open = False
            return
        self.step = max(0, j)
        self.ch = self.rows[self.step]
        self.active = True
        self.paused = False
        self.time = self.tab = self.part = 0
        self.dragging = None
        self.spoken = False
        a.choose(self.ch["target"], True)
        a.panel_open = self.mode != 2
        if self.mode == 2 and a.cam.flight:
            a.cam.flight[1] *= 1.25
        self.guide = clean(self.ch["line"])
        self.steps = []

        def pages(title, text):
            # Keep complete sentences together and leave room for font scaling.
            block = ""
            for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
                candidate = (block + " " + sentence).strip()
                if block and len(wrap(candidate, 390, 16)) > 5:
                    self.steps.append((title, block))
                    block = ""
                if len(wrap(sentence, 390, 16)) > 5:
                    lines = wrap(sentence, 390, 16)
                    for start in range(0, len(lines), 5):
                        self.steps.append((title, " ".join(lines[start : start + 5])))
                else:
                    block = (block + " " + sentence).strip()
            if block:
                self.steps.append((title, block))

        pages("Guide", self.guide)
        if "insight" in self.ch:
            pages("A closer look", self.ch["insight"])
        o = a.atlas[a.selected]
        if i == 14:
            epochs = a.cosmos.options["epochs"]
            fact = (
                epochs[[0, 1, 2, 3, 4, 6, 8, 8, 9, 10][j]][2]
                if j < 10
                else (
                    "Gravity will bind the remaining core as it cools. A white dwarf no longer relies on fusion for support."
                    if j == 10
                    else "Dark energy is a name for the unknown cause of accelerated expansion. Forecasts depend on how it changes over time."
                )
            )
            pages("Did you know?", fact)
            pages(
                "Time and evidence",
                [
                    "We infer the earliest conditions from surviving signals, including the abundance of light elements. The glowing sphere here is an illustration.",
                    "The first nuclei formed within minutes. Much later, nuclei captured electrons to form neutral atoms. These are two separate milestones.",
                    "Light released around 380,000 years after the Big Bang has been stretched so much that we detect it in microwaves today.",
                    "Dark ages refers to the lack of shining stars. Gas was already present and gravity continued to gather it into denser regions.",
                    "The first stars formed from gas made almost entirely of hydrogen and helium. Generations of stars gradually enriched the gas with heavier elements.",
                    "Distant galaxies may disappear in short-wavelength images but reappear in infrared. Astronomers use this clue to identify early galaxy candidates.",
                    "At a junction of filaments, matter arrives from several directions. Such junctions are promising places to look for rich galaxy clusters.",
                    "Some stars still move together long after their original satellite galaxy was torn apart. Stellar streams help reconstruct our galaxy's past.",
                    "Tiny grains in meteorites preserve evidence of stars older than the Sun. Their mix of isotopes can differ from that of the surrounding rock.",
                    "A larger telescope gathers more faint light. It cannot collect a signal that has not yet had time to reach us.",
                    "The Sun lacks the mass needed for a core-collapse supernova. Its outer layers will disperse and its exposed core will cool over time.",
                    "A forecast depends on assumptions. If the behavior of dark energy changes, the long-term expansion history could also change.",
                ][j],
            )
        else:
            pages("Did you know?", o["text"])
            for _, body in o.get("guide", []):
                for paragraph in body.split("\n\n"):
                    pages("Field notes", paragraph)
        fields = [o["classification"]]
        if o.get("location"):
            fields.append("Location   ·   " + o["location"])
        if o.get("size") and o["size"] != "Not established":
            fields.append("Extent   ·   " + o["size"])
        if o.get("distance"):
            fields.append("From Earth   ·   " + distance(o["distance"]))
        for key in ("mass", "temperature", "luminosity", "age"):
            if key in o:
                value = str(o[key])
                if key == "temperature" and value.isnumeric():
                    value += " K"
                fields.append(key.title() + "   ·   " + value)
        fields.extend(f"{k}   ·   {v}" for k, v in o.get("facts", {}).items())
        block = []
        for field in fields:
            if block and sum(len(wrap(row, 390, 16)) for row in block + [field]) > 5:
                self.steps.append(("Field notes", "\n".join(block)))
                block = []
            if len(wrap(field, 390, 16)) > 5:
                pages("Field notes", field)
            else:
                block.append(field)
        if block:
            self.steps.append(("Field notes", "\n".join(block)))
        self.state["resume"][str(i)] = self.step
        self.save()

    def tick(self, dt):
        a = self.a
        if a.selected != self.ch["target"]:
            self.stop()
            return
        if self.proc and self.proc.poll() is not None:
            if self.proc.returncode:
                self.voice = False
            self.silence()
        if (
            self.paused
            or a.overlay
            or a.cam.flight
            or self.tab
            or self.dragging
            or (not a.panel_open and self.mode != 2)
        ):
            return
        self.time += dt
        if self.voice and not self.spoken:
            self.spoken = True
            self.speak()
        if self.mode and not self.proc and self.time > self.duration():
            self.advance_step(1)
        elif (
            not a.drag
            and a.cam.mode == "Orbit"
            and not a.prefs["Slow rotation"]
            and not a.prefs["arrival"]
            and self.time > 1
        ):
            a.cam.yaw += dt * 0.016

    def duration(self):
        return (
            18 if self.mode == 2 else 5 + len(self.steps[self.part][1].split()) * 0.45
        )

    def advance_step(self, direction):
        if not 0 <= self.part + direction < len(self.steps):
            if direction > 0 or self.step:
                self.visit(self.idx, self.step + direction)
                if direction < 0:
                    self.part = len(self.steps) - 1
            return
        self.silence()
        self.spoken = False
        self.time = self.tab = self.a.ui.scroll = 0
        self.part += direction

    def handle(self, e):
        a = self.a
        if a.overlay == "quiz":
            if e.type == pg.KEYDOWN and e.key != pg.K_F11:
                if e.key == pg.K_ESCAPE and not getattr(e, "repeat", False):
                    self.confirm = not self.confirm
                return True
            if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                key = a.ui.action(a.ui.logical(e.pos))
                allowed = (
                    ("stay", "leave") if self.confirm else ("answer", "continue", "ask")
                )
                if isinstance(key, tuple) and key[0] == "academy" and key[1] in allowed:
                    self.command(key)
                return True
        if self.dragging and e.type in (pg.MOUSEBUTTONUP, pg.WINDOWFOCUSLOST):
            self.dragging = None
        if self.active and a.show and not a.overlay and a.panel_open and not self.tab:
            if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                pos = a.ui.logical(e.pos)
                if a.ui.action(pos) == "move_dialogue":
                    self.dragging = (pos[0] - a.ui.panel.x, pos[1] - a.ui.panel.y)
                    return True
            if e.type == pg.MOUSEMOTION and self.dragging:
                x, y = a.ui.logical(e.pos)
                self.offset = (x - self.dragging[0], y - self.dragging[1])
                return True
        if e.type == pg.KEYDOWN and not a.overlay and self.active:
            action = {
                pg.K_ESCAPE: "exit",
                pg.K_SPACE: "pause",
                pg.K_RETURN: "forward",
                pg.K_RIGHT: "forward",
                pg.K_LEFT: "backward",
            }.get(e.key)
            if action:
                self.command(("academy", action, None))
                return True
            if e.key == pg.K_f:
                a.action("focus")
                return True
        return False

    def command(self, key):
        a = self.a
        if key == "Y":
            self.page = self.filter = 0
            a.overlay = "academy"
            a.show = True
            self.silence()
            return
        k, v = key[1:]
        if k == "start":
            self.visit(v, self.state["resume"].get(str(v), 0))
        elif k == "visit":
            self.visit(*v)
        elif k == "filter":
            self.page = 0
            self.filter = v
        elif k == "page":
            self.page = v
        elif k == "mode":
            self.mode = (self.mode + 1) % 3
            if self.active:
                a.panel_open = self.mode != 2
                self.time = 0
        elif k == "voice":
            self.voice = not self.voice
            self.spoken = False
            self.silence()
        elif k == "tab":
            self.tab = v
            a.ui.scroll = 0
        elif k == "pause":
            self.paused = not self.paused
            self.silence()
            self.spoken = False
        elif k == "exit":
            self.stop()
            a.cam.cancel()
            a.panel_open = False
            a.show = True
        elif k in ("prev", "next"):
            self.visit(self.idx, self.step + (1 if k == "next" else -1))
        elif k in ("forward", "backward"):
            self.advance_step(1 if k == "forward" else -1)
        elif k == "ask":
            self.confirm = True
        elif k == "stay":
            self.confirm = False
        elif k == "leave":
            self.confirm = False
            a.overlay = "review"
        elif k == "pin":
            pins = self.state["pins"]
            item = [self.idx, self.step]
            if item in pins:
                pins.remove(item)
            else:
                pins.append(item)
            self.save()
        elif k == "quiz":
            self.confirm = False
            self.q = self.score = 0
            self.answer = None
            a.overlay = "quiz"
        elif k == "answer" and self.answer == None:
            self.answer = v
            self.score += int(v == self.q)
        elif k == "continue" and self.answer is not None:
            self.answer = None
            self.q += 1
            if self.q == 5:
                self.state["scores"][str(self.idx)] = self.score
                self.save()
                a.overlay = "review"
        elif k == "lab":
            self.lab = v
            self.val = (
                [0, 1, 2, 3, 4, 6, 8, 8, 9, 10, 11, 12][self.step]
                if v == "Epochs" and self.idx == 14
                else 0
            )
            self.start = pg.time.get_ticks()
            a.overlay = "lab"
        elif k == "value":
            self.val = v
            self.start = pg.time.get_ticks()
        elif k == "compare":
            a.action("compare")
            other = [
                "Earth",
                "Earth",
                "Sun",
                "Sun",
                "Earth",
                "Milky Way",
                "Earth",
                "Sun",
                "Sagittarius A*",
                "Milky Way",
                "Milky Way",
                "Earth",
                "Sun",
                "Sun",
                "Milky Way",
                "Sun",
                "Sirius B",
                "Solar System",
            ][self.idx]
            a.cosmos.second = other if other != a.selected else "Sun"
        elif k == "details":
            self.stop()
            a.panel_open = True
            a.ui.scroll = 0

    def button(self, r, text, k, v=None, on=False):
        self.a.ui.button(r, text, ("academy", k, v), on, px=14)

    def dialogue(self):
        a = self.a
        u = a.ui
        b = self.button
        w = 448
        title, text = self.steps[self.part]
        lines = [
            line
            for para in text.splitlines()
            for line in wrap(para, u.px(w - 40), u.px(16))
        ]
        h = min(u.h - 194, 376)
        left, top = self.offset or (u.w - w - 18, max(112, (u.h - h) // 2))
        x = int(max(8, min(u.w - w - 8, left)))
        y = int(max(68, min(u.h - h - 78, top)))
        u.panel = u.box((x, y, w, h))
        u.actions.append((u.panel, "none"))
        u.actions.append((pg.Rect(x, y, w - 49, 49), "move_dialogue"))
        u.label(
            f"{self.step + 1:02} / {len(self.rows)}    " + self.book["title"],
            x + 18,
            y + 23,
            14,
            SUB,
            True,
            limit=w - 76,
        )
        u.button((x + w - 45, y + 9, 33, 29), "−", "close")
        u.line(EDGE, (x + 16, y + 45), (x + w - 16, y + 45))
        photo = pg.Rect(x + 18, y + 59, 104, 78)
        rec = gallery.catalog().get(a.selected)
        if rec and gallery.display(u, rec, photo, u.px(8)):
            u.actions.append((photo, "photo"))
        u.label(self.ch["name"], x + 138, y + 80, 23, WHITE, True, limit=w - 155)
        u.label(
            f"{title}    •    {self.part + 1} of {len(self.steps)}",
            x + 138,
            y + 114,
            15,
            GOLD,
            True,
        )
        bottom = y + h
        clip = pg.Rect(x + 18, y + 149, w - 36, h - 235)
        u.maxscroll = max(0, len(lines) * 22 - clip.h)
        u.scroll = min(u.scroll, u.maxscroll)
        u.clip(clip)
        for j, line in enumerate(lines):
            u.label(line, clip.x, clip.y + 11 + j * 22 - u.scroll, 16)
        u.clip(None)
        if u.maxscroll:
            u.box(
                (x + w - 10, clip.top + (clip.h - 25) * u.scroll / u.maxscroll, 3, 25),
                SUB,
                None,
            )
        b((x + 16, bottom - 82, 132, 30), "Optional labs", "tab", 2)
        b(
            (x + 155, bottom - 82, 132, 30),
            "Saved" if [self.idx, self.step] in self.state["pins"] else "Bookmark",
            "pin",
        )
        b((x + 294, bottom - 82, 137, 30), MODES[self.mode], "mode")
        if self.part or self.step:
            b((x + 16, bottom - 44, 109, 33), "Back", "backward")
        u.line(EDGE, (x + 143, bottom - 27), (x + 230, bottom - 27))
        u.line(
            GOLD,
            (x + 143, bottom - 27),
            (x + 143 + 87 * (self.part + 1) / len(self.steps), bottom - 27),
        )
        label = (
            "Continue"
            if self.part < len(self.steps) - 1
            else "Continue  ›"
            if self.step + 1 < len(self.rows)
            else "Finish tour"
        )
        u.button(
            (x + w - 199, bottom - 44, 180, 33),
            label,
            ("academy", "forward", None),
            px=14,
            solid=True,
        )

    def panel(self):
        a = self.a
        u = a.ui
        b = self.button
        w = min(374, u.w * 2 // 5)
        x = u.w - w - 18
        end = u.h - 88
        u.panel = u.box((x, 82, w, end - 82))
        u.actions.append((u.panel, "none"))
        u.label(
            f"{self.step + 1:02} / {len(self.rows)}    " + self.book["title"],
            x + 15,
            105,
            13,
            GOLD,
            True,
            limit=w - 68,
        )
        u.button((x + w - 43, 90, 31, 30), "−", "close")
        u.label(self.ch["name"], x + 15, 140, 22, WHITE, True, limit=w - 30)
        b((x + 14, 161, w - 28, 31), "Return to dialogue", "tab", 0)
        clip = pg.Rect(x + 14, 200, w - 28, end - 254)
        u.clip(clip)
        y = clip.y - u.scroll

        def para(text, c=WHITE):
            nonlocal y
            for line in wrap(text, u.px(w - 38), u.px(15)):
                if clip.top - 22 < y < clip.bottom:
                    u.label(line, x + 18, y + 11, 15, c)
                y += 21
            y += 12

        actions = [
            ("Compare sizes", ("academy", "compare", 0)),
            ("Light travel", "Light"),
            ("Spectrum", "Spectrum"),
            ("Redshift", "Redshift"),
            ("Stellar evolution", "Stars"),
            ("Habitable zone", "Habitability"),
            ("Galaxy encounter", "Merger"),
            ("Expansion", "Expansion"),
            ("Transient replay", "Flash"),
            ("Cosmic history", "Epochs"),
            ("Gravity lens", "lens"),
            ("Atlas details • leave tour", ("academy", "details", 0)),
        ]
        lab = self.book["lab"]
        actions.sort(key=lambda pair: pair[1] != lab)
        for j, (title, key) in enumerate(actions):
            r = pg.Rect(
                x + 15 + j % 2 * (w - 28) // 2, y + j // 2 * 38, (w - 34) // 2, 34
            )
            u.button(
                r,
                title,
                ("academy", "lab", key)
                if isinstance(key, str) and key != "lens"
                else key,
                px=13,
            )
            u.actions[-1] = (r.clip(clip), u.actions[-1][1])
        y += 240
        para(
            "Try changing one variable at a time. The diagrams illustrate principles. Select Atlas details for related destinations.",
            SUB,
        )
        u.clip(None)
        u.maxscroll = max(0, y + u.scroll - clip.bottom)
        u.scroll = min(u.scroll, u.maxscroll)
        if u.maxscroll:
            u.box(
                (x + w - 9, clip.top + (clip.h - 38) * u.scroll / u.maxscroll, 3, 38),
                SUB,
                None,
            )
        b(
            (x + 12, end - 46, w // 2 - 16, 34),
            "Saved" if [self.idx, self.step] in self.state["pins"] else "Bookmark",
            "pin",
        )
        b((x + w // 2 + 2, end - 46, w // 2 - 16, 34), MODES[self.mode], "mode")

    def hud(self):
        a = self.a
        u = a.ui
        w, h = a.view
        if not a.panel_open and not a.cam.flight:
            title, text = self.steps[self.part]
            lines = [
                line
                for para in text.splitlines()
                for line in wrap(para, u.px(w - 70), u.px(14))
            ]
            top = h - 150 - len(lines) * 18
            u.box((16, top, w - 32, h - 97 - top))
            u.label(
                f"{self.ch['name']}    /    {title}    {self.part + 1} of {len(self.steps)}",
                31,
                top + 19,
                16,
                GOLD,
                True,
                limit=w - 62,
            )
            for j, line in enumerate(lines):
                u.label(line, 31, top + 45 + j * 18, 14)
        x = 18
        y = 124
        u.box((x, y, 326, 53))
        for j, t in enumerate(
            [
                "Prev stop",
                "Resume" if self.paused else "Pause",
                "Finish" if self.step == len(self.rows) - 1 else "Next stop",
                "Exit",
            ]
        ):
            self.button(
                (x + 6 + 79 * j, y + 6, 76, 33), t, ["prev", "pause", "next", "exit"][j]
            )
        u.line(EDGE, (x + 8, y + 45), (x + 318, y + 45))
        u.line(
            GOLD,
            (x + 8, y + 45),
            (x + 8 + 310 * (self.step + 1) / len(self.rows), y + 45),
        )
        if not a.cam.flight:
            if a.selected in (
                "Bullet Cluster",
                "Centaurus A",
                "Cygnus A",
                "M87",
            ) or a.atlas[a.selected]["classification"] in (
                "Radio galaxy",
                "Microquasar",
            ):
                options = (
                    ["Show gas and mass", "Blue mass • red gas"]
                    if a.selected == "Bullet Cluster"
                    else [
                        "Optical • switch band",
                        "Radio • schematic",
                        "X-ray • schematic",
                    ]
                )
                u.button((x, y + 59, 200, 32), options[a.cosmos.band], "band")
            if self.idx == 14:
                u.label(
                    "Educational reconstruction"
                    if self.step < 9
                    else "Present day"
                    if self.step == 9
                    else "Possible future",
                    x,
                    y + 77,
                    14,
                    GOLD,
                    True,
                )
        if a.cam.flight:
            u.button((x, y + 58, 112, 31), "Skip flight", "skip")

    def overlay(self):
        a = self.a
        u = a.ui
        b = self.button
        k = a.overlay
        x = (u.w - 794) // 2
        y = (u.h - 520) // 2
        u.box((x, y, 794, 520))
        u.label(
            {
                "academy": "Universe Academy",
                "review": "Tour complete",
                "quiz": "Knowledge check",
                "lab": "Observation lab",
            }[k],
            x + 22,
            y + 33,
            24,
            WHITE,
            True,
        )
        if k == "quiz":
            if self.confirm:
                u.label("Leave this quiz?", x + 48, y + 166, 26, WHITE, True)
                u.label(
                    "Your current answers will be lost. Your tour badge and previous score are safe.",
                    x + 48,
                    y + 218,
                    16,
                    SUB,
                )
                b((x + 48, y + 300, 242, 44), "Keep playing", "stay", on=True)
                b((x + 311, y + 300, 185, 44), "Leave quiz", "leave")
                return
            b((x + 635, y + 17, 133, 34), "Exit quiz", "ask")
        else:
            u.button((x + 739, y + 17, 35, 32), "×", "dismiss")
        if k == "lab":
            self.diagram(x, y)
            return
        if k == "review":
            u.label(self.book["title"], x + 40, y + 138, 26, GOLD, True)
            score = self.state["scores"].get(str(self.idx))
            u.label(
                "Chapter badge earned     •     "
                + (
                    "Optional quiz available"
                    if score is None
                    else f"Last quiz   {score} / 5"
                ),
                x + 40,
                y + 205,
                18,
            )
            b((x + 40, y + 306, 216, 45), "Take quiz", "quiz")
            b((x + 269, y + 306, 216, 45), "Replay", "visit", (self.idx, 0))
            u.button((x + 498, y + 306, 216, 45), "All tours", "Y")
            return
        if k == "quiz":
            row = self.rows[self.q]
            line = row["line"]
            u.label(
                f"{self.q + 1} / 5     " + row["name"], x + 32, y + 92, 18, GOLD, True
            )
            for j, t in enumerate(
                wrap(re.sub(r"\[.*?\]", "________", line), u.px(700), u.px(19))
            ):
                u.label(t, x + 32, y + 139 + j * 27, 19)
            for j in range(3):
                index = (self.q + 2 * (j - self.q % 3)) % 5
                if self.answer is None:
                    b(
                        (x + 32, y + 226 + j * 52, 422, 43),
                        re.search(r"\[(.*?)\]", self.rows[index]["line"])[1],
                        "answer",
                        index,
                    )
            if self.answer is not None:
                u.label(
                    "Correct" if self.answer == self.q else "Review the explanation",
                    x + 32,
                    y + 236,
                    18,
                    GOLD,
                    True,
                )
                for j, t in enumerate(
                    wrap(
                        clean(line)
                        + " "
                        + self.a.atlas[row["target"]]["text"].split(". ")[0].rstrip(".")
                        + ".",
                        u.px(707),
                        u.px(15),
                    )[:6]
                ):
                    u.label(t, x + 32, y + 273 + j * 21)
                b((x + 32, y + 430, 222, 42), "Continue", "continue")
            return
        b((x + 337, y + 17, 135, 32), MODES[self.mode], "mode")
        if sys.platform == "win32":
            b(
                (x + 481, y + 17, 126, 32),
                "Voice on" if self.voice else "Voice off",
                "voice",
                None,
                self.voice,
            )
        u.button((x + 615, y + 17, 115, 32), "Quick tours", "tours", px=13)
        for j, t in enumerate(["All", *LEVELS, "Completed", "Bookmarks", "Glossary"]):
            b((x + 20 + j * 108, y + 67, 104, 33), t, "filter", j, j == self.filter)
        f = self.filter
        total = len(self.state["done"])
        ids = [
            i
            for i in range(len(self.books))
            if not f or min(2, i // 5) + 1 == f or f == 4 and i in self.state["done"]
        ]
        rows = [ids, self.state["pins"], GLOSSARY][max(0, f - 4)]
        count = 3 if f < 5 else 5
        pages = max(1, math.ceil(len(rows) / count))
        self.page = min(self.page, pages - 1)
        if not rows:
            u.label(
                "No saved chapters yet."
                if f == 5
                else "Finish a tour to earn your first badge.",
                x + 27,
                y + 166,
                17,
                SUB,
            )
        for j, item in enumerate(rows[self.page * count : self.page * count + count]):
            if f == 6:
                term, meaning = item
                u.label(term, x + 24, y + 139 + j * 65, 16, GOLD, True)
                for l, t in enumerate(wrap(meaning, u.px(560), u.px(14))):
                    u.label(t, x + 202, y + 135 + j * 65 + l * 19, 14)
            elif f == 5:
                i, s = item
                b(
                    (x + 24, y + 120 + j * 64, 740, 50),
                    self.books[i]["title"]
                    + "    /    "
                    + self.books[i]["chapters"][s]["name"],
                    "visit",
                    (i, s),
                )
            else:
                i = item
                book = self.books[i]
                ch = book["chapters"]
                xx = x + 21 + 253 * j
                u.box((xx, y + 118, 244, 327), (22, 22, 24, 252), EDGE)
                record = gallery.catalog().get(ch[len(ch) // 2]["target"])
                if record:
                    gallery.display(
                        u,
                        record,
                        (xx + 12, y + 129, 220, 165),
                        9,
                    )
                if i in self.state["done"]:
                    u.box((xx + 20, y + 137, 141, 26))
                    u.label(
                        "Badge earned"
                        + (
                            f"  {self.state['scores'][str(i)]}/5"
                            if str(i) in self.state["scores"]
                            else ""
                        ),
                        xx + 29,
                        y + 150,
                        13,
                        GOLD,
                        True,
                    )
                u.label(book["title"], xx + 12, y + 315, 16, WHITE, True, limit=219)
                u.label(
                    LEVELS[min(2, i // 5)]
                    + f"   •   {len(ch)} stops   •   ~{len(ch)} min",
                    xx + 12,
                    y + 341,
                    13,
                    GOLD,
                    limit=219,
                )
                for l, t in enumerate(wrap(book["summary"], u.px(217), u.px(13))):
                    u.label(t, xx + 12, y + 362 + l * 16, 13, SUB)
                s = self.state["resume"].get(str(i), 0)
                b(
                    (xx + 12, y + 400, 152, 34),
                    f"Resume   {s + 1}/{len(ch)}"
                    if s
                    else "Replay"
                    if i in self.state["done"]
                    else "Start tour",
                    "start",
                    i,
                )
                b((xx + 169, y + 400, 63, 34), "First", "visit", (i, 0))
        u.label(
            f"{total} / {len(self.books)} badges   •   {len(self.state['scores'])} quizzes",
            x + 23,
            y + 482,
            15,
        )
        b((x + 449, y + 464, 111, 36), "Previous", "page", (self.page - 1) % pages)
        u.label(f"{self.page + 1} / {pages}", x + 607, y + 482, 15, anchor="center")
        b((x + 654, y + 464, 116, 36), "Next", "page", (self.page + 1) % pages)

    def diagram(self, x, y):
        a = self.a
        u = a.ui
        n = self.val
        lab = self.lab
        t = (pg.time.get_ticks() - self.start) / 1000
        cx = x + 397
        cy = y + 245
        blue = (143, 196, 255)
        red = (245, 125, 91)

        def ring(r, col=SUB):
            u.circle(col, (cx, cy), r, 1)

        if lab == "Epochs":
            entries = (
                [(v[1], v[2]) for v in a.cosmos.options["epochs"]]
                + [(r["name"], clean(r["line"])) for r in self.rows[-2:]]
                if self.idx == 14
                else [(v[1], v[2]) for v in a.cosmos.options["epochs"]]
            )
            title, note = entries[n]
            count = len(entries)
            for i in range(300):
                angle = i * 2.4
                r = 120 * math.sqrt(i / 300)
                u.circle(
                    red if n < 2 else blue if n < 5 else GOLD,
                    (cx + r * math.cos(angle), cy + r * math.sin(angle)),
                    3 if n < 4 else 1 + (i % 4 == 0) * 2,
                )
            note = "Reconstruction   /   " + note
        elif lab == "Merger":
            count = 6
            title = "Galaxy encounter"
            note = "Illustration of tidal stretching. Step from approach to overlap and a possible remnant."
            for s in (-1, 1):
                for j in range(190):
                    r = 73 * math.sqrt(j / 190)
                    ang = j * 2.4 + t * 0.13
                    stretch = n * 0.55 * (j / 190) ** 4 if n < 5 else 0.3
                    u.circle(
                        blue if s < 0 else GOLD,
                        (
                            cx + s * (225 - 45 * n + r * math.cos(ang) + stretch * r),
                            cy + s * (30 - 6 * n + r * math.sin(ang)),
                        ),
                        1.8,
                    )
        elif lab == "Flash":
            count = 5
            title = "Transient event   /   illustrative replay"
            note = "Watch light spread out from a burst. This simplified replay shows an expanding signal, independent of the date of observation."
            ring(10 + 110 * ((t * (n + 1) / 10) % 1), GOLD)
            u.circle(WHITE, (cx, cy), 9)
        elif lab == "Stars":
            count = 4
            mass = [1, 5, 15, 50][n]
            title = (
                f"Initial mass   /   {mass} solar masses"
                if mass > 1
                else "Initial mass   /   1 solar mass"
            )
            note = "Illustrative single-star pathways. Composition, mass loss and companions can change the outcome."
            for j, stage in enumerate(
                [
                    "Hydrogen burning",
                    "Red giant" if n < 2 else "Massive giant",
                    "White dwarf"
                    if n < 2
                    else "Possible neutron star"
                    if n == 2
                    else "Possible black hole",
                ]
            ):
                q = (cx + (j - 1) * 225, cy)
                u.circle([blue, red, WHITE][j], q, [16 + n * 6, 60 + n * 5, 9][j])
                if j == 2 and n == 3:
                    u.circle((0, 0, 0), q, 8)
                u.label(stage, q[0], cy + 109, 14, anchor="center")
        elif lab == "Habitability":
            count = 5
            L = [0.01, 0.25, 1, 4, 10][n]
            d = math.sqrt(L)
            title = f"{L:g} solar luminosities   /   Earth-like flux at {d:.2g} AU"
            note = "The highlighted band shows 0.8 to 1.2 times Earth’s sunlight. This rough climate guide omits atmospheric effects."
            for r in range(round(34 * d), round(42 * d) + 1):
                ring(r, (63, 127, 113))
            ring(38)
            u.circle(GOLD, (cx, cy), 5 + 3 * d)
            u.circle(WHITE, (cx + 38, cy), 4)
        elif lab == "Expansion":
            count = 5
            title = f"Cosmic scale factor   /   {1 + n * 0.5:g}"
            note = "Follow the dots. As space expands, more distant unbound galaxies gain more separation. Bound systems do not stretch this way."
            for i in range(80):
                r = math.sqrt(i) * (4 + n * 2)
                u.circle(
                    blue,
                    (cx + 2 * r * math.cos(i * 2.4), cy + r * math.sin(i * 2.4)),
                    3,
                )
        elif lab == "Light":
            count = 6
            speed = [17, 100, 1000, 30000, 150000, 299792.458][n]
            obj = a.atlas[a.selected]
            d = obj["distance"]
            if obj.get("system") == "Solar System":
                import numpy as np

                a.systems.positions("Solar System")
                if obj.get("local") is not None:
                    d = (
                        float(np.linalg.norm(obj["local"] - a.atlas["Earth"]["local"]))
                        / 63241.077
                    )
            if not isinstance(d, (float, int)) or d <= 0 or d > 1e8:
                d = 1 / 63241.077
            years = d * 299792.458 / speed
            title = f"{distance(d)}   /   {speed:,.0f} km/s   /   " + (
                f"{years:,.3g} years"
                if years > 0.01
                else f"{years * 31557600:,.2f} seconds"
            )
            note = "Travel time at constant speed in static space. Observer-centered and cosmological targets use a 1 AU example. Pulse timing is compressed."
            u.line(SUB, (cx - 273, cy), (cx + 273, cy))
            u.circle(GOLD, (cx - 273, cy), 14)
            u.circle(blue, (cx + 273, cy), 10)
            u.circle(WHITE, (cx - 273 + 546 * ((t / (7 - n)) % 1), cy), 6)
        else:
            count = 5
            if lab == "Spectrum":
                title = ["Radio", "Infrared", "Visible", "Ultraviolet", "X-rays"][n]
                note = (
                    [
                        "Jets and cold gas",
                        "Warm dust",
                        "Starlight",
                        "Hot young stars",
                        "Very hot plasma",
                    ][n]
                    + " can stand out in this band. Colors and wave spacing are schematic."
                )
            else:
                z = [0, 0.5, 1, 3, 10][n]
                title = (
                    f"Redshift z = {z:g}    /    500 nm becomes {500 * (1 + z):g} nm"
                )
                note = "Compare the reference wave above with the stretched wave below. Their wavelength ratio equals one plus redshift."
            for i in range(2):
                period = (
                    42
                    if i == 0
                    else 42 * (1 + z if lab == "Redshift" else 2 ** (2 - n))
                )
                u.lines(
                    blue if i == 0 else red,
                    False,
                    [
                        (
                            cx - 320 + j,
                            cy - 50 + 100 * i + 30 * math.sin(math.tau * j / period),
                        )
                        for j in range(641)
                    ],
                    2,
                )
        u.label(title, cx, y + 83, 20, GOLD, True, "center", 720)
        for i, line in enumerate(wrap(note, u.px(715), u.px(15))):
            u.label(line, x + 36, y + 398 + i * 20, 15)
        for i in range(count):
            self.button(
                (x + 31 + i * 732 // count, y + 455, 732 // count - 5, 39),
                str(i + 1),
                "value",
                i,
                n == i,
            )
