# SPDX-License-Identifier: GPL-3.0-only
import numpy as np
import pygame as pg

from camera import angles
from galaxy import spiral
from interface import BASE, DARK, EDGE, GOLD, SUB, WHITE, distance
from local_group import M31, MW
from objects import CATEGORIES, CLU, NEB, STAR


def settings_panel(a):
    u = a.ui
    x, y = (u.w - 460) // 2, max(8, (u.h - 548) // 2)
    u.box((x, y, 460, 548), DARK, EDGE)
    u.label("Settings", x + 22, y + 32, 22, WHITE, True)
    u.button((x + 406, y + 16, 34, 32), "×", "dismiss", px=20)
    for i, key in enumerate(["Low", "Medium", "High"]):
        u.button(
            (x + 20 + 141 * i, y + 64, 136, 36),
            key,
            ("level", i),
            a.prefs["level"] == i,
        )
    u.label(
        ["15,000 stars", "40,000 stars", "80,000 stars"][a.prefs["level"]],
        x + 22,
        y + 123,
        14,
        WHITE,
    )
    renderer = a.ctx.info["GL_RENDERER"].split("/")[0]
    u.label(renderer, x + 438, y + 123, 14, SUB, False, "midright", 288)
    u.label("Mouse sensitivity", x + 22, y + 158, 16)
    u.button((x + 294, y + 142, 37, 32), "−", ("sens", -0.25))
    u.label(
        f"{a.prefs['sensitivity']:.2f}×", x + 367, y + 157, 15, WHITE, True, "center"
    )
    u.button((x + 404, y + 142, 36, 32), "+", ("sens", 0.25))
    vol = a.prefs["music"]
    u.label("Music volume", x + 22, y + 205, 16)
    u.label(
        a.music_title if a.audio_ok else "Audio unavailable",
        x + 22,
        y + 226,
        13,
        SUB,
    )
    u.button(
        (x + 186, y + 194, 86, 32),
        "Mute" if vol else "Play",
        ("music", 0 if vol else a.previous_volume),
    )
    u.button((x + 294, y + 194, 37, 32), "−", ("music", vol - 5))
    u.label(f"{vol}%", x + 367, y + 210, 15, WHITE, True, "center")
    u.button((x + 404, y + 194, 36, 32), "+", ("music", vol + 5))
    for i, key in enumerate(k for k, v in a.prefs.items() if type(v) == bool):
        yy = y + 258 + i * 29
        u.label(key, x + 22, yy, 15)
        r = u.box((x + 395, yy - 10, 41, 21), WHITE if a.prefs[key] else BASE, EDGE)
        u.circle(
            DARK if a.prefs[key] else SUB,
            (r.x + (30 if a.prefs[key] else 11), yy),
            7,
        )
        u.actions.append((pg.Rect(x + 15, yy - 14, 430, 28), ("toggle", key)))


def menu(a):
    u = a.ui
    x, y = (u.w - 562) // 2, max(4, (u.h - 526) // 2)
    u.box((x, y, 562, 526), DARK, EDGE)
    u.icon(x + 42, y + 40, "logo")
    u.label("Universe Simulator", x + 80, y + 38, 24, WHITE, True)
    u.button((x + 24, y + 78, 245, 39), "Resume", "dismiss", solid=True)
    u.button((x + 280, y + 78, 258, 39), "Settings", "settings")
    rows = [
        ("W A S D   /   Q E", "Fly horizontally   /   rise and descend"),
        ("Right drag   /   Middle drag", "Rotate   /   pan"),
        ("Wheel   /   Shift", "Zoom   /   fly faster"),
        ("Click   /   Double-click", "Select   /   travel"),
        ("F   /   R", "Focus   /   reset"),
        ("G   H   B", "Galaxy, Sun, black hole"),
        ("C   /   M", "Constellations   /   galactic map"),
        ("Slash   /   Tab", "Search   /   toggle interface"),
        ("F11   /   I", "Fullscreen   /   object library"),
    ]
    for i, (k, v) in enumerate(rows):
        u.label(k, x + 27, y + 144 + i * 29, 15, WHITE, True)
        u.label(v, x + 254, y + 144 + i * 29, 15, WHITE)
    u.line(EDGE, (x + 24, y + 393), (x + 538, y + 393))
    vol = a.prefs["music"]
    u.label(
        "Ambient music" if a.audio_ok else "Music unavailable",
        x + 27,
        y + 423,
        15,
        WHITE,
        True,
    )
    u.button(
        (x + 205, y + 407, 96, 32),
        "Mute" if vol else "Play",
        ("music", 0 if vol else a.previous_volume),
    )
    u.button((x + 327, y + 407, 40, 32), "−", ("music", vol - 5))
    u.label(f"{vol}%", x + 420, y + 423, 15, WHITE, True, "center")
    u.button((x + 498, y + 407, 40, 32), "+", ("music", vol + 5))
    u.button((x + 24, y + 457, 245, 42), "Reset view", "R")
    u.button((x + 280, y + 457, 258, 42), "Exit simulator", "quit")


def library(a):
    u = a.ui
    w = min(804, u.w - 48)
    x, y = (u.w - w) // 2, (u.h - 502) // 2
    u.box((x, y, w, 502), DARK, EDGE)
    u.label("Object library", x + 24, y + 35, 24, WHITE, True)
    u.label(f"{len(a.atlas)} objects   /   Browse by type", x + 24, y + 68, 15, SUB)
    u.button((x + w - 60, y + 18, 36, 36), "×", "dismiss", px=20)
    step = (w - 36) // 3
    for i, cat in enumerate(CATEGORIES):
        left = x + 23 + i % 3 * step
        top = y + 97 + i // 3 * 39
        r = pg.Rect(left, top, step - 10, 34)
        u.box(r, BASE if not r.collidepoint(u.mouse) else (55, 55, 55), EDGE)
        u.label(cat, left + 14, top + 17, 16, WHITE, True, limit=step - 72)
        count = sum(cat in (o["category"], o.get("group")) for o in a.atlas.values())
        u.label(str(count), r.right - 15, top + 17, 15, SUB, True, "midright")
        u.actions.append((r, ("browse", cat)))
    u.button((x + 23, y + 450, step - 10, 34), "All objects", "search")
    u.button((x + 23 + step, y + 450, step - 10, 34), "Favorites", "favorites")
    u.button(
        (x + 23 + 2 * step, y + 450, step - 10, 34), "Recent", ("browse", "Recent")
    )


class Map:
    def __init__(self):
        self.andromeda = False
        self.points = {}
        self.clear()
        t = np.linspace(0, 2 * np.pi, 330)
        self.rings = [
            np.column_stack((r * np.cos(t), r * np.sin(t)))
            for r in (15500, 48500, 64000, 76000, 32600)
        ]
        self.paths = [spiral(i, np.linspace(0, 1, 330))[:, :2] for i in range(5)]

    def clear(self):
        self.choices = []
        self.page = 0

    def nearby(self, pos):
        # Use the same logical-pixel distance for hover and clicks at any DPI.
        hits = []
        for name, (q, _) in self.points.items():
            dx, dy = q - pos
            d = dx * dx + dy * dy
            if d <= 12**2:
                hits.append((d, name))
        return [name for _, name in sorted(hits)]

    def pick(self, a, pos):
        names = self.nearby(pos)
        if len(names) > 1:
            self.choices = names
            self.page = 0
        elif names:
            self.clear()
            a.action(("result", names[0]))
        elif self.choices:
            self.clear()
        else:
            delta = pos - self.origin
            if np.linalg.norm(delta) <= self.radius:
                a.action(("point", tuple(delta / self.signs)))

    def picker(self, a, x, y, h):
        u = a.ui
        self.rows = (h - 172) // 43
        self.pages = (len(self.choices) + self.rows - 1) // self.rows
        self.page = min(self.page, self.pages - 1)
        start = self.page * self.rows
        u.label(f"{len(self.choices)} nearby objects", x, y + 85, 16, WHITE, True)
        u.button((x + 161, y + 70, 34, 30), "×", ("map-clear", None), px=18)
        active = self.choices[start]
        for i, name in enumerate(self.choices[start : start + self.rows]):
            rect = pg.Rect(x, y + 112 + i * 43, 199, 39)
            hover = rect.collidepoint(u.mouse)
            if hover:
                active = name
            u.box(rect, (57, 57, 57) if hover else BASE, WHITE if hover else EDGE)
            u.circle(self.points[name][1], (x + 12, rect.centery), 4)
            u.label(name, x + 24, rect.centery, 14, WHITE, True, limit=168)
            u.actions.append((rect, ("result", name)))
        if self.pages > 1:
            u.button((x, y + h - 53, 54, 32), "Prev", ("map-page", -1), px=14)
            u.label(
                f"{self.page + 1} / {self.pages}",
                x + 99,
                y + h - 37,
                14,
                SUB,
                True,
                "center",
            )
            u.button((x + 144, y + h - 53, 54, 32), "Next", ("map-page", 1), px=14)
        return active

    def highlight(self, a, name, count, left, right, top):
        u = a.ui
        q, col = self.points[name]
        u.circle(DARK, q, 9)
        u.circle(col, q, 6)
        u.circle(WHITE, q, 11, 2)
        x = max(left, min(right - 232, q[0] + 17))
        y = q[1] - 65 if q[1] > top + 70 else q[1] + 16
        u.box((x, y, 232, 53), (15, 15, 15, 249), EDGE)
        u.label(name, x + 12, y + 16, 15, WHITE, True, limit=208)
        hint = (
            f"Click to choose from {count} objects"
            if count > 1
            else a.atlas[name]["classification"]
        )
        u.label(hint, x + 12, y + 36, 13, SUB, limit=208)

    def fly(self, a, v):
        if self.andromeda:
            target = a.group.center + np.array([*v, 0]) @ a.group.frame
            yaw, pitch = angles(a.group.frame[2])
            a.cam.go(target, 11500, yaw, pitch, duration=None)
        else:
            a.cam.go([*v, 0], 8200, 0.08, 0.72, duration=None)

    def draw_chart(self, a, center, radius, scale, spacing, signs, local):
        u, m = a.ui, self.andromeda
        for i in range(1, 6):
            u.circle((72, 72, 72), center, int(scale * i * spacing), 1)
        for i in range(12):
            angle = i * np.pi / 6
            end = center + radius * np.array([np.cos(angle), np.sin(angle)])
            u.aaline((58, 58, 58), center, end)
        for i, path in enumerate(self.rings if m else self.paths):
            pts = center + path * signs
            u.lines((49, 49, 49), False, pts.tolist(), 6)
            u.aalines(WHITE if i == 4 else (184, 184, 184), False, pts.tolist())
        for i in [2, 4]:
            u.label(
                f"{i * spacing // 1000}k ly",
                center[0] + 6,
                center[1] - scale * i * spacing,
                13,
                SUB,
            )
        self.points.clear()
        special_names = ("M31*", "NGC 206") if m else ("Sun", "Sagittarius A*")
        for n, o in sorted(a.atlas.items(), key=lambda pair: pair[0] in special_names):
            if m and not o.get("m31") and n not in special_names:
                continue
            if (
                o["category"] not in ((CLU, NEB, STAR, "History") if m else (CLU, NEB))
                and n not in special_names
            ):
                continue
            q = center + local(o["xyz"])[:2] * signs
            if np.linalg.norm(q - center) > radius:
                continue
            special = n in special_names
            col = (
                GOLD if special else (232, 147, 211) if o["category"] != CLU else WHITE
            )
            u.circle(col, q, 6 if special else 3)
            if special:
                u.label(
                    "Center" if n in ("Sagittarius A*", "M31*") else n,
                    q[0] - 69 if n == "NGC 206" else q[0] + 5,
                    q[1] + 17,
                    14,
                    GOLD,
                    True,
                )
            self.points[n] = (q, col)

    def draw(self, a):
        m = self.andromeda

        def local(xyz):
            return a.group.frame @ (xyz - a.group.center) if m else xyz

        galaxy = M31 if m else MW
        u = a.ui
        width = min(1050, u.w - 50)
        h = min(u.h - 50, 800)
        x, y = (u.w - width) // 2, (u.h - h) // 2
        u.box((x, y, width, h), DARK, EDGE)
        u.label("Galactic map", x + 26, y + 38, 23, WHITE, True)
        u.button((x + width - 56, y + 19, 36, 36), "×", "dismiss", px=20)
        u.button((x + 212, y + 19, 128, 36), "Milky Way", ("map-galaxy", False), not m)
        u.button((x + 348, y + 19, 136, 36), "Andromeda", ("map-galaxy", True), m)
        u.button((x + 492, y + 19, 121, 36), "Cosmic map", "chart", px=14)
        p = x + width - 228
        center = np.array([(x + p) // 2, y + h // 2 + 18])
        radius = min((p - x) // 2 - 25, h // 2 - 66)
        scale = radius / (106000 if m else 54000)
        spacing = 20000 if m else 10000
        signs = np.array([scale, -scale])
        ring = pg.Rect(0, 0, radius * 2, radius * 2)
        ring.center = center
        self.origin, self.signs, self.radius = center, signs, radius
        u.actions.append((ring, "map-click"))
        # Only the camera, hover and picker change between map frames.
        key = (m, u.s.get_size(), u.scale)
        area = u.rect((x + 8, y + 60, p - x - 9, h - 70))
        if getattr(self, "map_key", None) != key:
            self.draw_chart(a, center, radius, scale, spacing, signs, local)
            self.chart = pg.surfarray.array2d(u.s.subsurface(area))
            self.map_key = key
        else:
            pg.surfarray.pixels2d(u.s.subsurface(area))[:] = self.chart
        camera = local(a.cam.eye)
        eye = camera[:2] * signs
        off = np.linalg.norm(eye) > radius
        q = center + eye * min(1, radius / max(1, np.linalg.norm(eye)))
        u.circle(WHITE, q, 8, 2)
        u.circle(WHITE, q, 2)
        hits = self.nearby(u.mouse)
        active = self.picker(a, p, y, h) if self.choices else None
        if hits or active:
            self.highlight(
                a, hits[0] if hits else active, len(hits), x + 12, p - 12, y + 64
            )
        if self.choices:
            return
        u.label(
            "Camera" if not off else "Camera beyond rim", p, y + 95, 16, WHITE, True
        )
        u.label(
            "Height   " + distance(abs(camera[2]))
            if abs(camera[2]) > 1e-9
            else "Height   0 ly",
            p,
            y + 121,
            14,
            SUB,
        )
        u.label(f"Ring spacing   {spacing:,} ly", p, y + 155, 14, SUB)
        for i, (s, col) in enumerate(
            [
                ("NGC 206 and center" if m else "Sun and center", GOLD),
                ("Stars and events" if m else "Nebulae", (232, 147, 211)),
                ("Star clusters", WHITE),
                ("Camera", WHITE),
            ]
        ):
            point = (p + 5, y + 194 + i * 29)
            if s == "Camera":
                u.circle(col, point, 7, 2)
                u.circle(col, point, 2)
            else:
                u.circle(col, point, 4)
            u.label(s, p + 19, y + 194 + i * 29, 15, col)
        u.label(
            "Click to see nearby objects"
            if len(hits) > 1
            else "Select a point to travel.",
            p,
            y + 315,
            15,
            WHITE,
            limit=201,
        )
        u.button((p, y + h - 184, 197, 36), "View Local Group", "L")
        u.button(
            (p, y + h - 142, 197, 36),
            "View Andromeda" if m else "View Milky Way",
            ("result", galaxy),
        )
        if m:
            u.button(
                (p, y + h - 99, 197, 36),
                "Star-forming ring",
                ("result", "M31 star-forming ring"),
            )
        else:
            u.button((p, y + h - 99, 197, 36), "Satellite overview", "satellites")
        u.button((p, y + h - 56, 197, 36), "Return to Sun", "H")


def overlay(a):
    u = a.ui
    top = 70 if a.overlay == "search" else 0
    if a.overlay == "timeline":
        u.s.fill((0, 0, 0, 0))
        u.actions.clear()
    else:
        u.s.fill((3, 3, 3, 160), u.rect((0, top, u.w, u.h - top)))
    u.actions.append(
        (pg.Rect(0, 0, u.w, u.h), "none" if a.overlay == "quiz" else "dismiss")
    )
    if a.overlay in ("academy", "quiz", "review", "lab"):
        a.academy.overlay()
        return
    if a.overlay in (
        "universe",
        "chart",
        "tours",
        "compare",
        "picker",
        "timeline",
        "lens",
    ):
        a.cosmos.overlay()
        return
    if a.overlay == "photo":
        from gallery import viewer

        viewer(a)
        return
    if a.overlay == "library":
        library(a)
    if a.overlay == "controls":
        from navigation import controls

        controls(a)
    if a.overlay == "search":
        a.search.draw(a)
    else:
        if a.overlay == "settings":
            settings_panel(a)
        if a.overlay == "menu":
            menu(a)
        if a.overlay == "map":
            a.map.draw(a)


def grid(a):
    r = a.cam.dist
    step = 10 ** np.floor(np.log10(r * 0.25))
    center = np.round(a.cam.pos[:2] / step) * step
    paths = []
    for i in range(-11, 12):
        vals = np.linspace(-11, 11, 33) * step
        fixed = np.full_like(vals, i * step)
        for x, y in [(fixed, vals), (vals, fixed)]:
            paths.append(
                np.column_stack((x + center[0], y + center[1], np.zeros_like(x)))
            )
    a.paths(paths, (166, 166, 166, 110))
