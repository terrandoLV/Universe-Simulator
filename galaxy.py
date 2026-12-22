# SPDX-License-Identifier: GPL-3.0-only
"""Cached star and gas samples. World units are light-years."""

import numpy as np

SUN = np.array([26700.0, 0.0, 0.0])
CLOUDS = [
    np.array([1827.63, 134601.39, -88503.28]),
    np.array([-50832.84, 120327.75, -139677.81]),
]
ARMS = [
    "Perseus Arm",
    "Sagittarius-Carina Arm",
    "Scutum-Centaurus Arm",
    "Norma Arm",
    "Orion Spur",
]


def stream_ridge(branch, t):
    """Illustrative tidal filaments in light-years, anchored to the two Clouds."""
    u = np.asarray(t)[:, None]
    v = 1 - u
    p, q, end = (
        ([-24000, 131000, -157000], [-39000, 66000, -180000], [69000, -59000, -149000]),
        ([-19000, 123000, -153000], [-32000, 52000, -172000], [85000, -52000, -141000]),
    )[branch]
    phase = u * [15, 18, 22] + branch * 2.9
    return (v**3 * CLOUDS[branch] + 3*v*v*u*p + 3*v*u*u*q + u**3*end
            + 4*u*v*np.sin(phase)*[3500, 1800, 4200])


def magellanic_gas(level):
    """One instanced batch of diffuse hydrogen, braided wisps and dense knots."""
    batches = []
    density = (0.55, 1, 1.55)[level]
    for branch in range(2):
        for strand in range(6):
            rng = np.random.default_rng(7300 + 10*branch + strand)
            n = int(density * (300 if strand == 0 else 185))
            t = (np.arange(n) + rng.random(n)) / n
            u = t[:, None]
            xyz = stream_ridge(branch, t)
            # Low frequency bends are shared across presets. Smaller clouds
            # trace the strands with independent depth and turbulent scatter.
            phase = strand * 2.4 + branch
            width = (0.65 + 0.6*u) * (1 + 0.24*np.sin(31*u + phase))
            if strand:
                xyz += width * np.sin(u*[21, 29, 26] + phase) * [3900, 2600, 4600]
                xyz += np.sin(u*[78, 85, 101] + phase) * 950
            xyz += rng.normal(size=xyz.shape) * width * (2450 if not strand else 750)
            size = (14200 if not strand else 5100) * rng.uniform(0.65, 1.3, n)
            tint = 0.5 + 0.5*np.sin(18*u + phase)
            rgb = [0.18, 0.55, 0.95] + tint * [0.34, -0.29, 0.05]
            power = (0.032 if not strand else 0.056) / density
            knots = (0.5 + 0.5*np.sin(58*t + phase + 2*np.sin(17*t)))**4
            fade = np.minimum(1, t*18) * np.minimum(1, (1-t)*4)
            batches.append(points(xyz, rgb, size, power * fade * (0.48 + 1.55*knots) * (1 + 1.4*t**3)))
    return np.concatenate(batches)


def spiral(i, t):
    # Variable pitch and a long wavelength ripple break exact rotational symmetry.
    t = np.asarray(t)
    if i == 4:
        a = (t - 0.5) * 0.72
        r = 26700 * np.exp(0.20 * a) + 190 * np.sin(a * 10)
    else:
        r = (11200 + 350 * i) * np.exp(
            t * np.log((50000 - 950 * i) / (11200 + 350 * i))
        )
        a = np.log(r / 31500) / 0.237 + [0, 1.51, 3.22, 4.69][i]
        a += 0.085 * np.sin(2.6 * a + i) + 0.05 * np.sin(6 * a - i)
    return np.stack(
        (r * np.cos(a), r * np.sin(a), 460 * t * t * np.sin(a * 2)), axis=-1
    )


def points(xyz, rgb, size, power):
    n = len(xyz)
    return np.column_stack(
        (
            xyz,
            np.broadcast_to(rgb, (n, 3)),
            np.broadcast_to(size, n),
            np.broadcast_to(power, n),
        )
    ).astype("f4")


def warp_height(p):
    """Smoothly lift opposite sides of the outer stellar and dust disk."""
    radius = np.hypot(p[:, 0], p[:, 1])
    edge = np.clip((radius - 32000) / 20500, 0, 1)
    return 5900 * edge**2 * p[:, 0] / np.maximum(1, radius)


def arm_color(radius):
    """Rose emission near the bar, transitioning through violet to blue."""
    t = np.clip((radius - 12500) / 20500, 0, 1)[:, None]
    return [1, .52, .62] + t * [-.76, -.10, .38] + t*(1-t) * [0, -.28, .72]


def filaments(level):
    """Braided emission ridges sampled at nearly constant physical spacing."""
    layers = []
    for i in range(4):
        grid = np.linspace(0, 1, 1025)
        path = spiral(i, grid)
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        for j in range((3, 4, 5)[level]):
            rng = np.random.default_rng(1290 + 10*i + j)
            step = (550, 410, 320)[level]
            distance = np.arange(0, arc[-1], step)
            t = np.interp(distance, arc, grid)
            p = spiral(i, t)
            radius = np.linalg.norm(p[:, :2], axis=1)
            phase = 3.2*i + 2.4*j
            wave = np.sin(distance/5300 + phase) + .38*np.sin(distance/1570 + phase)
            offset = (0, 1650, -1450, 3100, -2900)[j] + 820*wave
            p[:, :2] *= (1 + offset/radius)[:, None]
            p += rng.normal(size=p.shape) * [230, 230, 145]
            p[:, 2] += warp_height(p)
            knots = (.5 + .5*np.sin(distance/3400 + phase + wave))**3
            fade = np.minimum(1, distance/8500) * np.minimum(1, (arc[-1]-distance)/21000)
            color = arm_color(radius)
            if j % 2:
                color = .52*color + [.38, .42, .48]
            power = (.095 + .19*knots) * fade * step/410 * (1 if j == 0 else .56)
            layers.append(points(p, color, rng.uniform(1850, 3300, len(t)), power))
    # A faint stellar envelope extends above and below the bright disk.
    rng = np.random.default_rng(418)
    halo = rng.normal(size=(260, 3)) * [17400, 17400, 5900]
    layers.append(points(halo, [.24, .46, 1], 19200, .017))
    return np.concatenate(layers)


def generate(level):
    rng = np.random.default_rng(8482)
    rand, normal = rng.random, rng.normal
    n = (15000, 40000, 80000)[level]
    u = rand(n)
    xyz = np.zeros((n, 3))
    cold = np.array(
        [
            [0.73, 0.85, 1],
            [0.85, 0.91, 1],
            [0.9, 0.93, 1],
            [0.96, 0.85, 0.68],
            [1, 0.47, 0.28],
        ]
    )
    warm = np.array(
        [
            [1, 0.84, 0.86],
            [1, 0.91, 0.97],
            [1, 0.85, 0.62],
            [1, 0.98, 0.87],
            [1, 0.39, 0.21],
        ]
    )

    def colors(count, hot=False):
        return (warm if hot else cold)[
            rng.choice(5, count, p=[0.35, 0.28, 0.24, 0.10, 0.03])
        ]

    c = colors(n)
    haze, dust = [], []

    def mist(group, pos, color, size, intensity):
        group.append(points(pos, color, size, intensity))

    for i, (lo, hi) in enumerate(
        zip([0, 0.16, 0.28, 0.44, 0.55], [0.16, 0.28, 0.44, 0.55, 0.583])
    ):
        ix = (u >= lo) & (u < hi)
        k = ix.sum()
        t = rand(k)
        # Scatter associations along a common logarithmic ridge.
        samples = rand(k // 11)
        knots = spiral(i, samples)
        # Outer turns cover more distance per unit of spiral parameter.
        # Spread the diffuse light along the curve while keeping the stellar
        # associations and pink emission regions irregular.
        glow = knots
        envelope = np.ones(len(knots))
        strength = 0.031 * (40000 / n) ** 0.8
        if i < 4:
            grid = np.linspace(0, 1, 513)
            ridge = spiral(i, grid)
            arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ridge, axis=0), axis=1))]
            count = max(len(knots), 220)
            jitter = np.random.default_rng(570 + i).uniform(-0.32, 0.32, count)
            fraction = (np.arange(count) + 0.5 + jitter) / count
            t_glow = np.interp(fraction, 0.5 * (grid + arc / arc[-1]), grid)
            glow = spiral(i, t_glow)

            def taper(t):
                remaining = arc[-1] - np.interp(t, grid, arc)
                fade = np.clip(remaining / 15000, 0, 1)
                return fade**2 * (3 - 2 * fade)

            strength *= len(knots) / count * taper(t_glow)
            envelope = taper(samples)
        p = spiral(i, t)
        p[: k // 2] = knots[rng.integers(0, len(knots), k // 2)]
        w = (0.62 + rand(k) ** 2 * 2.35)[:, None]
        xyz[ix] = p + normal(size=(k, 3)) * w * [1410, 1410, 365]
        widths = rng.uniform(6500, 11500, len(knots))
        mist(
            haze,
            glow,
            arm_color(np.linalg.norm(glow[:, :2], axis=1)),
            np.resize(widths, len(glow)),
            strength,
        )
        mist(
            haze,
            knots[::8],
            [1, 0.146, 0.38],
            rng.uniform(1300, 4800, len(knots[::8])),
            0.174 * envelope[::8],
        )
        lanes = spiral(i, rand(650 if i < 4 else 120))
        lanes[:, :2] *= 0.946
        mist(
            dust,
            lanes + normal(size=lanes.shape) * [400, 400, 135],
            [0.008, 0.004, 0.012],
            rng.uniform(1100, 4300, len(lanes)),
            0.20,
        )
        # Looser associations between ridges soften the edges of the star-forming lanes.
        spread = knots[::2] + normal(size=knots[::2].shape) * [2650, 2650, 320]
        mist(
            haze,
            spread,
            arm_color(np.linalg.norm(spread[:, :2], axis=1)),
            rng.uniform(11200, 18400, len(spread)),
            0.026 * (40000 / n) ** 0.84 * envelope[::2],
        )
    for j, (lo, hi) in enumerate(
        zip(
            [0.583, 0.766, 0.862, 0.94, 0.968, 0.99],
            [0.766, 0.862, 0.94, 0.968, 0.99, 1],
        )
    ):
        ix = (u >= lo) & (u < hi)
        k = ix.sum()
        p = normal(size=(k, 3))
        if j == 0:
            r = rng.beta(1.7, 2, k) * 49500
            a = rand(k) * 6.283
            p = np.column_stack((r * np.cos(a), r * np.sin(a), p[:, 2] * 670))
            inside = np.linalg.norm(p[:, :2], axis=1) < 22000
            rgb = colors(k)
            rgb[inside] = colors(inside.sum(), True)
            c[ix] = rgb
            mist(haze, p[::5], [0.29, 0.34, 0.57], 7800, 0.023 * (40000 / n) ** 0.86)
        if j == 1:
            p *= [7150, 1920, 970]
            x, y = p[:, :2].T.copy()
            p[:, 0], p[:, 1] = 0.89 * x + 0.455 * y, -0.455 * x + 0.89 * y
        if j == 2:
            p *= [3900, 3900, 2250]
            p *= rng.uniform(0.22, 1.4, k)[:, None]
        if j in (1, 2):
            c[ix] = colors(k, True)
            mist(
                haze,
                p[::13],
                [1, 0.78, 0.88],
                rng.uniform(4900, 10700, len(p[::13])),
                0.023 * (40000 / n) ** 0.84,
            )
        if j == 3:
            p *= [33000, 33000, 20500]
        if j >= 4:
            p *= [3900, 2150, 1300] if j == 4 else [1800, 1300, 1100]
            p[:, 2] += 0.4 * p[:, 0]
            p += CLOUDS[j - 4]
            mist(haze, p[::7], [0.38, 0.55, 1], 4200, 0.11 * (40000 / n) ** 0.8)
        xyz[ix] = p
    disk = xyz[u < 0.766]
    xyz[u < 0.766, 2] += warp_height(disk)
    for layer in haze + dust:
        # Leave satellite galaxies and their associated gas unwarped.
        mask = np.abs(layer[:, 2]) < 20000
        layer[mask, 2] += warp_height(layer[mask])
    # Broad, low-opacity light around the central bar and bulge.
    halo = np.random.default_rng(162).normal(size=(175, 3)) * [7400, 6400, 2450]
    mist(haze, halo, [1, .58, .70], 16400, .019)
    lum = rand(n) ** 5
    bright = (0.24 + 0.72 * lum) * [1.14, 1, 0.78][level]
    bright[(u >= 0.766) & (u < 0.94)] *= 0.42
    return (
        points(xyz, c, 1.55 + 4.9 * lum, bright),
        np.concatenate(haze),
        np.concatenate(dust),
    )
