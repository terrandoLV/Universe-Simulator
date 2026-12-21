# SPDX-License-Identifier: GPL-3.0-only
"""Exercise near and far formation layers on all three quality presets."""

import numpy as np
import pygame as pg

from app import Atlas
from formations import draw_clusters, draw_nebulae, historical
from main import window
from structures import BACKGROUND, VIEWS


def main():
    ctx = window((1280, 800), True)
    a = Atlas(ctx, True)
    print(ctx.info["GL_RENDERER"])
    for level in range(3):
        a.action(("level", level))
        names = list(a.renderer.ranges) + [
            n for n, o in a.atlas.items() if historical(o)
        ]
        for name in names:
            a.choose(name, True)
            a.tick(30)
            cam = a.cam
            distance = cam.dist
            for factor, pitch in [(9, 0), (6, 0.3), (1, 0.59), (0.45, -0.5), (1, 1.4)]:
                pg.event.pump()
                cam.pitch = pitch
                cam.goal = distance * factor
                a.tick(1)
                a.render()
                assert ctx.error == "GL_NO_ERROR", name
                if factor == 1:
                    r = a.renderer
                    layers = r.formation_models[name]
                    for vao, buf in layers.values():
                        assert np.isfinite(
                            np.frombuffer(buf.read(), "f4")
                        ).all(), name
            # Keep the eye and projection fixed. Hide selection rings and
            # panels and select Earth, which has no focused star sprite here.
            check_switch(a, name, "Earth")
        check_switch(a, "Quintuplet Cluster", "Pistol Star", draw_clusters)
        check_switch(a, "Tarantula Nebula", "R136a1", draw_nebulae)
        for structure in VIEWS:
            check_switch(a, structure, "Earth")
            for vao, buffer in a.group.models[structure].values():
                data = np.frombuffer(buffer.read(), "f4").reshape(-1, 8)
                assert np.isfinite(data).all() and (data[:, 7] > 0).any(), structure
        print(level, len(VIEWS), "structure selection checks passed")
        check_switch(a, "Magellanic Stream", "Small Magellanic Cloud")
        gas = np.frombuffer(a.renderer.clouds["tidal_gas"][1].read(), "f4").reshape(-1, 8)
        assert np.isfinite(gas).all() and (gas[:, 7] > 0).any()
        check_switch(a, "M87", "Virgo Cluster")
        check_switch(a, "Virgo Cluster", "M87")
        print(level, len(names), "formations and cosmic switching OK")
    pg.quit()


def check_switch(a, name, other, isolated=None):
    a.choose(name, True)
    a.tick(30)
    a.render()
    frames = []
    buffer = a.ctx.simple_framebuffer(a.ctx.screen.size)
    buffer.use()
    for target in (name, other, name):
        a.choose(target)
        # Advance the overlay transition without moving the camera.
        a.group.update_emphasis(target, 0.5)
        a.show = False
        if isolated:
            a.ctx.clear()
            isolated(a)
        else:
            a.render()
        frames.append(buffer.read())
        assert a.ctx.error == "GL_NO_ERROR", name
    a.ctx.screen.use()
    buffer.release()
    assert any(frames[0]) and frames[0] == frames[2], name
    if name in BACKGROUND:
        assert frames[0] != frames[1], name
        assert a.group.levels == {name: 1.0}, name
    else:
        assert frames[0] == frames[1], name
    a.show = True


if __name__ == "__main__":
    main()
