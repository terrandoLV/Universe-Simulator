# SPDX-License-Identifier: GPL-3.0-only
"""Close zoom regression for rotating pulsars and their selectable overlays."""

import pygame as pg
from main import window
from app import Atlas


def main():
    ctx = window((1440, 900), True)
    a = Atlas(ctx, True)
    u = a.ui
    original = u.aaline
    circle = u.circle
    beams = []
    rings = []

    def line(color, start, end):
        if color == (187, 218, 255, 230):
            beams.append((start, end))
        original(color, start, end)

    def ring(color, pos, radius, width=0):
        if width == 1 and 12 <= radius <= 16:
            rings.append(pos)
        circle(color, pos, radius, width)

    u.aaline = line
    u.circle = ring
    for n, o in a.atlas.items():
        if o["category"] != "Neutron stars" or o.get("system"):
            continue
        if n == "Crab Pulsar":
            a.action(("academy", "visit", (2, 7)))
        else:
            a.choose(n, True)
        a.tick(30)
        for d in [
            0.9,
            0.1,
            0.041,
            0.039,
            0.004,
            0.002,
            0.0001,
            1e-7,
            1e-7,
            0.005,
            0.05,
            0.9,
        ]:
            a.cam.goal = d
            a.cam.yaw += 0.43
            a.tick(1)
            pg.event.pump()
            beams.clear()
            rings.clear()
            a.render()
            assert len(beams) == 2, (n, d, beams)
            assert rings and any(
                name == n and rect.width > 21 for rect, name in a.markers.hits
            ), (n, d, rings, a.markers.hits)
            assert ctx.error == "GL_NO_ERROR"
        print(n, "OK")
        a.academy.stop()
    pg.quit()


if __name__ == "__main__":
    main()
