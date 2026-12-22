# SPDX-License-Identifier: GPL-3.0-only
"""Hierarchical cosmic scenery. World units are ly. Detail buffers have local origins."""

import json
import math
from copy import copy
from pathlib import Path

import numpy as np
import pygame as pg

from camera import EQ
from formations import historical
from galaxy import SUN, points

U = "Observable Universe"
W = "Cosmic Web"
C = "Cosmic Microwave Background"
LG = "Local Group"
ROOT = Path(__file__).parent / "data"
M = 1e6
R = 46500 * M


def fade(x):
    t = max(0.0, min(1.0, x))
    return t * t * (3 - 2 * t)


def web(n, seed):
    # Connect nearby density peaks. Curved edges, knots and a diffuse population
    # share one batch. Build at most a few hundred nodes, never an N-body field.
    g = np.random.default_rng(seed)
    p = g.uniform(-1, 1, (540, 3))
    p = p[np.linalg.norm(p, axis=1) < 0.956]
    delta = p[:, None] - p
    d = np.einsum("ijk,ijk->ij", delta, delta)
    ids = np.argsort(d)[:, 1:5]
    edges = np.unique(
        np.sort(
            np.column_stack([np.repeat(np.arange(len(p)), 4), ids.ravel()]), axis=1
        ),
        axis=0,
    )
    i = g.integers(len(edges), size=n)
    start, end = p[edges[i]].transpose(1, 0, 2)
    t = g.random((n, 1))
    t[: n // 4] **= 5
    width = g.random((n, 1)) ** 4
    bends = g.normal(0, 0.016, (len(edges), 3))[i]
    xyz = (
        start
        + (end - start) * t
        + bends * np.sin(np.pi * t)
        + g.normal(size=(n, 3)) * (0.003 + 0.033 * width)
    )
    colors = np.where(t < 0.08, [1, 0.77, 0.46], [0.52, 0.65, 1.0]) * (
        0.72 + 0.28 * g.random((n, 1))
    )
    return points(
        xyz,
        colors,
        g.uniform(2.2, 5.8, n),
        (0.32 + 0.68 * g.random(n)) * (1 - 0.6 * width[:, 0]),
    )


def unit_axes(o):
    v = np.array(o["xyz"]) - SUN
    v = v / max(1, np.linalg.norm(v))
    if not v.any():
        v = np.array([0.0, 0.0, 1.0])
    east = np.cross(EQ[:, 2], v)
    east /= np.linalg.norm(east)
    north = np.cross(v, east)
    a = math.radians(o.get("pa", sum(map(ord, o["name"])) % 180))
    return np.array(
        [north * np.cos(a) + east * np.sin(a), east * np.cos(a) - north * np.sin(a), v]
    )


def trace(o, t):
    n = o["name"]
    if "Ring" in n:
        return np.column_stack(
            (
                0.5 * np.cos(t * math.tau),
                0.4 * np.sin(t * math.tau),
                0.05 * np.sin(3 * t * math.tau),
            )
        )
    return np.column_stack(
        (t - 0.5, 0.14 * np.sin(t * 5) + 0.035 * np.cos(t * 16), 0.09 * np.sin(t * 7))
    )


def detail(o, level):
    n = o["name"]
    k = o["category"]
    kind = o["classification"]
    g = np.random.default_rng(sum((i + 1) * ord(x) for i, x in enumerate(n)))
    N = (2600, 6200, 11000)[level]
    size = o["zoom"] / 2.1
    t = g.random(N)
    a = g.uniform(0, math.tau, N)
    rgb = np.tile([0.58, 0.74, 1.0], (N, 1))
    power = g.uniform(0.15, 1, N)
    widths = g.uniform(2, 5, N)
    if k == "Galaxy clusters" or n == LG:
        xyz = g.normal(size=(N, 3)) * (0.025 + 0.21 * t[:, None])
        xyz[: N // 3] += np.array([0.2, 0.12, 0.05])
        rgb[t < 0.6] = [1, 0.76, 0.42]
        widths *= 1.55
    elif k == "Cosmic web" or k == "Voids":
        size = o.get("scale", size)
        if k == "Voids":
            xyz = g.normal(size=(N, 3))
            xyz /= np.linalg.norm(xyz, axis=1)[:, None]
            xyz *= g.normal(0.51, 0.06, (N, 1)) * [1, 0.87, 0.75]
            power *= 0.6
        else:
            xyz = trace(o, t) + g.normal(size=(N, 3)) * (
                0.026 + 0.085 * g.random((N, 1)) ** 3
            )
            rgb[t % 0.2 < 0.04] = [1, 0.72, 0.35]
            power *= 0.62
    elif k == "Lenses":
        t = g.normal(0.29, 0.018, N)
        xyz = np.column_stack((np.cos(a) * t, np.sin(a) * t, g.normal(0, 0.01, N)))
        power *= 0.08 + 0.92 * np.cos(a * (2 if n == "Einstein Cross" else 1)) ** 8
        xyz[: N // 5] = g.normal(0, 0.057, (N // 5, 3))
        rgb[: N // 5] = [1, 0.68, 0.36]
    elif kind == "Polar ring galaxy":
        r=g.normal(.4,.024,N)
        xyz=np.column_stack((r*np.cos(a),g.normal(0,.026,N),r*np.sin(a)))
        xyz[t<.6]=g.normal(size=((t<.6).sum(),3))*[.16,.08,.035]
        rgb[t<.6]=[1,.76,.47]
    elif kind == "Tidal disruption event":
        r=.06+.55*t**3
        xyz=np.column_stack((r*np.cos(9*t),r*np.sin(9*t),t*.07))
        xyz+=g.normal(size=xyz.shape)*(.006+.025*t[:,None]**10)
        rgb[t>.4]=[1,.47,.16]
        widths*=1.8
        power*=.54
    elif kind == "Kilonova":
        xyz=g.normal(size=(N,3))
        xyz*=g.normal(.38,.06,(N,1))/np.linalg.norm(xyz,axis=1)[:,None]
        rgb[abs(xyz[:,2])<.22]=[1,.26,.08]
        xyz[:,2]*=1.36
        widths*=2.2
    elif k == "Events" or k == "Quasars":
        xyz = g.normal(size=(N, 3)) * (0.01 + 0.12 * t[:, None] ** 3)
        rgb[t < 0.4] = [1, 0.62, 0.22]
        power *= 0.5
    elif kind == "Radio galaxy":
        x = g.choice([-1, 1], N) * (0.5 - 0.5 * t**3)
        xyz = np.column_stack((x, g.normal(0, 0.05, N), g.normal(0, 0.04, N)))
        xyz[:, 1:] *= 0.03 + (abs(x[:, None]) * 2) ** 5
        rgb[abs(x) > 0.4] = [1, 0.46, 0.23]
        power *= 0.4
    else:
        r = 0.48 * t**1.45
        if kind in ("Elliptical galaxy", "Compact lenticular galaxy"):
            xyz = g.normal(size=(N, 3)) * (0.02 + 0.18 * t[:, None] ** 2)
            rgb[:] = [1, 0.81, 0.56]
        else:
            arms = (
                2
                if n not in ("Pinwheel Galaxy", "Fireworks Galaxy", "Sunflower Galaxy")
                else 4
            )
            if n in ("Hoag's Object", "Cartwheel Galaxy"):
                r = g.normal(0.38, 0.03, N)
            else:
                a = (
                    np.log(0.08 + r) * 3.6
                    + g.integers(arms, size=N) * math.tau / arms
                    + g.normal(0, 0.23, N)
                )
                a[: N // 4] = g.uniform(0, math.tau, N // 4)
            xyz = np.column_stack((np.cos(a) * r, np.sin(a) * r, g.normal(0, 0.016, N)))
            rgb[t < 0.33] = [1, 0.72, 0.36]
            if kind == "Unusual galaxy" and n not in (
                "Hoag's Object",
                "Cartwheel Galaxy",
            ):
                xyz[: N // 3, 0] += 0.25
                xyz[:, 1] += 0.17 * np.sin(7 * xyz[:, 0])
        xyz[: N // 7] = g.normal(0, 0.052, (N // 7, 3))
        rgb[: N // 7] = [1, 0.76, 0.45]
        tilt = math.acos(min(1, o.get("ratio", 0.72)))
        y, z = xyz[:, 1].copy(), xyz[:, 2].copy()
        xyz[:, 1] = y * math.cos(tilt) - z * math.sin(tilt)
        xyz[:, 2] = y * math.sin(tilt) + z * math.cos(tilt)
    return points(xyz @ unit_axes(o) * size, rgb, widths, power * math.sqrt(6200 / N))


class Universe:
    def __init__(self, a):
        self.a = a
        self.rows = [o for o in a.atlas.values() if o.get("cosmic")]
        self.xyz = np.array([o["xyz"] for o in self.rows])
        self.web = self.voids = self.names = True
        self.red = False
        self.epoch = 10
        self.level = None
        self.focus = None
        self.band = 0
        self.options = json.loads((ROOT / "explorer.json").read_text(encoding="utf8"))
        years = np.log([e[0] for e in self.options["epochs"]])
        self.stops = 0.58 * (years - years[0]) / np.ptp(years) + 0.42 * np.linspace(
            0, 1, len(years)
        )
        self.tour = None
        self.paused = False
        self.delay = 0
        self.first = "Earth"
        self.second = "Sun"
        self.log = True
        self.filter = ""
        self.page = 0
        self.chart = 0
        self.pick = 0
        self.selection = None
        self.tracks = {}
        for o in self.rows:
            if o["category"] == "Voids":
                t = np.linspace(0, math.tau, 101)
                p = np.column_stack((np.cos(t), np.sin(t), t * 0))
                self.tracks[o["name"]] = [
                    o["xyz"]
                    + (np.roll(p, i, axis=1) * [1, 0.87, 0.75])
                    @ unit_axes(o)
                    * o["scale"]
                    * 0.5
                    for i in range(3)
                ]

    def build(self):
        a = self.a
        r = a.renderer
        self.level = r.level
        total = (20000, 60000, 150000)[r.level]
        self.scales = [450 * M, 4700 * M, R]
        for j, rad in enumerate(self.scales):
            data = web(total // 3 + int(j < total % 3), 374 + j)
            for o in self.rows:
                if o["category"] != "Voids" or o["name"] == "KBC Void":
                    continue
                d = data[:, :3] - (o["xyz"] - SUN) / rad
                ratio = np.linalg.norm(d, axis=1) * rad / o["scale"]
                data[:, 7] *= np.clip((ratio - 0.3) * 4, 0.05, 1)
            r.upload("web" + str(j), data)
        ra, de, z, d = np.array(json.loads((ROOT / "survey.json").read_text())).T
        ra, de = np.radians(ra), np.radians(de)
        pos = (
            np.column_stack(
                [np.cos(ra) * np.cos(de), np.sin(ra) * np.cos(de), np.sin(de)]
            )
            @ EQ.T
        )
        r.upload("survey", points(pos * d[:, None] * M, [1, 0.89, 0.67], 3.25, 0.64))
        g = np.random.default_rng(572)
        v = g.normal(size=((14000, 36000, 65000)[r.level], 3))
        v /= np.linalg.norm(v, axis=1)[:, None]
        # Sample the nine-year WMAP Mollweide image in Galactic coordinates.
        im = pg.image.load(str(ROOT.parent / "assets/textures/wmap.jpg"))
        sky = pg.surfarray.array3d(im)
        lon = np.arctan2(-v[:, 1], -v[:, 0])
        theta = np.arcsin(v[:, 2])
        for _ in range(8):
            theta -= (2 * theta + np.sin(2 * theta) - math.pi * v[:, 2]) / np.maximum(
                0.000001, 2 + 2 * np.cos(2 * theta)
            )
        px = ((0.5 - lon * np.cos(theta) / math.tau) * (im.get_width() - 1)).astype(int)
        py = ((0.5 - 0.5 * np.sin(theta)) * (im.get_height() - 1)).astype(int)
        colors = sky[px, py] / 255.0
        r.upload("plasma", points(v, [1, 0.51, 0.19], g.uniform(18, 30, len(v)), 0.22))
        r.upload("relic", points(v, colors, g.uniform(7, 16, len(v)), 0.35))
        self.tracers = [o for o in self.rows if o["name"] not in (U, W, C, LG)]
        self.batch = points(
            [o["xyz"] for o in self.tracers],
            [
                [1, 0.76, 0.4]
                if o["category"] == "Galaxy clusters"
                else [0.79, 0.86, 1]
                for o in self.tracers
            ],
            9,
            1,
        )
        self.colors = self.batch[:, 3:6].copy()
        tint = np.array(
            [min(1, math.log1p(max(0, o.get("z") or 0)) / 2) for o in self.tracers]
        )[:, None]
        self.tinted = self.colors * (1 - tint) + np.array([1, 0.29, 0.08]) * tint
        self.centers = np.array([o["xyz"] for o in self.tracers])
        self.zooms = np.array([o["zoom"] for o in self.tracers])
        r.upload("beacons", self.batch)

    def draw(self):
        a = self.a
        c = a.cam
        r = a.renderer
        D = c.dist
        if c.mode == "Sky":
            return
        # The large-scale illustration belongs to the visited region.
        # Opening a different article leaves the current view intact.
        o = a.atlas.get(a.location, {})
        if o.get("speculative"):
            a.black_hole.illustrate(
                c, (a.ui.px(a.view[0]), a.ctx.viewport[3]), c.eye-o["xyz"],
                o["illustration"], a.beams.time, r.noise,
            )
            return
        if D < 3.2 * M and not o.get("cosmic") and np.linalg.norm(c.eye) < 4 * M:
            return
        if self.level != r.level:
            self.build()

        def layer(key, eye, alpha, kind=8):
            if alpha <= 0.001:
                return
            r.program["eye"].value = tuple(eye)
            r.draw(key, kind, float(alpha))

        age = self.epoch if a.overlay == "timeline" else 10
        if a.academy.active and a.academy.idx == 14 and a.academy.step < 7:
            age = [0, 1, 2, 3, 4, 6, 8][a.academy.step]
        if self.web and age >= 4:
            r.program["dispersion"].value = 0.12 * ((10 - age) / 6) ** 2
            for j, rad in enumerate(self.scales):
                strength = fade((D / rad - 0.01) / 0.12) * (
                    1 if j == 2 else 1 - fade((D / rad - 2) / 6)
                )
                layer(
                    "web" + str(j),
                    (c.eye - SUN) / rad,
                    strength
                    * (0.16 + 0.84 * (age / 10) ** 2)
                    * (2.1, 1.38, 0.83)[r.level],
                    9 if self.red else 8,
                )
            r.program["dispersion"].value = 0
        if age >= 8:
            layer(
                "survey",
                c.eye - SUN,
                fade((D - 4 * M) / (40 * M))
                * (1 - fade((D - 500 * M) / (1500 * M)))
                * 0.62,
            )
        if age < 2:
            layer(
                "plasma",
                (c.eye - SUN) / (45300 * M),
                (0.95, 0.63)[age] * (2, 1, 0.55)[r.level],
            )
        if age >= 2:
            layer(
                "relic",
                (c.eye - SUN) / (45300 * M),
                1
                if a.location == "CMB Cold Spot"
                else fade((D - 31e9) / 60e9)
                * (0.96 if a.location == C or age < 4 else 0.24),
            )
        if age >= 6:
            self.batch[:, :3] = self.centers - c.eye
            self.batch[:, 3:6] = self.tinted if self.red else self.colors
            v = np.linalg.norm(self.batch[:, :3], axis=1)
            self.batch[:, 7] = np.clip(7 - v / D, 0, 1) * np.clip(
                (v / self.zooms - 1.3) / 4, 0, 1
            )
            if not self.voids:
                for i, t in enumerate(self.tracers):
                    if t["category"] == "Voids":
                        self.batch[i, 7] = 0
            r.clouds["beacons"][1].write(self.batch)
            layer("beacons", (0, 0, 0), 1)
        if (
            o.get("cosmic")
            and a.location not in (U, W, C, LG, "CMB Cold Spot")
            and o["category"] != "Black holes"
            and not o.get("bh")
            and age >= 6
        ):
            delta = c.eye - o["xyz"]
            ratio = np.linalg.norm(delta) / o["zoom"]
            if ratio < 16 and not historical(o):
                key = (a.location, r.level)
                if self.focus != key:
                    r.upload("region", detail(o, r.level))
                    self.focus = key
                layer("region", delta, 1 - fade((ratio - 5) / 11))
        r.program["eye"].value = tuple(c.eye)
        if (
            o.get("category") != "Black holes"
            and o.get("bh")
            and np.linalg.norm(c.eye - o["xyz"]) < 130
        ):
            local = copy(c)
            local.eye = c.eye - o["xyz"]
            a.black_hole.render(
                local,
                (a.ui.px(a.view[0]), a.ctx.viewport[3]),
                a.beams.time, o["name"], a.renderer.noise,
            )

    def labels(self):
        a = self.a
        c = a.cam
        u = a.ui
        D = c.dist
        if (
            c.mode == "Sky"
            or a.overlay == "timeline"
            or (a.academy.active and a.academy.idx == 14 and a.academy.step < 5)
        ):
            return
        w, h = a.view
        if D > 3 * M:
            xy, z = c.project(self.xyz, a.view)
            used = []
            order = np.argsort(np.linalg.norm(self.xyz - c.pos, axis=1))
            if a.selected:
                order = sorted(
                    order, key=lambda i: self.rows[i].get("parent") != a.selected
                )
            for i in order:
                o = self.rows[i]
                n = o["name"]
                k = o["category"]
                if (
                    n in (U, W, C, LG)
                    or k == "Black holes"
                    or (k == "Voids" and not self.voids)
                ):
                    continue
                if not 0.04 * D < z[i] < 5 * D:
                    continue
                if k == "Voids" and 0.28 < o["scale"] / D < 1.7 and n != a.selected:
                    a.paths(self.tracks[n], (139, 186, 233, 65))
                x, y = map(int, xy[i])
                if not 10 < x < w - 10 or not 140 < y < h - 110 or n == a.selected:
                    continue
                a.markers.hits.append((pg.Rect(x - 7, y - 7, 14, 14), n))
                if not self.names or len(used) >= 10:
                    continue
                rect = pg.Rect(x + 8, y - 11, min(187, 18 + len(n) * 8), 23)
                if rect.right > w or rect.inflate(12, 16).collidelist(used) >= 0:
                    continue
                used.append(rect)
                u.box(rect, (6, 8, 15, 215), None)
                u.centered(rect, n, 13, padding=8)
                a.markers.hits.append((rect, n))
        o = a.atlas.get(a.selected, {})
        if D > 48e9:
            radius = round(c.focal(h) * R / math.sqrt(max(R * R * 0.01, D * D - R * R)))
            p, z = c.project(SUN, a.view)
            if z > R and max(abs(p)) < 5000:
                u.circle((164, 201, 255, 126), p, radius, 1)
        if not o.get("cosmic"):
            return
        if a.selected in self.tracks and self.voids:
            a.paths(self.tracks[a.selected], (175, 206, 255, 174))
        elif o["category"] == "Cosmic web" and a.selected not in (U, W, C, LG):
            a.paths(
                [
                    o["xyz"]
                    + trace(o, np.linspace(0, 1, 150)) @ unit_axes(o) * o["scale"]
                ],
                (255, 208, 125, 165),
            )
        if c.flight or D > o["zoom"] * 3:
            return
        p, z = c.project(o["xyz"], a.view)
        if z <= 0 or max(abs(p)) > 4000:
            return
        if self.band and a.selected != "Bullet Cluster":
            if self.band == 1:
                for sign in (-1, 1):
                    v = (c.basis @ unit_axes(o)[0])[:2] * [1, -1]
                    u.line((206, 146, 255), p, p + v * h * 0.28 * sign)
                    u.circle((200, 122, 255, 148), p + v * h * 0.28 * sign, h * 0.055)
            else:
                for i in range(5, 0, -1):
                    u.circle((98, 173, 255, 140 - i * 21), p, i * h * 0.026)
        if a.selected == "Bullet Cluster" and self.band:
            for sign in (-1, 1):
                u.circle((89, 155, 255, 115), p + [sign * w * 0.19, 0], h * 0.095)
                u.circle((255, 93, 111, 140), p + [sign * w * 0.065, 0], h * 0.066)
