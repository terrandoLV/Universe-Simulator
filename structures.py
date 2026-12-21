# SPDX-License-Identifier: GPL-3.0-only
"""Illustrative 3D structures. All geometry is fixed in galactic coordinates."""
import numpy as np

from galaxy import points, warp_height

# Arrival angles for the individual structure views.
VIEWS = {
    "Smith Cloud": (0.27, 0.55),
    "Sagittarius B2": (0.21, 0.62),
    "Orion Molecular Cloud Complex": (0.16, 0.65),
    "Central Molecular Zone": (-0.21, 0.71),
    "Radcliffe Wave": (-0.44, 0.94),
    "Great Rift": (-0.98, 0.12),
    "Local Bubble": (0.53, 0.42),
    "North Polar Spur": (-0.33, 0.68),
    "Fermi Bubbles": (0.22, 0.05),
    "Gould Belt": (0.16, 0.61),
    "Sagittarius Stellar Stream": (0.52, 0.32),
    "M31 Giant Stellar Stream": (0.11, 0.59),
    "Galactic Warp": (0.12, 0.085),
}

# Large illustrative overlays can overwhelm the parent galaxy or nearby objects.
# Values are opacity multipliers before additive blending, not physical luminosities.
BACKGROUND = {
    "Fermi Bubbles": 0.055,
    "Sagittarius Stellar Stream": 0.055,
    "Magellanic Stream": 0.025,
    "M31 Giant Stellar Stream": 0.04,
    "Galactic Warp": 0.08,
    "Central Molecular Zone": 0.06,
    "Radcliffe Wave": 0.04,
    "Great Rift": 0.045,
    "Local Bubble": 0.055,
    "North Polar Spur": 0.035,
    "Gould Belt": 0.05,
}


def emphasis(name, levels):
    base = BACKGROUND.get(name, 1.0)
    return base + (1 - base) * levels.get(name, 0.0)


BLUE = [0.19, 0.48, 1.0]
PINK = [1.0, 0.23, 0.41]
AMBER = [1.0, 0.58, 0.24]
ICE = [0.22, 0.86, 0.95]


def build(name, a, scale):
    level = a.renderer.level
    rng = np.random.default_rng(681 + list(VIEWS).index(name))
    density = (0.55, 1, 1.55)[level]
    n = int(950 * density)
    t = (np.arange(n) + rng.random(n)) / n
    x = 2*t - 1
    angle = t * 2*np.pi
    sin, cos = np.sin, np.cos
    scatter = rng.standard_normal((n, 3))
    noise = rng.random(n)
    batches = {}

    def xyz(u, v, w):
        return np.column_stack((u, v, w))

    def gas(p, color, radius, power, layer="veil"):
        size = radius * rng.uniform(0.6, 1.3, len(p))
        batches.setdefault(layer, []).append(points(p, color, size, power / density))

    def stars(p, warm=False):
        tint = np.where((noise < (0.68 if warm else 0.18))[:, None],
                        [1, 0.68, 0.34], [0.48, 0.72, 1])
        size = 2.3 + 5.4 * noise**5
        gas(p[::5], AMBER if warm else BLUE, 0.145, 0.115)
        batches["embers"] = [points(p, tint, size, (0.37 + 0.6*noise) / density**0.6)]

    if name in ("Fermi Bubbles", "Local Bubble"):
        # Sample wrinkled shells. Tangent sightlines naturally brighten the rims.
        fermi = name == "Fermi Bubbles"
        u = scatter / np.linalg.norm(scatter, axis=1)[:, None]
        radius = 1 + 0.075*sin(7*u[:, 0])*cos(9*u[:, 2]) + 0.045*noise
        p = u * (radius[:, None] * a.atlas[name]["axes"]) / scale
        if fermi:
            p[:, 2] += np.where(t < 0.5, -12500, 12500) / scale
            gas(p, [0.39, 0.21, 0.95], 0.20, 0.047)
            gas(p[::2], [0.97, 0.24, 0.51], 0.105, 0.043)
        else:
            gas(p, ICE, 0.27, 0.059)
            gas(p[noise > 0.55], BLUE, 0.14, 0.086)
    elif name in ("North Polar Spur", "M31 Giant Stellar Stream"):
        line = a.markers.lines[name][0]
        path = xyz(*(np.interp(t, np.linspace(0, 1, len(line)), col) for col in line.T))
        p = (path - a.atlas[name]["xyz"]) / scale
        if name == "North Polar Spur":
            p += scatter * (0.016 + 0.027*t[:, None])
            gas(p, [0.16, 0.72, 1], 0.139, 0.035*(1-t**3))
            gas(p + [0.04, 0, 0], PINK, 0.07, 0.024*(1-t**2))
        else:
            stars(p + scatter*(0.013 + 0.045*t[:, None]), True)
    elif name == "Galactic Warp":
        r = rng.uniform(36500, 52900, n)
        p = xyz(r*cos(angle), r*sin(angle), scatter[:, 2]*700)
        p[:, 2] += warp_height(p)
        gas(p / scale, [0.28, 0.42, 0.94], 0.115, 0.045)
    elif name == "Gould Belt":
        p = xyz(cos(angle), 0.68*sin(angle), 0.23*sin(angle + 0.5))
        stars(0.85*p + scatter*[0.064, 0.06, 0.035])
    elif name == "Sagittarius Stellar Stream":
        # A tilted orbital arc through the catalog anchor.
        origin = a.atlas[name]["xyz"] / scale
        theta = 1.95*x
        p = (cos(theta)-1)[:, None]*origin + sin(theta)[:, None]*[-0.24, 0.22, 0.62]
        stars(p + scatter*(0.024 + 0.031*abs(x[:, None])), True)
    elif name == "Smith Cloud":
        p = xyz(1.7*t-0.85, 0.19*sin(3*t), -0.2*x)
        p += scatter * (0.048 + 0.13*t[:, None])
        gas(p, ICE, 0.235, 0.062*(1-t)**1.2)
        gas(p[::2], BLUE, 0.135, 0.13*(1-t[::2]))
    else:
        # Long ridges split into finer strands and intermittent bright knots.
        phase = (np.arange(n) % 4) * np.pi/2
        strength = 0.28 + (0.5 + 0.5*sin(43*t + 2*cos(21*t)))**3
        strength *= np.minimum(1, (1-abs(x))*6)
        if name == "Central Molecular Zone":
            p = xyz(0.87*cos(angle), 0.4*sin(angle), 0.115*sin(2*angle))
            colors = AMBER, PINK
        elif name == "Radcliffe Wave":
            p = xyz(x, 0.16*x + 0.065*sin(5*x), 0.125*sin(5*x))
            colors = BLUE, PINK
        elif name == "Great Rift":
            p = xyz(0.66*x, -0.69*x, 0.085*sin(6*x))
            colors = [0.62, 0.32, 0.15], BLUE
        elif name == "Sagittarius B2":
            p = xyz(0.69*x, 0.12*sin(5*x), 0.13*cos(8*x))
            p += scatter * (0.14 - 0.09*abs(x[:, None]))
            strength *= 1.3 - abs(x)
            colors = AMBER, [1, 0.38, 0.21]
        else:
            assert name == "Orion Molecular Cloud Complex"
            p = xyz(0.86*x, 0.17*sin(4*x)+0.1*x, 0.11*sin(5*x+0.8))
            colors = [0.82, 0.12, 0.36], BLUE
        p += xyz(0.025*sin(29*x), 0.069*cos(8*x+phase), 0.06*sin(11*x+phase))
        p += scatter * (0.022 + 0.053*noise[:, None])
        gas(p, colors[0], 0.216, 0.071*strength)
        gas(p[::2], colors[1], 0.115, 0.135*strength[::2])
        dark = name == "Great Rift"
        if dark:
            gas(p, [0.53, 0.36, 0.24], 0.34, 0.028*strength)
        gas(p[::3]*0.96, [0.012, 0.007, 0.016], 0.19 if dark else 0.082,
            (0.74 if dark else 0.27)*strength[::3], "shade")
    return {key: np.concatenate(parts) for key, parts in batches.items()}


def draw(a, models, levels):
    r, eye = a.renderer, a.cam.eye
    for name in VIEWS:
        obj = a.atlas[name]
        scale = obj["zoom"] / 3.3
        offset = eye - obj["xyz"]
        if offset @ offset >= (10*scale)**2:
            continue
        delta = offset / scale
        distance = np.linalg.norm(delta)
        fade = min(1, (10-distance)/5)
        # Suppress large foreground layers while exploring nested systems.
        fade *= min(1, 0.04 + (distance/2.7)**3)
        fade *= emphasis(name, levels)
        if name not in models:
            layers = {}
            for key, data in build(name, a, scale).items():
                r.upload(key, data, storage=layers)
            models[name] = layers
        r.program["eye"].value = tuple(delta)
        for key in models[name]:
            r.draw(key, 8 if key == "embers" else 10, fade, key == "shade", storage=models[name])
    r.program["eye"].value = tuple(eye)
