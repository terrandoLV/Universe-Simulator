# SPDX-License-Identifier: GPL-3.0-only
"""Integration checks in an offline OpenGL context with isolated settings."""

import numpy as np
import pygame as pg

from app import Atlas
from main import window


def test_routes():
    a = Atlas(window((1250, 780), True), True)
    c = a.cam

    def frame():
        pg.event.pump()
        a.render()
        assert a.ctx.error == "GL_NO_ERROR"
        pg.display.flip()

    for start, end in [
        ("Earth", "Moon"),
        ("Earth", "Saturn"),
        ("Saturn", "Titan"),
        ("Earth", "Neptune"),
        ("Solar System", "TRAPPIST-1"),
        ("TRAPPIST-1", "TRAPPIST-1 e"),
        ("Solar System", "Sagittarius A*"),
        ("Milky Way", "Andromeda Galaxy"),
        ("Andromeda Galaxy", "M31*"),
        ("Andromeda Galaxy", "Earth"),
    ]:
        a.choose(start, True)
        a.tick(20)
        frame()
        a.choose(end, True)
        d = c.flight[1]
        steps = round(d * 60)
        obj = a.atlas[end]
        last = c.dist
        for i in range(steps + 1):
            a.tick(d / steps)
            assert np.isfinite(c.eye).all() and c.dist > 0
            assert abs(np.log(c.dist / last)) < 0.55, (start, end, i, last, c.dist)
            last = c.dist
            if i in (
                0,
                steps // 4,
                steps // 2,
                steps * 3 // 4,
                int(0.95 * steps),
                steps,
            ):
                frame()
        assert not c.flight and c.mode == "Orbit"
        assert np.linalg.norm(c.eye - obj["xyz"]) > obj.get("radius", 0)
        if "radius" in obj:
            assert np.array_equal(c.pos, obj["xyz"])
            assert any(n == end and size > 90 for n, xy, size in a.systems.hits), end
        print(start, "->", end, d, "s")
    a.action("L")
    a.tick(2)
    eye = c.eye.copy()
    a.handle(pg.event.Event(pg.KEYDOWN, key=pg.K_ESCAPE, unicode=""))
    a.tick(0.01)
    assert not c.flight and np.allclose(c.eye, eye)
    a.choose("Saturn", True)
    a.tick(0.7)
    a.choose("Titan", True)
    a.tick(15)
    for i in range(50):
        c.zoom(5)
        a.tick(0.017)
        assert c.dist > a.atlas["Titan"]["radius"]
    a.action("L")
    a.tick(1)
    a.scroll(-1, (100, 200))
    assert not c.flight
    for key in ["H", "P", "SPACE", "O", "O", "L", "G", "B", "R", "BACKSPACE"]:
        a.action(key)
        a.tick(22)
        frame()
    for n, o in a.atlas.items():
        if o.get("system") or o.get("overview"):
            a.choose(n, True)
            a.tick(20)
            frame()
            if "radius" in o:
                assert any(name == n for name, p, r in a.systems.hits), n
    print("Journey and system tests passed.")


if __name__ == "__main__":
    try:
        test_routes()
    finally:
        pg.quit()
