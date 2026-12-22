# SPDX-License-Identifier: GPL-3.0-only
"""Hierarchical Kepler orbits and observing tools for local systems."""

import math

import numpy as np

from stellar import AU, RS

TAU = math.tau


def solve(h, days, anomaly):
    """Compose each relative orbit from the outermost barycenter inward."""
    masses = h["masses"]
    pos = {-len(h["pairs"]): np.zeros(3)}
    curves = []
    for i in reversed(range(len(h["pairs"]))):
        l, r, p, e = h["pairs"][i]
        axis = h["pair_axes"][i]
        phase = days / p
        if h["name"] == "PSR B1913+16":
            # Linear period derivative, first order over short timing baselines.
            change = np.clip(-2.4e-12 * phase, -0.001, 0.001)
            phase *= 1 - change / 2
            axis *= (1 + change) ** (2 / 3)
        E = anomaly(e, TAU * (phase % 1) + i * 1.27)
        center = pos[-1 - i]
        x = np.array([axis, 0, 0])
        y = (
            axis
            * math.sqrt(1 - e * e)
            * np.array([0, math.cos(0.23 * i), math.sin(0.23 * i)])
        )
        delta = x * (math.cos(E) - e) + y * math.sin(E)
        velocity = (
            (-x * math.sin(E) + y * math.cos(E)) * TAU / (p * (1 - e * math.cos(E)))
        )
        for j, weight in ((l, -masses[r]), (r, masses[l])):
            f = weight / (masses[l] + masses[r])
            pos[j] = center + delta * f
            curves.append((center, x * f, y * f, e, pos[j], velocity * f, p))
    h["curves"], h["nodes"] = curves, pos
    return pos


def overlap(d, r, s):
    """Fraction of a uniform disk r hidden by disk s."""
    if d >= r + s:
        return 0.0
    if d <= abs(r - s):
        return min(1.0, (s / r) ** 2)
    a = math.acos(np.clip((d * d + r * r - s * s) / (2 * d * r), -1, 1))
    b = math.acos(np.clip((d * d + s * s - r * r) / (2 * d * s), -1, 1))
    return (a + (s / r) ** 2 * b - d * math.sin(a) / r) / math.pi


def lights(stars, point):
    rays = []
    for o in stars:
        v = o["local"] - point
        d = max(1e-12, np.linalg.norm(v))
        radius = o["radius"] / AU / d
        rays.append(
            (v / d, d, radius, radius**2 * (float(o.get("temperature", 0)) / 5772) ** 4)
        )
    result = []
    for v, d, r, power in rays:
        for u, z, s, _ in rays:
            if z < d:
                power *= 1 - overlap(np.linalg.norm(u - v), r, s)
        result.append((v, power))
    norm = max(1e-20, sum(r[3] for r in rays))
    return [(v, w / norm) for v, w in result]


class Lab:
    def __init__(self, systems):
        self.s = systems
        self.a = systems.a
        self.options = {
            "Center": True,
            "Roche lobes": False,
            "Velocity": False,
            "Gravity": False,
        }
        self.open = True
        self.history = []
        self.speed = 0
        self.direction = 1
        self.current = None

    def select(self, o):
        host = self.s.hosts.get(o.get("system"), {})
        if host is not self.current:
            self.current = host if "pairs" in host else None
            self.speed = self.index = 0
            self.direction = 1
            self.history.clear()
            self.open = bool(o.get("pairs"))
        if self.current and o.get("pairs"):
            self.open = True

    def scrub(self, x):
        if not self.current:
            return
        h = self.current
        p = h["pairs"][self.index][2]
        phase = np.clip((x - self.track.left) / self.track.width, 0, 1)
        days = self.s.time + h.get("offset", 0)
        h["offset"] = days - days % p + phase * p - self.s.time
        self.history.clear()
        if self.a.prefs["rate"]:
            self.a.action("SPACE")

    def advance(self, dt):
        h = self.current
        if not h or not self.speed or not self.a.prefs["rate"]:
            return
        p = h["pairs"][self.index][2]
        h["offset"] = (
            h.get("offset", 0)
            + dt * self.direction * p * self.speed / 20
            - dt * self.s.rate
        )

    def action(self, k):
        a, h = self.a, self.current
        if not h:
            return
        if k in self.options:
            self.options[k] ^= True
        elif k == "Panel":
            self.open = not self.open
        elif k in ("Faster", "Slower", "Reverse", "Play"):
            if not a.prefs["rate"]:
                a.action("SPACE")
            self.direction = (
                -1 if k == "Reverse" else 1 if k == "Play" else self.direction
            )
            self.speed = max(
                0.125,
                min(4, (self.speed or 1) * {"Faster": 2, "Slower": 0.5}.get(k, 1)),
            )
        elif k == "Reset":
            h["offset"] = -self.s.time
            self.history.clear()
            self.speed = 0
            self.direction = 1
            if a.prefs["rate"]:
                a.action("SPACE")
        elif k == "Clock":
            self.speed = 0
        elif k == "Edge":
            a.cam.yaw = 0
            a.cam.pitch = 0.23 * self.index
        elif k == "System":
            a.choose(h["name"], True)
        elif isinstance(k, int):
            if k < 0:
                self.index = -k - 1
                self.history.clear()
                a.choose(h["name"], True)
            else:
                a.choose(h["members"][k], True)

    def guides(self, h, origin):
        a = self.a
        if not a.show or h is not self.current:
            return
        t = np.linspace(0, TAU, 161)[:, None]

        def draw(curve, col):
            a.paths([origin + curve * AU], col)

        for c, x, y, e, q, v, p in h["curves"]:
            scale = a.cam.dist / AU / np.linalg.norm(x)
            if not 0.25 < scale < 70:
                continue
            if a.prefs["paths"]:
                draw(c + x * (np.cos(t) - e) + y * np.sin(t), (147, 193, 233, 131))
            if self.options["Velocity"]:
                tip = q + v * p * 0.045
                side = np.cross(v, [0, 0, 1]) * p * 0.006
                base = tip - v * p * 0.01
                draw(
                    np.array([q, tip, base + side, tip, base - side]),
                    (102, 255, 203, 235),
                )
        i = self.index
        c = h["nodes"][-i - 1]
        l, r, _, _ = h["pairs"][i]
        d = h["nodes"][r] - h["nodes"][l]
        length = np.linalg.norm(d)
        if a.cam.dist / AU < length * 0.15:
            return
        if self.options["Center"]:
            xy, z = a.cam.project(origin + c * AU, a.view)
            if z > 0 and max(abs(xy)) < 10000:
                a.ui.circle((255, 206, 117), xy, 6, 1)
                a.ui.circle((255, 206, 117), xy, 2)
        if self.options["Roche lobes"]:
            side = np.cross([0, 0, 1], d)
            side *= length / np.linalg.norm(side)
            for j, k in ((l, r), (r, l)):
                u = (h["masses"][j] / h["masses"][k]) ** (1 / 3)
                radius = 0.49 * u * u / (0.6 * u * u + math.log1p(u))
                along = d if j == l else -d
                draw(
                    h["nodes"][j]
                    + radius
                    * (
                        along * (np.cos(t) + 0.28 * np.maximum(0, np.cos(t)) ** 8)
                        + side * np.sin(t)
                    ),
                    (255, 164, 105, 200),
                )
        if self.options["Gravity"]:
            grid = np.mgrid[-5:6, -4:5].reshape(2, -1).T
            pts = c + np.column_stack((grid, np.zeros(len(grid)))) * length * 0.19
            g = np.zeros_like(pts)
            for j in range(len(h["members"])):
                v = h["nodes"][j] - pts
                g += (
                    h["masses"][j]
                    * v
                    / np.maximum(1e-14, np.linalg.norm(v, axis=1)[:, None]) ** 3
                )
            step = (
                g
                / np.maximum(1e-14, np.linalg.norm(g, axis=1)[:, None])
                * length
                * 0.052
            )
            wing = np.cross(step, [0, 0, 1]) * 0.22
            for p, v, w in zip(pts, step, wing):
                draw(
                    np.array([p, p + v, p + 0.7 * v + w, p + v, p + 0.7 * v - w]),
                    (142, 179, 255, 138),
                )

    def panel(self):
        a, h = self.a, self.current
        self.s.positions(h["name"])
        u = a.ui
        w = min(374, u.w * 2 // 5)
        x = u.w - w - 18
        u.panel = u.box((x, 82, w, u.h - 170), (11, 15, 23, 237), (65, 73, 85))
        u.actions.append((u.panel, "none"))
        u.maxscroll = 0
        x += 14
        w -= 28
        y = 96
        step = min(36, (u.h - 213) // (17 if len(h["members"]) > 4 else 16))

        def row(*items):
            nonlocal y
            for j, (name, k, on) in enumerate(items):
                b = w // len(items)
                cmd = k if k in ("P", "SPACE", "close") else ("binary", k)
                u.button((x + j * b, y, b - 4, step - 4), name, cmd, on, 13)
            y += step

        def label(s, right="", gold=False):
            nonlocal y
            u.label(
                s,
                x,
                y + step // 2,
                15,
                (255, 210, 148) if gold else (239, 245, 255),
                True,
                limit=w - 4,
            )
            if right:
                u.label(
                    right,
                    x + w - 5,
                    y + step // 2,
                    14,
                    (184, 208, 236),
                    False,
                    "midright",
                )
            y += step

        label(h["name"], gold=True)
        row(
            ("Article", "Panel", False),
            ("System", "System", False),
            ("Edge-on", "Edge", False),
            ("Close", "close", False),
        )
        for j in range(0, len(h["members"]), 2):
            row(
                *[
                    (n, i, n == a.selected)
                    for i, n in enumerate(h["members"])
                    if j <= i < j + 2
                ]
            )
        if len(h["pairs"]) > 1:
            row(
                *[
                    (f"Pair {i + 1}", -i - 1, i == self.index)
                    for i in range(len(h["pairs"]))
                ]
            )
        l, r, p, e = h["pairs"][self.index]
        delta = h["nodes"][r] - h["nodes"][l]
        label(f"{p:.5g} days" if p < 365 else f"{p / 365.25:.4g} years", f"e = {e:g}")
        label("Separation", f"{np.linalg.norm(delta):.5g} AU")
        label("Mass · Suns", "  /  ".join(f"{h['masses'][j]:g}" for j in (l, r)))

        def radius(j):
            return (
                f"{a.atlas[h['members'][j]]['radius'] / AU / RS:.3g}"
                if j >= 0
                else "group"
            )

        label("Radius · solar", radius(l) + "  /  " + radius(r))
        row(
            ("Paths", "P", a.prefs["paths"]),
            ("Center", "Center", self.options["Center"]),
            ("Roche lobes", "Roche lobes", self.options["Roche lobes"]),
        )
        row(
            ("Velocity", "Velocity", self.options["Velocity"]),
            ("Gravity", "Gravity", self.options["Gravity"]),
            ("Reset", "Reset", False),
        )
        row(
            ("Reverse", "Reverse", self.direction < 0),
            ("Pause" if a.prefs["rate"] else "Resume", "SPACE", not a.prefs["rate"]),
            ("Play", "Play", self.direction > 0 and bool(self.speed)),
        )
        row(
            ("Slower", "Slower", False),
            (
                "Atlas clock" if not self.speed else f"{20 / self.speed:g} s / orbit",
                "Clock",
                not self.speed,
            ),
            ("Faster", "Faster", False),
        )
        phase = ((self.s.time + h.get("offset", 0)) / p) % 1
        self.track = u.box((x, y + 4, w - 5, step - 8), (14, 20, 28), None)
        u.line((108, 133, 162), self.track.midleft, self.track.midright)
        u.circle((255, 205, 124), (x + phase * self.track.width, self.track.centery), 5)
        u.actions.append((self.track, "binary-phase"))
        y += step
        if l >= 0 and r >= 0:
            stars = [a.atlas[h["members"][j]] for j in (l, r)]
            back, front = stars if delta @ a.cam.forward < 0 else stars[::-1]
            flux = lambda o: o["radius"] ** 2 * float(o.get("temperature", 0)) ** 4
            loss = overlap(
                np.linalg.norm(a.cam.basis[:2] @ delta) * AU,
                back["radius"],
                front["radius"],
            )
            brightness = 1 - loss * flux(back) / max(1e-50, flux(front) + flux(back))
            if a.prefs["rate"] or not self.history:
                self.history = (self.history + [brightness])[-150:]
            label("Pair light · model", f"{brightness * 100:.1f}%")
            height = min(65, u.panel.bottom - y - 12)
            if height > 5:
                u.line((70, 80, 93), (x, y + height), (x + w, y + height))
                if len(self.history) > 1:
                    u.aalines(
                        (255, 206, 124),
                        False,
                        [
                            (x + i * w / 150, y + (1 - f) * height)
                            for i, f in enumerate(self.history)
                        ],
                    )
