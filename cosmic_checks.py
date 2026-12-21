# SPDX-License-Identifier: GPL-3.0-only
"""Offline integration checks. Run with the same interpreter as main.py."""

import time

import numpy as np
import pygame as pg

from app import Atlas
from cosmos import LG, U
from main import window


def main():
    ctx = window((1440, 900), True)
    a = Atlas(ctx, True)
    c = a.cam
    e = a.cosmos

    def frame():
        pg.event.pump()
        a.render()
        ctx.finish()
        assert ctx.error == "GL_NO_ERROR", a.selected

    def arrive(n):
        a.choose(n, True)
        a.tick(40)
        assert not c.flight, n
        frame()

    for start, end in [
        ("Earth", U),
        ("Earth", "TON 618"),
        ("Milky Way", "M87"),
        ("Milky Way", "Boötes Void"),
        (LG, "Virgo Cluster"),
        ("Laniakea Supercluster", "Sloan Great Wall"),
        (U, "Earth"),
        ("Earth", "JADES-GS-z14-0"),
    ]:
        arrive(start)
        a.choose(end, True)
        duration = c.flight[1]
        for j in range(int(duration * 60) + 2):
            a.tick(1 / 60)
            assert (
                0 < c.dist <= 350e9
                and np.isfinite(c.eye).all()
                and np.isfinite(c.basis).all()
            )
            if j % 60 == 0:
                frame()
        assert not c.flight and np.allclose(
            c.pos, a.atlas[end]["xyz"], rtol=0, atol=0.001
        ), end
        assert np.isclose(np.linalg.norm(c.eye - c.pos), c.dist, atol=1e-5), end
        frame()
        print(start, "->", end, "OK")
    a.action("back")
    a.tick(40)
    assert a.selected == "Earth"
    for o in e.rows:
        n = o["name"]
        a.query = n
        assert a.search.matches(a)[0][2] == n, n
        arrive(n)
        assert a.panel_open and o["source"] and o["text"], n
    print(len(e.rows), "cosmic targets checked")
    for k in ["universe", "chart", "axis", ("slice", 1), "lens", "timeline"]:
        a.action(k)
        a.tick(40)
        frame()
    for j in range(len(e.stops)):
        a.action(("era", j))
        frame()
    for k in [
        "compare",
        ("change", 0),
        ("pick", "Earth"),
        ("change", 1),
        ("pick", "M87*"),
        "log",
    ]:
        a.action(k)
        frame()
    for j in range(len(e.options["pairs"])):
        a.action(("pair", j))
        frame()
    for j, (_, names) in enumerate(e.options["tours"]):
        a.action(("tour", j))
        a.action("pause")
        t = c.flight[0]
        a.tick(0.2)
        assert c.flight[0] == t
        a.action("pause")
        for n in names:
            assert a.selected == n, n
            a.action("skip")
            frame()
            assert not c.flight
            a.action("next")
        assert not e.tour
    a.action(("tour", 0))
    a.action("endtour")
    assert not e.tour and not c.flight
    print("Tools, comparison presets and tours passed.")
    for level in (0, 1, 2):
        a.action(("level", level))
        a.action("U")
        a.tick(40)
        for j in range(12):
            frame()
        times = []
        for j in range(96):
            t = time.perf_counter()
            c.turn(1, 0, 1)
            a.tick(1 / 60)
            frame()
            times.append(1000 * (time.perf_counter() - t))
        print(
            "Universe preset",
            level,
            "FPS %.2f mean %.2f ms p95 %.2f ms"
            % (1000 / np.mean(times), np.mean(times), np.percentile(times, 95)),
        )
    pg.quit()


if __name__ == "__main__":
    main()
