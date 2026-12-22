# SPDX-License-Identifier: GPL-3.0-only
"""Zoom regressions for rotating pulsars, their overlays and distant sources."""

import numpy as np
import pygame as pg
from main import window
from app import Atlas


def main():
    ctx = window((1440, 900), True)
    a = Atlas(ctx, True)
    u = a.ui
    buffer = ctx.simple_framebuffer(ctx.screen.size)
    circle = u.circle
    rings = []

    def ring(color, pos, radius, width=0):
        if width == 1 and radius >= 12:
            rings.append(pos)
        circle(color, pos, radius, width)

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
            1.99,
            2.01,
            18.,
            55.,
            5000.,
            55.,
            2.01,
            1.99,
            .9,
        ]:
            a.cam.goal = d
            a.cam.yaw += 0.43
            a.tick(1)
            pg.event.pump()
            rings.clear()
            a.render()
            # Isolate both luminous poles from the star, field lines and HUD.
            buffer.use()
            buffer.clear()
            a.beams.draw(a, buffer.size)
            pixels = np.frombuffer(buffer.read(), "u1").reshape(900, 1440, 3)
            ctx.screen.use()
            center, depth = a.cam.project(o["xyz"], buffer.size)
            radius = a.beams.star_radius(900, depth)
            # A label or an empty ring alone must not count as a visible star.
            x0, y0 = round(center[0]), round(900-center[1])
            assert pixels[y0-1:y0+1, x0-1:x0+1].max() > 100, (n, d)
            assert ctx.error == "GL_NO_ERROR"
            if radius <= 7:
                continue
            y, x = np.where(pixels.max(axis=2) > 100)
            away = np.hypot(x-center[0], y-(900-center[1])) > 1.25*radius
            assert away.any(), (n, d)
            # Opposite rays must extend past the surface on both sides.
            dx, dy = x[away]-center[0], y[away]-(900-center[1])
            assert (dx*dx[0] + dy*dy[0] < 0).any(), (n, d)
            assert rings and any(
                name == n and rect.width > 21 for rect, name in a.markers.hits
            ), (n, d, rings, a.markers.hits)
            assert ctx.error == "GL_NO_ERROR"
        print(n, "OK")
        a.academy.stop()
    # Exercise the other render paths without relying on label pixels.
    a.prefs["Background stars"] = False
    for name, distances in (
        ("PSR B1257+12 star", (.024, .041, .12, .239, .399, .401, 2)),
        ("Sun", (.39, .41, 20)),
        ("Sirius", (12000, 13501, 35000)),
        ("Cygnus X-1", (100, 129.9, 130.1, 350)),
        ("TON 618", (6.2, 6.4, 34, 140)),
        ("3C 273", (89, 91, 480, 510)),
    ):
        a.choose(name, True)
        a.tick(30)
        a.show = False
        for distance in distances:
            a.cam.dist = a.cam.goal = distance
            a.tick(.01)
            pg.event.pump()
            a.render()
            ctx.copy_framebuffer(buffer, ctx.screen)
            x, y = a.cam.project(a.atlas[name]["xyz"], buffer.size)[0]
            # Include the luminous rim around a dark black-hole silhouette.
            half = 8 + (round(.118*a.cam.focal(900)/distance) if a.atlas[name].get("bh") else 0)
            patch = buffer.read(viewport=(round(x)-half, 900-round(y)-half, 2*half, 2*half))
            assert max(patch) > 45, (name, distance)
            assert ctx.error == "GL_NO_ERROR"
        print(name, "zoom OK")
    buffer.release()
    pg.quit()


if __name__ == "__main__":
    main()
