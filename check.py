# SPDX-License-Identifier: GPL-3.0-only
"""Offline smoke test using a hidden, real OpenGL window. Never writes preferences."""

import argparse
import time

import numpy as np
import pygame as pg

from app import Atlas
from galaxy import SUN
from gallery import catalog, original, viewer
from main import window
from objects import BH, CLU, CON, FORM, NEB, SAT, STAR
from orbits import orbit


def check(bench=False):
    ctx = window((1280, 800), True)
    print("Renderer", ctx.info["GL_RENDERER"], ctx.info["GL_VERSION"])
    a = Atlas(ctx, True)
    for days in (0.012, 365.25, 25000.0, 0.0):
        a.systems.time = days
        for host, bodies in a.systems.groups.items():
            a.systems.positions(host)
            for idx, body in enumerate(bodies):
                if body.get("model"):
                    assert np.isfinite(body["local"]).all()
                    continue
                parent = a.atlas[body["parent"]]
                phase = 0 if body["category"] == STAR else idx * 2.4 + 0.4
                if body["period"]:
                    phase += 2 * np.pi * ((days / body["period"]) % 1)
                tilt = np.radians(parent.get("tilt", 0))
                expected = (
                    0 if parent.get("pairs") else parent.get("local", 0)
                ) + orbit(body, phase, tilt)
                assert np.allclose(body["local"], expected, rtol=1e-13, atol=1e-13), (
                    body["name"]
                )
    for name, path in a.systems.paths.items():
        body = a.atlas[name]
        steps = np.linalg.norm(np.diff(path, axis=0), axis=1)
        assert steps.max() < 0.018 * body["axis"], name
        assert np.allclose(path[0], path[-1]), name
        angles = np.linspace(0, np.pi * 2, len(path))
        mean = angles - body["e"] * np.sin(angles)
        initial_mean = mean.copy()
        tilt = np.radians(a.atlas[body["parent"]].get("tilt", 0))
        assert np.allclose(orbit(body, mean, tilt), path, atol=1e-12), name
        assert np.array_equal(mean, initial_mean), name

    def frame(dt=22):
        pg.event.pump()
        a.tick(dt)
        a.render()
        assert ctx.error == "GL_NO_ERROR"
        pg.display.flip()

    def key(k, letter=""):
        a.handle(pg.event.Event(pg.KEYDOWN, key=k, unicode=letter))

    def click(p, button=1):
        p = a.ui.physical(p)
        a.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=button, pos=p))
        a.handle(pg.event.Event(pg.MOUSEBUTTONUP, button=button, pos=p))

    def button(action):
        r = next(r for r, k in reversed(a.ui.actions) if k == action)
        click(r.center)
        frame()

    frame()
    toolbar = [
        a.ui.rect(next(r for r, k in a.ui.actions if k == action))
        for action in ("search", "controls", "favorites", "settings")
    ]
    assert len({(r.top, r.height) for r in toolbar}) == 1
    assert all(left.right < right.left for left, right in zip(toolbar, toolbar[1:]))
    assert len(a.atlas) >= 300
    assert catalog().keys() == a.atlas.keys()
    assert len({row["file"] for row in catalog().values()}) == len(a.atlas)
    # Exercise every image and its event routing without triggering 327 camera trips.
    for name, record in catalog().items():
        assert record["credit"] and record["source"] and record["caption"], name
        assert original(record["file"]).get_size() == (1024, 768), name
        pg.event.pump()
        a.selected = name
        a.ui.scroll = 0
        a.ui.begin(pg.display.get_window_size())
        a.ui.info(a)
        click(next(r.center for r, k in a.ui.actions if k == "photo"))
        assert a.overlay == "photo", name
        viewer(a)
        has_link = any(action == "photo-source" for _, action in a.ui.actions)
        assert has_link == record["source"].startswith("https://"), name
        assert any(action == "photo-terms" for _, action in a.ui.actions), name
        assert record["terms"] and record["changes"] and record["licenseUrl"].startswith("https://"), name
        assert record["kind"] not in ("Simulator view", "3D illustration"), name
        key(pg.K_ESCAPE)
        assert a.overlay is None and a.selected == name
    a.selected = None
    frame()
    assert np.array_equal(a.atlas["Sun"]["xyz"], SUN)
    assert not np.any(a.atlas["Sagittarius A*"]["xyz"])
    pos = next(r.center for r, n in a.markers.hits if n == "Sun")
    click(pos)
    assert a.selected == "Sun"
    a.render()
    click(pos)
    frame()
    assert np.allclose(a.cam.pos, SUN)
    button("fav")
    assert a.selected in a.prefs["favorites"]
    button("fav")
    button("back")
    key(pg.K_g)
    frame()
    button("search")
    for c in "m 42":
        key(ord(c), c)
    key(pg.K_RETURN)
    frame()
    assert a.selected == "Orion Nebula"
    button("photo")
    assert a.overlay == "photo"
    # Exercise the settled gallery texture and cached close button.
    a.ui.transitions["menu"] = ("photo", pg.time.get_ticks() - 1000)
    frame()
    frame()
    assert a.ui.menu_key is not None
    button("dismiss")
    assert a.overlay is None and a.panel_open
    for action in (
        "focus",
        "travel",
        "back",
        "close",
        "details",
        "close",
        "settings",
        ("sens", 0.25),
    ):
        button(action)
    for k, v in list(a.prefs.items()):
        if type(v) == bool:
            button(("toggle", k))
            assert a.prefs[k] != v
            button(("toggle", k))
    button("dismiss")
    button("favorites")
    button(("filter", "Recent"))
    assert a.search.matches(a)
    button(("filter", "Constellations"))
    assert len(a.search.matches(a)) == 25
    for letter in "orion":
        key(ord(letter), letter)
    frame()
    button(("result", "Orion"))
    assert a.cam.mode == "Sky"
    button("M")
    button("satellites")
    assert a.location == "Local Group"
    key(pg.K_m)
    frame()
    for andromeda, marker in [(False, "Sun"), (True, "M31*")]:
        button(("map-galaxy", andromeda))
        q = a.map.points[marker][0]
        names = a.map.nearby(q)
        assert marker in names and len(names) > 1
        click(q)
        frame()
        assert a.overlay == "map" and marker in a.map.choices
        if a.map.pages > 1:
            button(("map-page", 1))
            assert a.map.page == 1
            a.scroll(1, q)
            frame()
            assert a.map.page == 0
        key(pg.K_ESCAPE)
        frame()
        assert not a.map.choices and a.overlay == "map"
        click(q)
        frame()
        target = a.map.choices[1]
        button(("result", target))
        assert a.selected == target
        button("M")
    button(("map-galaxy", False))
    click(tuple(a.map.origin + [-76, 47]))
    frame()
    assert np.allclose(a.cam.pos[:2], np.array([-76, 47]) / a.map.signs)
    button("I")
    button(("browse", "Planets"))
    assert len(a.search.matches(a)) == 69
    key(pg.K_ESCAPE)
    frame()
    button("M")
    button(("map-galaxy", True))
    click(tuple(a.map.origin + [-90, 54]))
    frame()
    local = a.group.frame @ (a.cam.pos - a.group.center)
    assert np.allclose(local, [*(-np.array([90, -54]) / a.map.signs), 0], atol=1e-5)
    button("M")
    assert a.map.andromeda
    button(("map-galaxy", False))
    button("dismiss")
    a.action("R")
    frame()
    a.action("B")
    for i in range(450):
        a.tick(1 / 60)
        assert np.isfinite(a.cam.eye).all() and a.cam.dist > 0
    assert np.linalg.norm(a.cam.pos) < 1e-6
    key(pg.K_ESCAPE)
    frame()
    button("dismiss")
    for keycode in [pg.K_b, pg.K_h, pg.K_c, pg.K_c, pg.K_g, pg.K_TAB, pg.K_TAB, pg.K_r]:
        key(keycode)
        frame()
    for cat in [STAR, NEB, CLU, CON, SAT, BH, FORM]:
        for n, o in a.atlas.items():
            if o["category"] != cat:
                continue
            a.query = n
            a.search.reset()
            assert a.search.matches(a)[0][2] == n, n
            a.choose(n, True)
            frame()
            assert np.isfinite(a.cam.eye).all()
            if n in a.renderer.star_index:
                # Check the uploaded position, including the extragalactic stars.
                i = a.renderer.star_index[n]
                v = a.cam.basis @ a.renderer.star_batch[i, :3]
                assert v[2] > 0 and np.linalg.norm(v[:2]) < v[2] * 1e-6, n
            assert abs(np.linalg.det(a.cam.basis) + 1) < 1e-6
            if cat == CON:
                assert np.allclose(a.cam.eye, SUN)
                a.action("focus")
                frame()
            if a.ui.maxscroll:
                a.scroll(-100, a.ui.panel.center)
                assert a.ui.scroll == a.ui.maxscroll
                frame()
    for name in ("Methuselah Star", "AE Andromedae"):
        a.choose(name, True)
        frame()
        for ticks in (-6, 5, 8, 100, 100, 100, -4):
            a.cam.zoom(ticks)
            for dt in (1 / 60, 0.05, 2):
                frame(dt)
                assert a.cam.dist >= a.cam.floor >= 0.02
                v = a.cam.basis @ a.renderer.star_batch[a.renderer.star_index[name], :3]
                assert np.allclose(v, [0, 0, a.cam.dist], atol=1e-7), name
            if ticks == 100:
                assert np.isclose(a.cam.dist, a.cam.floor)
        assert a.cam.dist > a.cam.floor
    # G is relative to the current galaxy. Reset to the Milky Way for zoom checks.
    a.action("R")
    frame()
    for i in range(3):
        a.action(("level", i))
        assert a.renderer.clouds["stars"][0].vertices == [15000, 40000, 80000][i]
        frame()
        if bench:
            ctx.finish()
            t = time.perf_counter()
            for _ in range(120):
                a.cam.turn(1, 0, 1)
                frame(0.016)
            ctx.finish()
            print(
                ["Low", "Medium", "High"][i],
                round(120 / (time.perf_counter() - t), 1),
                "frames/s",
            )
    a.cam.zoom(150)
    frame()
    assert 0.05 < a.cam.dist < 1
    a.cam.zoom(-100)
    frame()
    assert 600000 < a.cam.dist <= 350e9
    for i in [2, 3]:
        before = a.cam.eye.copy()
        forward = a.cam.forward.copy()
        a.handle(pg.event.Event(pg.MOUSEBUTTONDOWN, button=i, pos=(100, 100)))
        a.handle(pg.event.Event(pg.MOUSEMOTION, rel=(80, 42), pos=(180, 142)))
        frame()
        if i == 2:
            assert not np.allclose(a.cam.eye, before)
        else:
            assert not np.allclose(a.cam.forward, forward)
            assert np.allclose(a.cam.eye, before)
    a.cam.move(1, 1, 1, 0.01, True)
    frame()
    print("Passed all atlas checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", action="store_true")
    try:
        check(parser.parse_args().benchmark)
    finally:
        pg.quit()
