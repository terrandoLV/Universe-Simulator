# SPDX-License-Identifier: GPL-3.0-only
import json
import math

import numpy as np
import pygame as pg

from camera import EQ, direction
from galaxy import SUN, points
from interface import DARK, GOLD, WHITE, distance
from objects import CON, DATA


class Sky:
    def __init__(self, atlas, renderer):
        self.groups = {}
        self.hits = []
        for n, o in atlas.items():
            if o["category"] != CON:
                continue
            members = o["members"]
            loc = {
                k: SUN + direction(m["ra"], m["dec"]) * m["distance"]
                for k, m in members.items()
            }
            lines = [np.array([loc[k] for k in line]) for line in o["lines"]]
            self.groups[n] = (
                np.array(list(loc.values())),
                list(members.values()),
                lines,
            )
        field = np.array(json.loads((DATA / "sky.json").read_text(encoding="utf8")))
        a, b = np.radians(field[:, 1:3]).T
        vectors = (
            np.column_stack((np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)))
            @ EQ.T
        )
        rgb = np.array(
            [[0.53, 0.72, 1], [0.81, 0.9, 1], [1, 0.92, 0.83], [1, 0.66, 0.36]]
        )[np.digitize(field[:, 4], [0.1, 0.52, 1.1])]
        mag = field[:, 3]
        renderer.upload(
            "sky",
            points(
                SUN + vectors * 8000,
                rgb,
                np.clip(8.5 - mag * 1.12, 2, 14),
                np.clip(1.42 - mag * 0.198, 0.15, 1.1),
            ),
        )

    def draw(self, a):
        self.hits = []
        sky = a.cam.mode == "Sky"
        ui = a.ui
        w, h = a.view
        occupied = []
        for n, (xyz, members, lines) in self.groups.items():
            selected = n == a.selected
            if not selected and not sky:
                continue
            if sky and np.dot(a.cam.forward, a.atlas[n]["direction"]) < 0.05:
                continue
            if a.prefs["Constellation lines"]:
                a.paths(lines, (*WHITE, 205) if selected else (195, 195, 195, 145))
            xy, z = a.cam.project(xyz, a.view)
            for (x, y), depth, m in zip(xy, z, members):
                if depth <= 0 or not 3 < x < w - 3 or not 75 < y < h - 80:
                    continue
                p = int(x), int(y)
                self.hits.append((pg.Rect(p[0] - 9, p[1] - 9, 19, 19), n))
                hover = math.dist(p, ui.mouse) < 10
                if selected or hover:
                    ui.circle(GOLD, p, 6, 1)
                    ui.circle((255, 236, 186), p, 2)
                else:
                    ui.circle(WHITE, p, 2)
                if hover or (a.prefs["Star names"] and selected):
                    name = m["name"]
                    if hover or not sky:
                        name += "  " + distance(m["distance"])
                    r = pg.Rect(p[0] + 9, p[1] - 13, ui_text_size(ui, name), 25)
                    if not hover and (
                        any(r.colliderect(q) for q in occupied) or r.right > w
                    ):
                        r.right = p[0] - 9
                        if r.left < 0 or any(r.colliderect(q) for q in occupied):
                            continue
                    ui.box(r, DARK, None)
                    ui.label(name, *r.center, 14, GOLD, True, "center")
                    occupied.append(r)


def ui_text_size(ui, text):
    from interface import font

    return math.ceil(font(ui.px(14), True).size(text)[0] / ui.scale) + 14
