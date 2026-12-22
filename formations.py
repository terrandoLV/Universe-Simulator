# SPDX-License-Identifier: GPL-3.0-only
"""Seeded, illustrative 3-D models in units of the formation's radius."""

import zlib

import numpy as np

from galaxy import points

TAU = 2 * np.pi
BLUE = [0.12, 0.44, 1.0]
AQUA = [0.08, 0.87, 0.96]
RED = [1.0, 0.075, 0.115]
GOLD = [1.0, 0.46, 0.13]
ROSE = [1.0, 0.18, 0.45]
VIOLET = [0.39, 0.16, 0.95]


def mix(a, b, t):
    return np.asarray(a) + (np.asarray(b) - a) * np.asarray(t)[..., None]


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def polar(a, r, h):
    return np.column_stack([r * np.cos(a), r * np.sin(a), h])


class Model:
    def __init__(self, o, level):
        self.name = o["name"]
        self.g = np.random.default_rng(zlib.crc32(self.name.encode()))
        self.N = (3100, 7200, 12500)[level]
        self.buffers = {"veil": [], "shade": [], "embers": []}

    def gas(self, p, c, d, b, shadow=False):
        self.buffers["shade" if shadow else "veil"].append(points(p, c, d, b))

    def stars(self, p, c, d, b):
        self.buffers["embers"].append(points(p, c, d, b))

    def cloud(self, center, spread, c, n, diameter, brightness):
        p = self.g.normal(size=(n, 3)) * spread + center
        self.gas(p, c, diameter, brightness / n)

    def strands(self, paths, color, width, energy):
        # Two scales of emission along each ridge give the strands a diffuse envelope.
        p = paths.reshape(-1, 3)
        p = p + self.g.normal(0, width * 0.095, p.shape)
        self.gas(p, color, width, energy / len(p))
        self.gas(p[::3], color, width * 3.4, energy * 0.32 / len(p))

    def remnant(self):
        g = self.g
        n = self.N
        name = self.name
        crab = name == "Crab Nebula"
        veil = name == "Cygnus Loop"
        axes = np.array([0.79, 1.04, 0.76] if crab else [1, 0.96, 0.95])

        def shell(p):
            x, y, z = p.T
            ripple = np.sin(x * 11 + y * 3) * np.cos(z * 8 - y * 7) + 0.45 * np.cos(
                y * 26 + x * 18 + z * 6
            )
            return p * axes * (1 + 0.045 * ripple[:, None])

        v = unit(g.normal(size=(n, 3)))
        r = g.normal(0.92, 0.022, n)
        if crab:
            self.cloud(0, [0.27, 0.36, 0.22], BLUE, n // 4, 0.34, 25)
            self.cloud(0, 0.14, AQUA, n // 8, 0.26, 6)
        elif not veil:
            brightness = np.ones(n)
            if name == "SN 1006":
                brightness = 0.08 + 2 * v[:, 0] ** 4
            self.gas(shell(v) * r[:, None], BLUE, 0.122, brightness * 285 / n)
            self.gas(shell(v) * g.uniform(0.56, 0.86, (n, 1)), RED, 0.155, 172 / n)
        # Curved arcs on a corrugated surface trace the broken shock fronts.
        count = 115 if crab else 64
        m = n // count
        base = unit(g.normal(size=(count, 3)))
        tangent = unit(np.cross(base, g.normal(size=base.shape)))
        t = np.linspace(-1, 1, m)[None, :, None]
        a = t * g.uniform(0.19, 0.82, (count, 1, 1))
        path = base[:, None, :] * np.cos(a) + tangent[:, None, :] * np.sin(a)
        path += np.cross(base, tangent)[:, None, :] * (
            0.033 * np.sin(7 * t + base[:, None, :1]) + 0.013 * np.cos(t * 18)
        )
        path = shell(unit(path.reshape(-1, 3))).reshape(count, m, 3)
        if veil:
            path = path[abs(base[:, 0]) > 0.42]
            # Faint parallel sheets connect the brighter wisps at the limb.
            for side, hue in [(-1, AQUA), (1, ROSE)]:
                phase = g.uniform(-1.15, 1.15, n)
                depth = g.normal(0, 0.12, n)
                rim = 0.93 + 0.03 * np.sin(phase * 13) + 0.045 * np.sin(phase * 6)
                rim += 0.10 * depth + g.normal(0, 0.023, n)
                sheet = polar(phase, rim, depth)
                sheet[:, 0] *= side
                self.gas(sheet, hue, 0.052, 92 / n)
                self.gas(sheet[::2], BLUE, 0.14, 48 / n)
        radii = g.uniform(0.48 if crab else 0.66, 0.92, (len(path), 1, 1))
        for i, col in enumerate(
            [GOLD, RED, AQUA]
            if crab
            else [AQUA, ROSE, BLUE]
            if veil
            else [GOLD, RED, AQUA]
        ):
            part = path[i::3] * radii[i::3]
            if i == 2 and not crab:
                part = path[i::3] * 0.99
            if name == "Cassiopeia A" and i == 1:
                col = VIOLET
            self.strands(part, col, 0.042 if crab else 0.032, [248, 310, 145][i])
        if crab:
            self.stars([[0, 0, 0]], [0.75, 0.93, 1], 19, 1)

    def rings(self):
        n = self.N
        g = self.g
        name = self.name
        sn = name == "SN 1987A"
        cat = name == "Cat's Eye Nebula"
        a = g.random(n) * TAU
        r = 0.73 + 0.025 * np.sin(9 * a) + 0.018 * np.sin(16 * a)
        h = g.normal(0, 0.16, n)
        p = polar(a, r + g.normal(0, 0.06, n), h)
        if sn:
            for side in [-1, 1]:
                self.strands(
                    polar(a, 0.84 + side * 0.105 * np.sin(a), 0.63 * side + 0 * a),
                    ROSE,
                    0.036,
                    130,
                )
            knots = polar(np.arange(27) * TAU / 27, 0.47, np.zeros(27))
            self.gas(knots, GOLD, 0.135, 0.97)
            self.strands(
                polar(a, 0.46 + g.normal(0, 0.013, n), 0.012 * np.sin(4 * a)),
                ROSE,
                0.066,
                215,
            )
            self.cloud(0, [0.07, 0.09, 0.13], BLUE, n // 8, 0.13, 42)
            return
        self.cloud(0, [0.29, 0.29, 0.17], BLUE, n // 5, 0.42, 12)
        self.gas(
            p,
            mix(
                AQUA, GOLD, np.clip((np.linalg.norm(p[:, :2], axis=1) - 0.66) * 8, 0, 1)
            ),
            0.14,
            245 / n,
        )
        for i in range(3):
            radius = [0.51, 0.66, 0.9][i]
            if cat:
                radius *= 0.83 + 0.18 * np.sin(2 * a + i)
            if name == "Helix Nebula":
                radius += 0.08 * np.sin(a + i * 2)
            q = polar(
                a,
                radius + 0.018 * np.cos(31 * a) + 0.014 * np.sin(13 * a),
                0.11 * np.sin(2 * a + i),
            )
            q += g.normal(0, 0.027, q.shape)
            self.strands(q, [AQUA, BLUE, ROSE][i], 0.056, 109)
        self.stars([[0, 0, 0]], [0.83, 0.94, 1], 19, 1.1)

    def sculpt(self):
        g, n, name = self.g, self.N, self.name
        a = g.random(n) * TAU
        z = g.uniform(-1, 1, n)
        if name == "Necklace Nebula":
            self.strands(polar(a, 0.7 + 0.02 * z, 0.04 * z), AQUA, 0.1, 100)
            for p in polar(np.arange(14) * TAU / 14, 0.7, np.zeros(14)):
                self.cloud(p, 0.045, GOLD, n // 25, 0.14, 1.4)
        elif name in ("Barnard 68", "Thackeray's Globules"):
            self.cloud([0, 0, -0.45], [0.68, 0.54, 0.11], ROSE, n, 0.27, 58)
            self.stars(
                g.normal(size=(n // 4, 3)) * [0.85, 0.67, 0.04] - [0, 0, 0.52],
                AQUA,
                3,
                0.74,
            )
            centers = (
                [[0, 0, 0]]
                if name == "Barnard 68"
                else [
                    [-0.34, 0.27, 0],
                    [0.28, -0.1, 0],
                    [0.61, 0.3, 0],
                    [-0.2, -0.4, 0],
                ]
            )
            for i, p in enumerate(centers):
                q = (
                    g.normal(size=(n // len(centers), 3))
                    * [0.24, 0.19, 0.14]
                    / (1 + i * 0.54)
                    + p
                )
                self.gas(q, [0.009, 0.005, 0.014], 0.18, 0.26, True)
        elif name == "Zeta Ophiuchi bow shock":
            p = polar(a, abs(z), 0.42 - z * z)
            self.strands(p[:, [0, 2, 1]], RED, 0.14, 310)
        elif name == "M1-67":
            self.gas(
                unit(g.normal(size=(n, 3))) * (0.74 + 0.11 * z[:, None]),
                ROSE,
                0.19,
                260 / n,
            )
            for p in unit(g.normal(size=(45, 3))) * 0.75:
                self.cloud(p, 0.034, GOLD, 40, 0.13, 0.36)
        else:
            r = {
                "Hourglass Nebula": 0.075 + 0.62 * z * z,
                "Homunculus Nebula": 0.48 * np.sqrt(1 - (2 * abs(z) - 1) ** 2),
                "Boomerang Nebula": 0.45 * abs(z) ** 0.65,
                "Herbig–Haro 24": 0.02 + 0.024 * np.sin(z * 25),
                "Red Rectangle Nebula": 0.63 * abs(z),
            }[name]
            p = polar(a, r + g.normal(0, 0.017, n), z)[:, [0, 2, 1]]
            if name == "Red Rectangle Nebula":
                p[:, 2] *= 0.23
                p[:, 1] = np.round(z * 12) / 12
            if name == "Homunculus Nebula":
                self.gas(
                    polar(a, g.random(n) * 0.86, z * 0.04)[:, [0, 2, 1]],
                    GOLD,
                    0.08,
                    72 / n,
                )
            cool = name in ("Boomerang Nebula", "Herbig–Haro 24")
            self.gas(
                p,
                mix(AQUA if cool else GOLD, BLUE if cool else RED, abs(z)),
                0.12,
                235 / n,
            )
            self.gas(p * 0.83, VIOLET, 0.19, 62 / n)
        if name not in ("Barnard 68", "Thackeray's Globules"):
            self.stars([[0, 0, 0]], [1, 0.92, 0.78], 20, 1)

    def bipolar(self):
        g = self.g
        n = self.N
        t = g.uniform(-1, 1, n)
        a = g.random(n) * TAU
        r = 0.08 + abs(t) ** 0.85 * 0.54
        if self.name == "Dumbbell Nebula":
            r = 0.24 + 0.22 * np.sin(abs(t) * 2.7)
        r *= 1 + 0.12 * np.sin(9 * a + 0.7 * t) + g.normal(0, 0.055, n)
        p = polar(a, r, t * 1.04)[:, [2, 0, 1]]
        self.gas(p, mix(BLUE, GOLD, np.clip(abs(t) * 1.5, 0, 1)), 0.12, 340 / n)
        self.gas(p * [1, 0.66, 0.65], mix(AQUA, ROSE, abs(t)), 0.14, 95 / n)
        self.cloud(0, 0.1, GOLD, 180, 0.24, 3)
        self.stars([[0, 0, 0]], [1, 0.94, 0.87], 19, 1)

    def pillars(self):
        g = self.g
        n = self.N
        name = self.name
        self.cloud(
            [0, 0.15, 0.16],
            [0.49, 0.42, 0.22],
            AQUA if name == "Pillars of Creation" else ROSE,
            n // 6,
            0.5,
            55,
        )
        columns = (
            [(-0.38, 0.78), (0.04, 0.48), (0.38, 0.18)]
            if name == "Pillars of Creation"
            else [(0, 0.6)]
        )
        for x, top in columns:
            t = g.random(n // len(columns))
            a = g.uniform(0, TAU, len(t))
            width = (
                0.075
                + 0.18 * t**2
                + 0.025 * np.sin(t * 19)
                + 0.055 * np.exp(-(((t - 0.09) * 14) ** 2))
            )
            if len(columns) == 1:
                width *= 1.6
            y = top - (top + 0.96) * t
            bend = 0.17 * t + 0.05 * np.sin(10 * t)
            if name == "Horsehead Nebula":
                bend -= 0.36 * np.exp(-(((t - 0.14) * 9) ** 2))
            # Eroded rims and wisps break up the edges of dusty columns.
            width *= 1 + 0.19 * np.sin(33 * t + 3 * a) + 0.09 * np.sin(73 * t - 7 * a)
            bend += 0.028 * np.cos(t * 28 + 12 * x) + 0.017 * np.sin(t * 57 + x * 7)
            if name == "Horsehead Nebula":
                bend -= 0.16 * np.exp(-(((t - 0.18) * 13) ** 2))
                width *= 0.82 + 0.48 * t
                y += 0.12 * np.maximum(0, np.cos(a)) ** 8 * np.exp(-12 * t)
            p = np.column_stack(
                [x + bend + width * np.cos(a), y, width * np.sin(a) - 0.12]
            )
            p += g.normal(0, 0.014, p.shape)
            self.gas(p, GOLD, 0.104, 230 / n)
            p[:, 0] += 0.044
            p[:, 1] -= 0.055
            self.gas(p, [0.039, 0.018, 0.032], 0.14, 500 / n, True)
            self.gas(p[::3], [0.35, 0.12, 0.055], 0.092, 210 / n, True)
            self.gas(p[::4], ROSE, 0.045, 140 / n)
        self.stars(
            g.normal(0, 0.53, (n // 54, 3)),
            [1, 0.91, 0.69],
            g.uniform(2, 9, n // 54),
            0.65,
        )

    def cloudscape(self):
        g = self.g
        n = self.N
        name = self.name
        reflection = name == "Witch Head Nebula"
        ring = name in ("Rosette Nebula", "Bubble Nebula")
        stretch = [1.21, 0.42, 0.54] if name == "California Nebula" else [1, 0.87, 0.68]
        # Nested knots give each cloud coherent large and small structure.
        parent = g.normal(size=(26, 3)) * 0.36
        if ring:
            a = np.linspace(0, TAU, len(parent), endpoint=False)
            parent = polar(a, 0.72 + 0.08 * np.sin(a * 5), 0.16 * np.cos(3 * a))
        if name == "Trifid Nebula":
            a = np.arange(len(parent)) % 3 * TAU / 3
            parent = parent * 0.4 + polar(a, 0.46, a * 0)
        if name in ("Heart Nebula", "Soul Nebula"):
            parent[:, 0] += np.sign(parent[:, 0]) * 0.24
        knots = parent[g.integers(len(parent), size=250)] + g.normal(0, 0.128, (250, 3))
        ids = g.integers(len(knots), size=n)
        p = (
            knots[ids] + g.normal(size=(n, 3)) * (0.02 + 0.16 * g.random((n, 1)) ** 2)
        ) * stretch
        d = np.linalg.norm(p, axis=1)
        color = mix(
            BLUE if reflection else RED,
            AQUA if reflection else VIOLET,
            np.clip(0.42 + p[:, 0] * 0.62 + p[:, 2] * 0.3, 0, 1),
        )
        self.gas(p, color, g.uniform(0.063, 0.178, n), 255 / n)
        self.gas(p[::6], color[::6], 0.39, 74 / n)
        self.cloud(0, 0.21, BLUE, n // 8, 0.36, 8 if ring else 12)
        if not ring:
            self.cloud(parent[0] * stretch, 0.087, AQUA, n // 10, 0.19, 10)
        for j in range(3):
            a = g.uniform(0, TAU, n // 3)
            radius = (
                (0.7 if ring else 0.32 + 0.12 * j)
                + 0.079 * np.sin(3 * a + j)
                + 0.032 * np.sin(11 * a)
            )
            q = polar(a, radius, 0.21 * np.sin(2 * a + j)) + g.normal(
                0, 0.023, (len(a), 3)
            )
            if not ring:
                q += parent[j] * 0.65
            self.strands(
                q * stretch, BLUE if reflection else [ROSE, GOLD, VIOLET][j], 0.06, 78
            )
        self.gas(
            p[(d > 0.4) & (p[:, 1] < 0)][::4],
            [0.025, 0.011, 0.043],
            0.19,
            270 / n,
            True,
        )
        self.stars(
            g.normal(0, 0.32, (n // 44, 3)),
            [0.72, 0.85, 1],
            g.uniform(2, 9, n // 44),
            0.78,
        )

    def cluster(self, kind):
        n = self.N
        g = self.g
        globe = kind == "Globular cluster"
        if not globe:
            n //= 4
        radius = g.random(n) ** (1.52 if globe else 0.69)
        q = unit(g.normal(size=(n, 3))) * radius[:, None]
        if not globe:
            q += g.normal(0, 0.15, (10, 3))[np.arange(n) % 10]
            if self.name == "Double Cluster":
                q = q * 0.52 + g.choice([-1, 1], (n, 1)) * [0.49, 0, 0]
        colors = mix(
            [0.39, 0.63, 1], [1, 0.75, 0.42], g.random(n) ** (1 if globe else 3)
        )
        widths = g.uniform(1.5, 4.6, n)
        widths[:36] = g.uniform(8, 19, 36)
        self.stars(q, colors, widths, g.uniform(0.24, 0.96, n) * np.sqrt(7200 / self.N))
        if globe:
            self.cloud(0, 0.17, [1, 0.78, 0.55], 260, 0.37, 4)
        else:
            self.gas(q[:28], BLUE, 0.38, 0.28)


def historical(o):
    return o["category"] == "Events" and o["name"].startswith("SN ")


def build(o, level):
    m = Model(o, level)
    name = m.name
    kind = o["classification"]
    tilt = 0.26
    if o.get("sculpt"):
        m.sculpt()
    elif o["category"] == "Star clusters":
        m.cluster(kind)
    elif name in ("Ring Nebula", "Helix Nebula", "Cat's Eye Nebula", "SN 1987A"):
        m.rings()
        tilt = 0.94 if name == "SN 1987A" else 0.55
    elif name in ("Dumbbell Nebula", "Butterfly Nebula"):
        m.bipolar()
    elif name in ("Pillars of Creation", "Horsehead Nebula", "Elephant's Trunk Nebula"):
        m.pillars()
    elif kind == "Supernova remnant" or name == "Crab Nebula" or historical(o):
        m.remnant()
    else:
        m.cloudscape()
    # Keep a fixed orientation in world space while the observer orbits.
    roll = (
        0.06
        if name in ("Pillars of Creation", "Horsehead Nebula")
        else m.g.uniform(-0.7, 0.7)
    )
    s, c = np.sin(roll), np.cos(roll)
    t = 0.59 + tilt
    matrix = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) @ np.array(
        [[1, 0, 0], [0, np.sin(t), np.cos(t)], [0, np.cos(t), -np.sin(t)]]
    )
    result = {}
    for key, batches in m.buffers.items():
        if batches:
            data = np.concatenate(batches)
            data[:, :3] = data[:, :3] @ matrix
            result[key] = data
    return result


def nearby(a, names):
    for name in names:
        o = a.atlas[name]
        radius = o["span"] * 0.5 if "span" in o else o["zoom"] / 4.7
        offset = a.cam.eye - o["xyz"]
        if offset @ offset < (42 * radius) ** 2:
            delta = offset / radius
            yield name, delta, min(1.0, (42 - np.linalg.norm(delta)) / 22)


def draw_model(a, name, delta, blend):
    r = a.renderer
    if name not in r.formation_models:
        layers = {}
        for layer, data in build(a.atlas[name], r.level).items():
            r.upload(layer, data, storage=layers)
        r.formation_models[name] = layers
    layers = r.formation_models[name]
    r.program["eye"].value = tuple(delta)
    for layer in layers:
        r.draw(
            layer,
            8 if layer == "embers" else 10,
            blend,
            layer == "shade",
            storage=layers,
        )
    r.program["eye"].value = tuple(a.cam.eye)


def draw_nebulae(a):
    r = a.renderer
    blends = {}
    for name, delta, blend in nearby(a, r.nebula_names):
        draw_model(a, name, delta, blend)
        blends[name] = blend

    # Instanced quads share a single draw. Update only changed spans, always
    # starting from the original opacity so repeated fades never accumulate.
    for name in blends.keys() | r.nebula_blends.keys():
        blend = blends.get(name, 0)
        if blend != r.nebula_blends.get(name, 0):
            start, end = r.ranges[name]
            data = r.nebula_proxies[start:end].copy()
            data[:, 7] *= 1 - blend
            r.clouds["nebulae"][1].write(data, offset=start * data.strides[0])
    r.nebula_blends = blends
    r.draw("nebulae", 7)
    r.draw("opaque", 7, 1 - blends.get("Horsehead Nebula", 0), True)


def draw_events(a):
    for model in nearby(a, a.renderer.event_names):
        draw_model(a, *model)


def draw_clusters(a):
    r = a.renderer
    cursor = 0
    for name, delta, blend in nearby(a, r.cluster_names):
        start, end = r.ranges[name]
        if start > cursor:
            r.draw("clusters", 3, first=cursor, count=start - cursor)
        if blend < 1:
            r.draw("clusters", 3, 1 - blend, first=start, count=end - start)
        cursor = end
        draw_model(a, name, delta, blend)
    remaining = r.clouds["clusters"][1].size // 32 - cursor
    if remaining:
        r.draw("clusters", 3, first=cursor, count=remaining)
