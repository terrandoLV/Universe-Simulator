# SPDX-License-Identifier: GPL-3.0-only
"""Local Group detail selection and a separate, tilted M31 particle disk."""

import math
from copy import copy

import numpy as np
import pygame as pg

import structures
from galaxy import magellanic_gas, points
from objects import BH

M31 = "Andromeda Galaxy"
MW = "Milky Way"


class Group:
    def __init__(self, a):
        self.a = a
        self.levels = {}
        self.center = a.atlas[M31]["xyz"]
        self.frame = np.array(a.atlas[M31]["frame"])
        self.galaxies = [o for o in a.atlas.values() if o.get("galaxy")]
        self.rays = np.random.default_rng(3).uniform(-1, 1, (95, 2))
        self.blackholes = [o for o in a.atlas.values() if o["category"] == BH]
        for o in a.atlas.values():
            if o.get("m31") and o.get("axes"):
                n = o["name"]
                paths = a.markers.lines[n]
                a.markers.lines[n] = [
                    (line - self.center) @ self.frame + self.center for line in paths
                ]
                if "ring" in n:
                    a.markers.lines[n] = a.markers.lines[n][:1]
                if "Stream" in n:
                    t = np.linspace(0, 1, 90)
                    a.markers.lines[n] = [
                        self.center
                        + np.stack([-t * 95000, -t * t * 85000, t * 30000], axis=1)
                        @ self.frame
                    ]
        self.build()

    def build(self):
        a = self.a
        r = a.renderer
        for layers in getattr(self, "models", {}).values():
            for vao, buf in layers.values():
                vao.release()
                buf.release()
        self.models = {}
        self.level = r.level
        r.upload("tidal_gas", magellanic_gas(r.level))
        rng = np.random.default_rng(310)
        n = [15000, 40000, 70000][r.level]
        t = rng.uniform(0, math.tau, n)
        u = rng.random(n)
        rad = np.where(u < 0.26, rng.normal(0, 7150, n), rng.gamma(2, 14600, n))
        arms = (u > 0.57) & (u < 0.91)
        rad[arms] = rng.choice(
            [15500, 32600, 48500, 64000], arms.sum(), p=[0.12, 0.54, 0.24, 0.1]
        ) + rng.normal(0, 2350, arms.sum())
        rad += np.sin(3 * t + rad / 12400) * 1600
        z = rng.normal(size=n) * np.where(
            u < 0.26, 3850, np.where(u > 0.978, 53000, 720)
        )
        xyz = (
            np.column_stack((rad * np.cos(t), rad * np.sin(t), z)) @ self.frame
            + self.center
        )
        rgb = np.where(
            (u < 0.4)[:, None],
            [1, 0.69, 0.34],
            np.where(arms[:, None], [0.39, 0.64, 1], [0.94, 0.91, 0.86]),
        )
        data = points(
            xyz,
            rgb,
            rng.uniform(1.7, 6.8, n),
            rng.uniform(0.19, 0.88, n) * [1, 0.75, 0.56][r.level],
        )
        data[u < 0.26, 7] *= 0.49
        r.upload("m31", data)
        r.upload("andmist", points(xyz[::13], rgb[::13], 10200, 0.049 * 40000 / n))
        r.upload(
            "lanes",
            points(
                (xyz[arms][::6] - self.center) * 0.898 + self.center,
                [0.009, 0.006, 0.007],
                5150,
                0.45,
            ),
        )
        for name in ["m31", "stars"]:
            arr = (
                data
                if name == "m31"
                else np.frombuffer(r.clouds["stars"][1].read(), dtype="f4").reshape(
                    -1, 8
                )
            )
            if name == "stars":
                arr = arr[np.linalg.norm(arr[:, :3], axis=1) < 95000]
            arr = arr[:3000].copy()
            arr[:, 6] *= 1.35
            arr[:, 7] *= 0.76
            r.upload(name + "far", arr)
        for o in self.galaxies:
            if o["name"] in [MW, M31]:
                continue
            size = o["zoom"] / 2
            num = 2700 if o["name"] == "Triangulum Galaxy" else 500
            p = rng.normal(size=(num, 3)) * [0.23, 0.17, 0.1] * size
            if num > 1000:
                b = np.linalg.norm(p, axis=1) * 0.00017
                x, y = p[:, :2].T.copy()
                p[:, 0] = x * np.cos(b) - y * np.sin(b)
                p[:, 1] = x * np.sin(b) + y * np.cos(b)
            r.upload(
                "sat" + o["name"],
                points(p + o["xyz"], [0.72, 0.81, 1], rng.uniform(1.3, 4, num), 0.55),
            )

    def update_emphasis(self, selected, dt):
        # Animate only the changing layers. Drop settled background entries so
        # the stationary sky cache can be reused once the fade completes.
        step = max(0.0, dt) / 0.28
        for name in tuple(self.levels):
            if name != selected:
                self.levels[name] -= step
                if self.levels[name] <= 0:
                    del self.levels[name]
        if selected in structures.BACKGROUND:
            self.levels[selected] = min(1.0, self.levels.get(selected, 0.0) + step)

    def near_m31(self):
        return np.linalg.norm(self.a.cam.eye - self.center) < np.linalg.norm(
            self.a.cam.eye
        )

    def render(self):
        a = self.a
        r = a.renderer
        c = a.cam
        if r.level != self.level:
            self.build()
        if c.mode != "Sky":
            distance = np.linalg.norm(c.eye - a.atlas["Magellanic Stream"]["xyz"])
            fade = min(1.0, (1100000 - distance) / 650000)
            # Keep distant hydrogen faint from inside the Milky Way.
            fade *= min(1, 0.05 + (np.linalg.norm(c.eye) / 147000)**3)
            if fade > 0:
                r.draw("tidal_gas", 10, fade * structures.emphasis("Magellanic Stream", self.levels))
        for name, dist in [
            ("stars", np.linalg.norm(c.eye)),
            ("m31", np.linalg.norm(c.eye - self.center)),
        ]:
            f = np.clip((dist - 235000) / 230000, 0.0, 1.0)
            if f > 0:
                anchor = self.center if name == "m31" else np.zeros(3)
                scale = np.clip(dist / 580000, 1.0, 4.0)
                r.program["eye"].value = tuple(anchor + (c.eye - anchor) / scale)
                r.draw(
                    name + "far", 0, float(f * min(1, (2400000 / max(dist, 1)) ** 1.45))
                )
                r.program["eye"].value = tuple(c.eye)
            if f < 1:
                b = float(
                    (1 - f)
                    * min(
                        1,
                        ((235000 if name == "m31" else 140000) / max(1, dist)) ** 1.75,
                    )
                )
                if name == "stars":
                    r.galaxy(
                        b * (0.13 if c.mode == "Sky" else 0.35 if c.dist < 0.04 else 1)
                    )
                else:
                    r.draw("andmist", 1, b)
                    r.draw("lanes", 1, b, True)
                    r.draw("m31", 0, b)
        for o in self.galaxies:
            if o["name"] in [MW, M31]:
                continue
            d = np.linalg.norm(c.eye - o["xyz"])
            if d > o["zoom"] * 260 and o["name"] != "Triangulum Galaxy":
                continue
            if (
                o["name"] in ("Large Magellanic Cloud", "Small Magellanic Cloud")
                and np.linalg.norm(c.eye) < 235000
            ):
                continue
            r.draw("sat" + o["name"], 0, min(1, (o["zoom"] * 5 / max(d, 1)) ** 1.25))

        if c.mode != "Sky":
            structures.draw(a, self.models, self.levels)

    def holes(self, size):
        a = self.a
        c = a.cam
        for o in self.blackholes:
            delta = c.eye - o["xyz"]
            if np.linalg.norm(delta) < 130:
                local = copy(c)
                local.eye = delta
                a.black_hole.render(local, size, pg.time.get_ticks() * 0.001)

    def guides(self):
        a = self.a
        ui = a.ui
        c = a.cam
        if c.dist > 500000:
            start = a.atlas.get(a.selected, {})
            origin = start["xyz"] if start.get("galaxy") else np.zeros(3)
            for o in self.galaxies:
                if a.prefs["connections"] and (
                    o["category"] == "Galaxies" or o is start
                ):
                    a.paths([np.array([origin, o["xyz"]])], (255, 255, 255, 110))
                if a.prefs["boundaries"]:
                    t = np.linspace(0, 6.284, 90)
                    a.paths(
                        [
                            o["xyz"]
                            + np.column_stack((np.cos(t), np.sin(t), t * 0))
                            * o["zoom"]
                            * 0.31
                        ],
                        (183, 185, 190, 155),
                    )
        if (
            c.boost > 0.02
            and c.flight
            and a.renderer.level
            and max(c.flight[2][1], c.dist) > 5
        ):
            mid = np.array(a.view) * 0.5
            for i, v in enumerate(self.rays):
                t = (pg.time.get_ticks() * 0.00022 + i * 0.618) % 1.0
                p = mid + v * mid * (0.44 + t)
                ui.aaline(
                    (230, 237, 255, int(105 * c.boost * math.sin(t * 3.14))),
                    p,
                    p + v * 17 * c.boost,
                )
        if (
            a.selected
            and (
                "PSR" in a.selected
                or a.atlas[a.selected]["category"] == "Neutron stars"
            )
            and c.dist < 2
            and c.mode != "Sky"
        ):
            obj = a.atlas[a.selected]
            p = obj["xyz"]
            r = obj.get("radius", 0.055)
            t = pg.time.get_ticks() * 0.002
            vec = np.array([np.cos(t) * 0.56, np.sin(t) * 0.56, 1])
            xy, z = c.project(p, a.view)
            if z > 0:
                # Project each half from the source. A tip behind the eye
                # still leaves a visible ray extending to the viewport edge.
                w, h = a.view
                center = np.array([w / 2, h * (1 - c.shift) / 2])
                axis = c.basis @ (vec * (5 * r))
                delta = axis[:2] * [1, -1] * c.focal(h) - (xy - center) * axis[2]
                extent = np.linalg.norm(delta)
                if extent > 0:
                    limit = np.linalg.norm(xy - center) + math.hypot(w, h)
                    for sign in (-1, 1):
                        depth = z + sign * axis[2]
                        end = xy + sign * delta / max(depth, extent / limit)
                        if max(abs(xy)) < 1e8:
                            segment = pg.Rect(0, 0, w, h).clipline(
                                tuple(xy), tuple(end)
                            )
                            if segment:
                                ui.aaline((187, 218, 255, 230), *segment)
                if not (0 <= xy[0] < w and 0 <= xy[1] < h):
                    return
                ui.circle((233, 248, 255), xy, 8)
