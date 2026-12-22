# SPDX-License-Identifier: GPL-3.0-only
"""Check rotating cutaways, lensed views and navigable field notes offline."""

import pygame as pg
import numpy as np
from main import window
from app import Atlas


def main():
    ctx = window((1280, 800), True)
    a = Atlas(ctx, True)
    target = ctx.simple_framebuffer((1280, 800))
    names = [n for n, o in a.atlas.items() if o.get("speculative")]
    assert len(names) == 6
    a.prefs["rate"] = 0

    def frame(dt=0):
        pg.event.pump()
        a.tick(dt)
        a.render()
        assert ctx.error == "GL_NO_ERROR", a.selected

    def snap():
        ctx.copy_framebuffer(target, ctx.screen)
        return target.read()

    def jump():
        rect, key = next(
            (r, k)
            for r, k in a.ui.actions
            if isinstance(k, tuple) and k[0] == "read-guide"
        )
        assert a.ui.action(rect.center) == key
        a.action(key)
        frame()

    for level in range(3):
        a.action(("level", level))
        for n in names:
            a.choose(n, True)
            a.show = False
            frame(40)
            frame()
            frame()
            first = snap()
            frame()
            assert first == snap(), n
            a.cam.yaw += 1.25
            frame()
            assert first != snap(), n
            for d in (0.48, 1.6, 6, 100):
                a.cam.dist = a.cam.goal = d
                frame()
                assert np.isfinite(a.cam.eye).all()
        a.choose("Sagittarius A*", True)
        frame(40)
        print(level, "six models, paused frames, orbit and zoom OK")
    guides = 0
    for n, o in a.atlas.items():
        if "guide" not in o:
            continue
        assert len(o["guide"]) >= 2 and all(
            title and body for title, body in o["guide"]
        )
        a.choose(n, True)
        a.systems.lab.open = False
        frame(40)
        jump()
        assert a.ui.scroll > 0, n
        a.scroll(-200, a.ui.panel.center)
        frame()
        assert a.ui.scroll == a.ui.maxscroll
        jump()
        assert a.ui.scroll == 0, n
        guides += 1
    print(guides, "articles OK")
    target.release()
    pg.quit()


if __name__ == "__main__":
    main()
