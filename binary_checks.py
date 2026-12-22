# SPDX-License-Identifier: GPL-3.0-only
"""Offline integration tests for the multiple-star catalog and controls."""

import numpy as np
import pygame as pg

from app import Atlas
from binary import lights
from main import window
from stellar import PAIRS


def main():
    ctx = window((1280, 800), True)
    a = Atlas(ctx, True)
    s = a.systems
    print(ctx.info["GL_RENDERER"])

    def frame(dt):
        pg.event.pump()
        a.tick(dt)
        a.render()
        assert ctx.error == "GL_NO_ERROR", a.selected
        assert np.isfinite(a.cam.eye).all()

    def click(key):
        a.action(("binary", key))

    for t in (0.0, 0.25, 1047.3, -120.4):
        s.time = t
        for name in PAIRS:
            s.positions(name)
            h = a.atlas[name]
            for i, (l, r, p, e) in enumerate(h["pairs"]):
                q = h["nodes"]
                m = h["masses"]
                balance = (q[l] * m[l] + q[r] * m[r]) / (m[l] + m[r])
                assert np.allclose(balance, q[-i - 1], atol=1e-10, rtol=1e-12)
                sep = np.linalg.norm(q[l] - q[r]) / h["pair_axes"][i]
                assert 1 - e - 1e-6 <= sep <= 1 + e + 1e-6, (name, sep)
    s.time = 0
    for level in range(3):
        a.action(("level", level))
        for name in PAIRS:
            a.choose(name, True)
            frame(40)
            h = a.atlas[name]
            assert s.lab.current is h
            assert any(k == ("binary", "Play") for _, k in a.ui.actions)
            for i in range(1, len(h["pairs"])):
                click(-i - 1)
                frame(40)
                assert s.lab.index == i
            click(0)
            frame(40)
            frame(0.015)
            assert np.array_equal(a.cam.pos, a.atlas[a.selected]["xyz"]), name
        print(level, len(PAIRS), "systems and nested pairs OK")
    a.choose("Algol", True)
    frame(40)
    for k in ("Reset", "Edge", "Roche lobes", "Gravity", "Velocity", "Play"):
        click(k)
    frame(15)
    assert s.lab.history[-1] < 0.3, s.lab.history[-1]
    click("Reverse")
    frame(15)
    assert s.lab.history[-1] > 0.99
    a.action("SPACE")
    old = a.atlas["Algol A"]["local"].copy()
    frame(3)
    assert np.array_equal(old, a.atlas["Algol A"]["local"])
    track = s.lab.track
    a.handle(
        pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=a.ui.physical(track.center))
    )
    a.handle(
        pg.event.Event(pg.MOUSEBUTTONUP, button=1, pos=a.ui.physical(track.center))
    )
    frame(0)
    phase = (s.time + s.lab.current["offset"]) / s.lab.current["pairs"][0][2]
    assert abs(phase % 1 - 0.5) < 0.01
    a.choose("Kepler-16", True)
    frame(40)
    s.time = 0
    s.positions("Kepler-16")
    stars = [a.atlas[n] for n in a.atlas["Kepler-16"]["members"]]
    v = lights(stars, np.array([0, 0.7, 0]))
    assert all(weight > 0 for ray, weight in v)
    assert min(weight for ray, weight in lights(stars, np.array([-0.7, 0, 0]))) == 0
    print("Eclipse, illumination, reverse, pause and overlays OK")
    pg.quit()


if __name__ == "__main__":
    main()
