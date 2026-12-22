# SPDX-License-Identifier: GPL-3.0-only
"""Travel HUD and controls sharing the original atlas interface."""

import numpy as np

from interface import SUB, WHITE, distance
from orbits import CLOCK


def controls(a):
    u = a.ui
    x, y = (u.w - 490) // 2, (u.h - 514) // 2
    u.box((x, y, 490, 514))
    u.label("Travel & orbits", x + 21, y + 31, 22, WHITE, True)
    u.button((x + 436, y + 14, 36, 34), "×", "dismiss", px=20)
    u.label("Journey speed", x + 22, y + 71, 15, SUB)
    for i, s in enumerate(["0.6×", "1×", "1.7×", "3×"]):
        u.button(
            (x + 20 + i * 114, y + 90, 107, 34),
            s,
            ("journey", i),
            a.prefs["journey"] == i,
        )
    u.label("Simulation time per second", x + 22, y + 150, 15, SUB)
    for i, s in enumerate(CLOCK):
        u.button(
            (x + 20 + i % 3 * 152, y + 169 + i // 3 * 40, 145, 34),
            s,
            ("rate", i),
            a.prefs["rate"] == i,
        )
    for i, (k, title) in enumerate(
        [
            ("paths", "Orbit paths"),
            ("arrival", "Auto orbit"),
            ("names", "Galaxy names"),
            ("distances", "Distances"),
            ("connections", "Galaxy links"),
            ("boundaries", "Boundaries"),
            ("localgrid", "Local Group grid"),
        ]
    ):
        u.button(
            (x + 20 + i % 2 * 228, y + 264 + i // 2 * 42, 220, 36),
            title + ("   ·   On" if a.prefs[k] else "   ·   Off"),
            ("option", k),
            bool(a.prefs[k]),
        )
    u.button((x + 20, y + 454, 219, 39), "View Local Group", "L", solid=True)
    u.button((x + 250, y + 454, 219, 39), "Solar System", "H")


def navigation(a):
    u = a.ui
    w, h = a.view
    c = a.cam
    if a.selected:
        path = []
        n = a.selected
        while n in a.atlas and n not in path:
            path.insert(0, n)
            n = a.atlas[n].get("parent")
        x = 18
        row = path if n != "Local Group" else ["Local Group"] + path
        limit = (w - 38) // len(row)
        for n in row:
            width = min(limit, 21 + len(n) * 8)
            u.button(
                (x, 79, width - 3, 27),
                n,
                "L" if n == "Local Group" else ("result", n),
                px=13,
            )
            x += width
    elif a.active == "G":
        u.button((19, 80, 158, 32), "View Local Group", "L", px=14)
    if c.flight and c.flight[1] >= 1:
        t, d, _, target = c.flight
        width = min(395, w - 24)
        x = (w - width) // 2
        y = h - 152
        u.box((x, y, width, 66))
        u.label(a.location, x + 14, y + 19, 16, WHITE, True, limit=width - 117)
        u.button((x + width - 88, y + 10, 76, 31), "Cancel", "cancel", px=14)
        remaining = np.linalg.norm(c.pos - target[0]) + abs(c.dist - target[1])
        u.label(
            (distance(remaining) if remaining else "0 km") + " remaining",
            x + 14,
            y + 40,
            14,
            SUB,
        )
        u.box((x + 15, y + 54, width - 30, 3), (53, 53, 53), None)
        u.box((x + 15, y + 54, max(1, int((width - 30) * t / d)), 3), WHITE, None)
    elif c.dist < 2 and c.mode != "Sky" and not (a.academy.active and not a.panel_open):
        lab = a.systems.lab
        title = CLOCK[a.prefs["rate"]]
        if lab.current and lab.speed and a.prefs["rate"]:
            title = f"{20 / lab.speed:g} s / orbit"
        u.button((18, h - 117, 134, 31), title, "controls", px=14)
        if not a.cosmos.tour and a.tracking and 0 < a.elapsed < 3:
            f = max(0, min(1, a.elapsed * 3, 3 - a.elapsed))
            u.label(
                a.tracking,
                w // 2,
                h - 109,
                20,
                tuple([int(255 * f)] * 3),
                True,
                "center",
                w - 310,
            )
