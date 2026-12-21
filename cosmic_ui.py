# SPDX-License-Identifier: GPL-3.0-only
"""Cosmic navigation, guided trips and small, offline learning tools."""

import math
import re

import numpy as np
import pygame as pg

from cosmos import LG, SUN, C, M, R, U, Universe, W, fade
from interface import EDGE, GOLD, SUB, WHITE, distance, wrap
from search import folded

BLUE = (157, 204, 255)
TOOLS = ("universe", "chart", "tours", "compare", "picker", "timeline", "lens")


class Explorer(Universe):
    def handle(self, e):
        a = self.a
        if a.overlay == "picker" and e.type == pg.KEYDOWN:
            if e.key == pg.K_ESCAPE:
                a.overlay = "compare"
            elif e.key == pg.K_BACKSPACE:
                self.filter = self.filter[:-1]
            elif e.key == pg.K_RETURN and len(self.results) > self.page * 10:
                self.action(("pick", self.results[self.page * 10]))
            elif getattr(e, "unicode", "").isprintable():
                self.filter += e.unicode
            self.page = 0
            return True
        if a.overlay in TOOLS and e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE:
            a.overlay = None
            return True
        if (
            a.overlay in ("timeline", "lens")
            and hasattr(self, "slider")
            and e.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEMOTION)
        ):
            pos = a.ui.logical(e.pos)
            if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                self.sliding = self.slider.collidepoint(pos)
            if getattr(self, "sliding", False):
                f = np.clip((pos[0] - self.slider.x) / self.slider.w, 0, 1)
                if a.overlay == "timeline":
                    self.epoch = int(np.argmin(abs(self.stops - f)))
                else:
                    self.align = f
                return True
        if e.type == pg.MOUSEBUTTONUP:
            self.sliding = False
        if self.tour and not a.overlay:
            if e.type == pg.KEYDOWN and e.key in (pg.K_ESCAPE, pg.K_SPACE, pg.K_RETURN):
                self.action(
                    {pg.K_ESCAPE: "endtour", pg.K_SPACE: "pause", pg.K_RETURN: "next"}[
                        e.key
                    ]
                )
                return True
            if (
                e.type == pg.MOUSEWHEEL
                or (e.type == pg.MOUSEBUTTONDOWN and e.button in (2, 3))
                or (e.type == pg.KEYDOWN and e.key not in (pg.K_TAB, pg.K_F11))
            ):
                self.tour = None
                self.paused = False
        return False

    def stop(self):
        self.tour = None
        self.paused = False

    def visit(self, i):
        if i >= len(self.tour[1]):
            self.stop()
            self.a.notice("Tour complete")
            return
        self.step = i
        self.delay = 0
        self.paused = False
        self.a.choose(self.tour[1][i], True)

    def advance(self, dt):
        if self.tour and self.a.selected != self.tour[1][self.step]:
            self.stop()
        if (
            self.tour
            and not self.paused
            and not self.a.overlay
            and not self.a.cam.flight
        ):
            self.delay += dt
            if self.delay >= 9:
                self.visit(self.step + 1)

    def action(self, key):
        a = self.a
        c = a.cam
        cmd, v = key if isinstance(key, tuple) else (key, None)
        if cmd in (
            "result",
            "back",
            "travel",
            "focus",
            "G",
            "H",
            "L",
            "R",
            "B",
            "U",
            "cancel",
        ):
            self.stop()
        if cmd in TOOLS:
            if cmd == "compare" and a.selected:
                self.first = a.selected
                self.second = "Sun" if a.selected != "Sun" else "Earth"
            if cmd == "timeline":
                self.stop()
                a.choose(U, True)
                a.panel_open = False
                self.epoch = 10
            if cmd == "lens":
                self.align = 0.5
            self.sliding = False
            a.overlay = cmd
            a.show = True
        elif cmd == "U":
            a.choose(U, True)
            a.panel_open = False
        elif cmd in ("K", "N", "V", "red"):
            attr = {"K": "web", "N": "names", "V": "voids", "red": "red"}[cmd]
            setattr(self, attr, not getattr(self, attr))
        elif cmd == "skip":
            if c.flight:
                c.flight[0] = c.flight[1]
                a.tick(0)
        elif cmd == "upscale":
            self.stop()
            for threshold, target in [
                (0.03, "Solar System"),
                (90000, "Milky Way"),
                (1.8 * M, LG),
                (16 * M, "Virgo Cluster"),
                (550 * M, "Laniakea Supercluster"),
                (1.8e9, "Sloan Great Wall"),
                (65e9, W),
                (1e12, U),
            ]:
                if target == W and c.dist >= 65e9 and a.selected == W:
                    a.choose(U, True)
                    break
                if c.dist < threshold and target != a.selected:
                    a.choose(target, True)
                    break
            else:
                a.overlay = "chart"
        elif cmd == "B" and (
            np.linalg.norm(c.pos) > 4 * M
            or c.dist > 8 * M
            or a.atlas.get(a.selected, {}).get("cosmic")
        ):
            holes = [
                o
                for o in a.atlas.values()
                if o.get("bh")
                or o["name"] in ("M31*", "Sagittarius A*", "Phoenix A black hole")
            ]
            a.choose(
                min(holes, key=lambda o: np.linalg.norm(o["xyz"] - c.pos))["name"], True
            )
        elif cmd == "G" and a.atlas.get(a.selected, {}).get("cosmic"):
            obj = a.atlas[a.selected]
            if obj["category"] == "Black holes":
                obj = a.atlas[obj["parent"]]
            a.choose(
                obj["name"] if obj["category"] == "Galaxies" else "Milky Way", True
            )
        elif cmd == "tour":
            self.tour = self.options["tours"][v]
            self.visit(0)
        elif cmd == "endtour":
            self.stop()
            c.cancel()
            a.tracking = None
        elif cmd == "pause":
            self.paused = not self.paused
        elif cmd == "next":
            self.visit(self.step + 1)
        elif cmd == "band":
            self.band = (self.band + 1) % (2 if a.selected == "Bullet Cluster" else 3)
        elif cmd == "measure":
            self.action("compare")
            self.action(("change", 1))
        elif cmd == "preset":
            a.overlay = "compare"
            self.action(("pair", 2))
        elif cmd == "pair":
            self.first, self.second = self.options["pairs"][v]
            self.anim = pg.time.get_ticks()
        elif cmd == "change":
            self.filter = ""
            self.page = 0
            self.pick = v
            self.results = []
            self.pages = 1
            a.overlay = "picker"
        elif cmd == "pick":
            if self.pick:
                self.second = v
            else:
                self.first = v
            self.anim = pg.time.get_ticks()
            a.overlay = "compare"
        elif cmd == "log":
            self.log = not self.log
            self.anim = pg.time.get_ticks()
        elif cmd == "turnpage":
            self.page = (self.page + v) % self.pages
        elif cmd == "slice":
            self.chart = v
            self.selection = None
            self.pinned = []
        elif cmd == "axis":
            self.axis = 1 - getattr(self, "axis", 0)
        elif cmd == "chartpoint":
            self.selection = v[0][1]
            self.pinned = v
        elif cmd == "era":
            self.epoch = v
        else:
            return False
        return True

    def hud(self):
        a = self.a
        u = a.ui
        c = a.cam
        w, h = a.view
        o = a.atlas.get(a.selected, {})
        x = 19 if a.selected or a.active != "G" else 185
        y = 112 if a.selected else 80
        u.button((x, y, 113, 29), "Universe   U", "universe", px=13)
        if self.tour:
            u.box((18, 148, min(380, w - 36), 74))
            u.label(
                f"{self.step + 1}/{len(self.tour[1])}   {self.tour[0]}",
                30,
                165,
                14,
                GOLD,
                True,
                limit=w - 75,
            )
            for i, (title, key) in enumerate(
                [
                    ("Resume" if self.paused else "Pause", "pause"),
                    ("Next", "next"),
                    ("End tour", "endtour"),
                ]
            ):
                u.button((28 + i * 106, 181, 99, 30), title, key, px=13)
        elif o.get("cosmic") or c.dist > 2 * M:
            u.button((x + 120, y, 129, 29), "Next scale  +", "upscale", px=13)
            if o.get("category") in ("Galaxy clusters", "Lenses"):
                u.button((x + 256, y, 92, 29), "Lensing", "lens", px=13)
            if o.get("classification") in (
                "Radio galaxy",
                "Microquasar",
            ) or a.selected in ("Bullet Cluster", "M87", "Centaurus A", "Cygnus A"):
                u.button(
                    (x, y + 34, 208, 28),
                    ["Optical • switch band", "Radio • schematic", "X-ray • schematic"][
                        self.band
                    ]
                    if a.selected != "Bullet Cluster"
                    else [
                        "Gas & mass overlay",
                        "Blue mass • red gas",
                        "Blue mass • red gas",
                    ][self.band],
                    "band",
                    px=13,
                )
            note = (
                "Illustrative web  /  catalog markers"
                if c.dist > 4 * M
                else "Illustration  /  sizes exaggerated"
            )
            if self.red:
                note = "Red tint  /  illustrative distance"
            if a.selected == C:
                note = "WMAP  /  sampled microwave sky"
            if not c.flight:
                u.label(note, w // 2, h - 87, 13, SUB, False, "center", w - 45)
        if c.flight and c.flight[1] >= 1:
            u.button((w // 2 - 45, h - 189, 90, 28), "Skip  ›", "skip", px=13)

    def overlay(self):
        a = self.a
        u = a.ui
        k = a.overlay
        x = (u.w - 770) // 2
        y = (u.h - 508) // 2
        if k == "timeline":
            self.timeline()
            return
        titles = dict(
            universe="Universe explorer",
            chart="Cosmic map",
            tours="Guided tours",
            compare="Scale & separation",
            picker="Choose an object",
            lens="Gravitational lens",
        )
        u.box((x, y, 770, 508))
        u.label(titles[k], x + 24, y + 34, 24, WHITE, True)
        u.button((x + 712, y + 17, 36, 34), "×", "dismiss", px=20)
        if k != "universe":
            u.button((x + 566, y + 17, 137, 34), "Universe tools", "universe", px=14)
        if k == "universe":
            u.label(
                "Explore the sky at larger scales. The web between catalog markers is illustrative.",
                x + 24,
                y + 72,
                15,
                SUB,
            )
            for i, (title, key) in enumerate(
                [
                    ("Observable universe   U", "U"),
                    ("Cosmic map", "chart"),
                    ("Zoom out to next scale", "upscale"),
                    ("Guided tours", "tours"),
                    ("Cosmic timeline", "timeline"),
                    ("Compare & measure", "compare"),
                    ("Black hole sizes", ("preset", 0)),
                    ("Gravitational lens", "lens"),
                    ("Microwave sky", ("result", C)),
                ]
            ):
                u.button(
                    (x + 24 + i % 3 * 243, y + 102 + i // 3 * 62, 232, 52),
                    title,
                    key,
                    px=15,
                )
            u.label("DISPLAY", x + 24, y + 311, 14, GOLD, True)
            for i, (title, key, on) in enumerate(
                [
                    ("Cosmic web   K", "K", self.web),
                    ("Void outlines   V", "V", self.voids),
                    ("Names   N", "N", self.names),
                    ("Distance tint", "red", self.red),
                ]
            ):
                u.button((x + 24 + i * 181, y + 334, 173, 37), title, key, on, px=14)
            u.label(
                "Distances use a flat expanding model. Travel is a scale animation, not a possible flight.",
                x + 24,
                y + 404,
                15,
                SUB,
            )
            u.label(
                "Use the library for individual targets. Proposed structures have approximate outlines.",
                x + 24,
                y + 436,
                15,
                SUB,
            )
            u.label(
                "Local Group   L      •      Home   H      •      Nearest major black hole   B",
                x + 24,
                y + 475,
                14,
                BLUE,
            )
        elif k == "tours":
            for i, (title, steps) in enumerate(self.options["tours"]):
                u.button(
                    (x + 25, y + 81 + i * 77, 716, 60),
                    f"{i + 1:02d}     {title}     /     {len(steps)} stops",
                    ("tour", i),
                )
            u.label(
                "Space pauses   •   Enter advances   •   Esc exits   •   Read each stop in the side panel",
                x + 24,
                y + 477,
                14,
                SUB,
            )
        elif k == "chart":
            self.mapview(x, y)
        elif k == "compare":
            self.compare(x, y)
        elif k == "picker":
            self.picker(x, y)
        elif k == "lens":
            self.lens(x, y)

    def mapview(self, x, y):
        u = self.a.ui
        for i, t in enumerate(["Nearby", "Clusters", "Superclusters", "Horizon"]):
            u.button(
                (x + 24 + i * 132, y + 65, 124, 32),
                t,
                ("slice", i),
                self.chart == i,
                px=14,
            )
        axis = getattr(self, "axis", 0)
        u.button(
            (x + 555, y + 65, 188, 32),
            "Projection   XZ" if axis else "Projection   XY",
            "axis",
        )
        scale = [100 * M, 1500 * M, 8e9, R][self.chart]
        mid = np.array([x + 236, y + 294])
        for i in range(1, 5):
            u.circle((65, 72, 88), mid, i * 44, 1)
        for j in range(12):
            u.aaline(
                (51, 55, 72),
                mid,
                mid + 176 * np.array([math.sin(j * 0.524), math.cos(j * 0.524)]),
            )
        hits = []
        dots = []
        for o in self.rows + [
            self.a.atlas["Milky Way"],
            self.a.atlas["Andromeda Galaxy"],
        ]:
            n = o["name"]
            d = o["xyz"] - SUN
            if n in (C, U, W) or np.linalg.norm(d) > scale:
                continue
            q = mid + d[[0, axis + 1]] * [176, -176] / scale
            dots.append((q, n))
            if math.dist(q, u.mouse) < 9:
                hits.append((math.dist(q, u.mouse), n))
        hits.sort()
        selected = hits[0][1] if hits else self.selection
        for q, n in dots:
            u.circle(GOLD if n == selected else BLUE, q, 5 if n == selected else 2.5)
            if n == selected:
                u.circle(WHITE, q, 9, 1)
        if hits:
            u.actions.append(
                (
                    pg.Rect(*u.mouse, 1, 1).inflate(14, 14),
                    ("chartpoint", tuple(hits[:4])),
                )
            )
        u.label("Radius   " + distance(scale), x + 457, y + 143, 18, WHITE, True)
        u.label("Sun-centered projection", x + 457, y + 173, 14, SUB)
        u.label("Hover or pin a point", x + 457, y + 212, 15, GOLD)
        for i, (_, name) in enumerate(
            hits[:4]
            if hits
            else getattr(self, "pinned", [])
            or [
                (
                    0,
                    self.selection
                    or [LG, "Virgo Cluster", "Sloan Great Wall", "GN-z11"][self.chart],
                )
            ]
        ):
            u.button(
                (x + 455, y + 237 + i * 43, 286, 36), name, ("result", name), px=14
            )
        u.button((x + 455, y + 424, 286, 37), "Browse all objects", "I")
        u.label(
            "Projection merges depth. Use search to separate overlapping sources.",
            x + 25,
            y + 486,
            13,
            SUB,
        )

    def picker(self, x, y):
        a = self.a
        u = a.ui
        u.label(
            "Type to filter   /   " + self.filter + "|",
            x + 24,
            y + 81,
            18,
            BLUE,
            limit=700,
        )
        query = folded(self.filter)
        self.results = sorted(
            n for n, m in a.search.index.items() if any(query in v for v, _ in m)
        )
        self.pages = max(1, math.ceil(len(self.results) / 10))
        self.page = min(self.pages - 1, self.page)
        for j, n in enumerate(self.results[10 * self.page : 10 * self.page + 10]):
            u.button(
                (x + 25 + (j % 2) * 361, y + 120 + 62 * (j // 2), 352, 49),
                n,
                ("pick", n),
            )
        if not self.results:
            u.label("No match. Press Backspace to edit.", x + 25, y + 155, 15)
        u.button((x + 26, y + 449, 124, 34), "Previous", ("turnpage", -1))
        u.label(
            f"{self.page + 1} / {self.pages}", x + 385, y + 467, 15, anchor="center"
        )
        u.button((x + 617, y + 449, 124, 34), "Next", ("turnpage", 1))

    def size(self, n):
        o = self.a.atlas[n]
        if n in self.options["sizes"]:
            return self.options["sizes"][n]
        if o.get("diam"):
            return o["diam"], o["size"]
        if o.get("radius"):
            return o["radius"] * 2, o["size"]
        if o.get("span"):
            return o["span"], o["size"]
        m = re.match(r"([0-9.,]+) solar radi", o["size"])
        if m:
            return float(m[1].replace(",", "")) * 1.47071e-7, o["size"]
        return 0, "Unknown extent"

    def compare(self, x, y):
        a = self.a
        u = a.ui
        names = [self.first, self.second]
        sizes = [self.size(n)[0] for n in names]
        big = max(sizes)
        for i, n in enumerate(names):
            o = a.atlas[n]
            cx = x + 202 + i * 365
            u.button((cx - 170, y + 67, 340, 34), n + "   + ", ("change", i))
            if sizes[i]:
                ratio = sizes[i] / big
                f = 1 / (1 - 0.4 * math.log10(ratio)) if self.log else ratio
                radius = (
                    64
                    * f
                    * fade((pg.time.get_ticks() - getattr(self, "anim", -1000)) / 350)
                )
                if radius * u.scale >= 1:
                    u.circle([BLUE, GOLD][i], (cx, y + 178), radius)
                    if o.get("bh") or n == "Sagittarius A*":
                        u.circle((3, 3, 5), (cx, y + 178), radius * 0.9)
                elif not self.log:
                    u.label("Below one pixel", cx, y + 175, 14, SUB, anchor="center")
                u.label(distance(sizes[i]), cx, y + 262, 16, WHITE, True, "center")
            u.label(self.size(n)[1], cx, y + 286, 14, SUB, False, "center", 320)
            if o.get("range"):
                u.label(
                    o["facts"]["Mass interval"], cx, y + 306, 13, GOLD, False, "center"
                )
            if "radius" in o:
                a.systems.positions(o["system"])
        p, q = [a.atlas[n] for n in names]
        sep = np.linalg.norm(p["xyz"] - q["xyz"])
        if (
            p.get("local") is not None
            and q.get("local") is not None
            and p.get("system") == q.get("system")
        ):
            sep = np.linalg.norm(p["local"] - q["local"]) / 63241.077
        factor = f"{big / min(sizes):,.4g} ×" if min(sizes) > 0 else "Unavailable"
        u.label("Diameter ratio   " + factor, x + 24, y + 340, 16, WHITE, True)
        u.button(
            (x + 531, y + 323, 214, 34),
            "Log scale" if self.log else "True relative scale",
            "log",
            self.log,
        )
        pc = sep / 3.26156
        unit, divisor = (
            ("Gpc", 1e9)
            if pc > 1e9
            else ("Mpc", 1e6)
            if pc > 1e6
            else ("kpc", 1e3)
            if pc > 1e3
            else ("pc", 1)
        )
        label = (
            (distance(float(sep)) + f"   /   {pc / divisor:.4g} {unit}")
            if sep
            else "Coincident"
        )
        if any(item.get("distance") == "Illustrative anchor" for item in (p, q)):
            label = "Unavailable • illustrative placement"
        u.label("Model center separation   " + label, x + 24, y + 374, 15, BLUE)
        u.label(
            "Sizes are approximate. Locations of orbiting bodies use the current simulation time.",
            x + 24,
            y + 400,
            14,
            SUB,
        )
        for i, (left, right) in enumerate(self.options["pairs"]):
            u.button(
                (x + 22 + i % 6 * 121, y + 424 + i // 6 * 35, 115, 31),
                right if i != 3 else "Solar system",
                ("pair", i),
                px=12,
            )

    def timeline(self):
        a = self.a
        u = a.ui
        w, h = u.w, u.h
        u.box((25, h - 174, w - 50, 158))
        u.button((w - 145, h - 164, 104, 30), "Exit", "dismiss", px=13)
        years, title, text = self.options["epochs"][self.epoch]
        stamp = (
            f"{years / 1e9:.3g} Gyr"
            if years >= 1e9
            else f"{years / 1e6:.3g} Myr"
            if years >= 1e6
            else f"{years:,} years"
            if years > 1
            else "3 minutes"
            if self.epoch
            else "1 second"
        )
        u.label(f"{title}   /   {stamp}", 45, h - 146, 19, GOLD, True)
        u.label(text, 45, h - 114, 14, WHITE, limit=w - 90)
        self.slider = pg.Rect(55, h - 99, w - 110, 37)
        u.line(EDGE, (55, h - 80), (w - 55, h - 80))
        for i in range(11):
            u.circle(
                GOLD if i == self.epoch else SUB,
                (55 + self.stops[i] * self.slider.w, h - 80),
                7 if i == self.epoch else 4,
            )
        u.label(
            "Educational reconstruction   /   compressed log time   •   click or drag to step through epochs",
            45,
            h - 44,
            14,
            SUB,
            limit=w - 90,
        )

    def lens(self, x, y):
        u = self.a.ui
        p = np.array([x + 230, y + 256])
        a = (self.align - 0.5) * 2
        u.circle((120, 95, 57), p, 57)
        u.circle(GOLD, p, 25)
        for i in range(100):
            angle = i * math.tau / 100
            for sign in [-1, 1]:
                if abs(a) < 0.025 and sign < 0:
                    continue
                r = (math.sqrt(a * a + 4) + a * sign) * 58
                if abs(math.sin(angle) * a) > 0.13 or (
                    abs(a) > 0.025 and math.cos(angle) * sign * a < 0
                ):
                    continue
                u.circle(BLUE, p + r * np.array([math.cos(angle), math.sin(angle)]), 5)
        u.label("Change the alignment", x + 455, y + 135, 19, GOLD, True)
        for i, t in enumerate(
            wrap(
                "A foreground mass bends light from a more distant source. Near alignment, the images stretch into a blue ring. Move the slider away from the center to split the ring into arcs. This simplified lens illustrates the effect, not a measured mass map.",
                u.px(265),
                u.px(16),
            )
        ):
            u.label(t, x + 455, y + 176 + i * 23, 16)
        self.slider = pg.Rect(x + 50, y + 424, 650, 45)
        u.line(SUB, (x + 50, y + 446), (x + 700, y + 446))
        u.circle(BLUE, (x + 50 + self.align * 650, y + 446), 10)
        u.label("Source offset", x + 50, y + 480, 14, SUB)
