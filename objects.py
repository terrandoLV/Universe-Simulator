# SPDX-License-Identifier: GPL-3.0-only
"""Load local atlas records, build small cached geometry batches and pick targets."""

import json
from pathlib import Path

import numpy as np

from formations import historical
from galaxy import ARMS, SUN, points, spiral, stream_ridge

DATA = Path(__file__).parent / "data"
STAR, NEB, CLU, FORM, SAT, BH, CON = (
    "Stars",
    "Nebulae",
    "Star clusters",
    "Galactic structures",
    "Satellite galaxies",
    "Black holes",
    "Constellations",
)
CATEGORIES = [
    STAR,
    CON,
    NEB,
    CLU,
    BH,
    FORM,
    SAT,
    "Galaxies",
    "Star systems",
    "Planets",
    "Moons",
    "Small bodies",
    "System regions",
    "Neutron stars",
    "History",
    "Quasars",
    "Galaxy clusters",
    "Cosmic web",
    "Voids",
    "Lenses",
    "Events",
    "Theoretical Objects",
    "White dwarfs",
    "Brown dwarfs",
    "Wolf–Rayet",
    "Variables",
    "Binaries",
]
FILES = [
    "stars",
    "formations",
    "nebulae",
    "clusters",
    "black_holes",
    "constellations",
    "systems",
    "expansion",
    "universe",
]


def load_guides(atlas):
    """Share a system's observing guide with its component articles."""
    text = (DATA / "field_notes.md").read_text(encoding="utf8")
    for article in ("\n" + text).split("\n# ")[1:]:
        name, *sections = article.strip().split("\n## ")
        atlas[name]["guide"] = [section.split("\n", 1) for section in sections]
    for o in atlas.values():
        system = atlas.get(o.get("system"), {})
        if "guide" in system and o.get("model"):
            o.setdefault("guide", system["guide"])
    atlas["SS 433"]["guide"] = atlas["SS 433 system"]["guide"]


def load(files=FILES):
    atlas = {}
    for file in files:
        for entry in json.loads((DATA / (file + ".json")).read_text(encoding="utf8")):
            name = entry["name"]
            if name in atlas and file != "systems":
                raise ValueError("Duplicate object " + name)
            entry["xyz"] = np.asarray(entry["xyz"], float)
            if entry["xyz"].shape != (3,) or not entry["text"] or not entry["zoom"] > 0:
                raise ValueError("Check data for " + name)
            atlas[name] = entry
    if files == FILES:
        from stellar import extend

        extend(atlas)
        load_guides(atlas)
    for n, o in atlas.items():
        if n in ("Large Magellanic Cloud", "Small Magellanic Cloud"):
            o["galaxy"] = True
        o.setdefault(
            "parent",
            "Large Magellanic Cloud"
            if "Large Magellanic Cloud" in o["location"]
            else "Milky Way",
        )
        o.setdefault("links", [])
        if n == "Eagle Nebula":
            o["aliases"] = [v for v in o["aliases"] if v != "Pillars of Creation"]
        if n == "Galactic Disk":
            o["aliases"] = []
        if o["parent"] in atlas:
            atlas[o["parent"]].setdefault("links", []).append(n)
    for o in atlas.values():
        if o.get("overview"):
            pl = [n for n in o["links"] if atlas[n]["category"] == "Planets"]
            disputed = sum("controversial" in atlas[n]["classification"] for n in pl)
            o["facts"]["Confirmed planets"] = str(len(pl) - disputed) + (
                f" + {disputed} disputed" if disputed else ""
            )
    if "Alpha Centauri system" in atlas:
        atlas["Alpha Centauri system"]["facts"]["Confirmed planets"] = (
            "2 around Proxima"
        )
        atlas["Proxima Centauri system"]["facts"]["Stars"] = (
            "1 of the 3 in Alpha Centauri"
        )
    for o in atlas.values():
        o["links"] = list(dict.fromkeys(o["links"]))
    return atlas


def color(t):
    if t == "?":
        return [0.78, 0.86, 1]
    t = int(t)
    return (
        [1, 0.37, 0.18]
        if t < 3900
        else [1, 0.66, 0.34]
        if t < 5200
        else [1, 0.88, 0.66]
        if t < 6500
        else [0.83, 0.92, 1]
        if t < 10000
        else [0.43, 0.7, 1]
    )


def outline(o):
    n = o["name"]
    if n == "Magellanic Stream":
        return [stream_ridge(i, np.linspace(0, 1, 120)) for i in range(2)]
    if n in ARMS:
        return [spiral(ARMS.index(n), np.linspace(0, 1, 260))]
    if n == "North Polar Spur":
        t = np.linspace(0, 1, 100)
        l, b = np.radians(27 - 32 * t**3), np.radians(9 + 67 * t)
        return [
            SUN
            + 1900
            * np.stack(
                [-np.cos(l) * np.cos(b), -np.sin(l) * np.cos(b), np.sin(b)], axis=1
            )
        ]
    if "axes" not in o and "span" not in o:
        return []
    axes = np.asarray(o.get("axes", [o.get("span", 1) * 0.5] * 3))
    t = np.linspace(0, 2 * np.pi, 98)
    paths = []
    for i in range(3):
        p = np.roll(np.stack([np.cos(t), np.sin(t), t * 0], axis=1), i, axis=1) * axes
        if n in ("Galactic Bar", "Great Rift"):
            a = -0.472 if n == "Galactic Bar" else -0.81
            p[:, :2] = p[:, :2] @ np.array(
                [[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]
            )
        if n == "Fermi Bubbles":
            paths.extend([p + [0, 0, z] for z in [-12500, 12500]])
        else:
            paths.append(p + o["xyz"])
    return paths


def decorations(renderer, atlas):
    rng = np.random.default_rng(4711)
    renderer.ranges = {}
    for layers in getattr(renderer, "formation_models", {}).values():
        for pair in layers.values():
            for resource in pair:
                resource.release()
    renderer.formation_models = {}
    renderer.cluster_names = []
    renderer.nebula_names = []
    renderer.event_names = [n for n, o in atlas.items() if historical(o)]
    renderer.nebula_blends = {}
    neb, clusters, stars, dark = [], [], {}, []
    level = renderer.level
    for n, o in atlas.items():
        c, p = o["category"], o["xyz"]
        if c == STAR and "radius" in o:
            continue
        if c == STAR:
            stars[n] = (p, color(o["temperature"]))
        if c not in (NEB, CLU):
            continue
        r = o["span"] * 0.5
        if c == NEB:
            k = (42, 118, 180)[level]
            q = rng.normal(size=(k, 3))
            if n in ("Cygnus Loop", "Rosette Nebula", "Crab Nebula"):
                q = q / np.linalg.norm(q, axis=1)[:, None] * 0.84
            else:
                q = 0.14 * q + rng.normal(size=(9, 3))[np.arange(k) % 9] * 0.34
            if n in ("California Nebula",):
                q *= [1.32, 0.36, 0.56]
            if n == "Trifid Nebula":
                a = np.arange(k) % 3 * 2 * np.pi / 3
                q = 0.5 * q + 0.38 * np.column_stack(
                    [np.cos(a), np.sin(a), np.zeros(k)]
                )
            if n in ("Heart Nebula", "Soul Nebula"):
                q *= 0.64
                q[:, 0] += np.where(np.arange(k) % 2, 0.34, -0.34)
            rgb = np.array(
                [
                    [0.34, 0.36, 0.95],
                    [1, 0.17, 0.34],
                    [0.6, 0.16, 0.47],
                    [0.17, 0.62, 0.92],
                ]
            )[np.arange(k) % 9 % 4]
            renderer.nebula_names.append(n)
            offset = sum(map(len, neb))
            renderer.ranges[n] = (offset, offset + k)
            neb.append(
                points(
                    p + q * r,
                    rgb,
                    rng.uniform(0.22, 0.98, k) * r,
                    (16 if "Loop" in n or "Rosette" in n else 9) / k,
                )
            )
            if n == "Horsehead Nebula":
                dark.append(
                    points(
                        p + q[: k // 2] * r * 0.48, [0.01, 0.008, 0.021], 0.48 * r, 0.74
                    )
                )
        else:
            k = (130, 365, 620)[level]
            q = rng.normal(size=(k, 3)) * rng.uniform(0.04, 0.48, (k, 1))
            if n == "Double Cluster":
                q = q * 0.5
                q[:, 0] += rng.choice([-0.42, 0.42], k)
            rgb = np.array([[0.52, 0.74, 1], [1, 0.94, 0.84], [1, 0.66, 0.32]])[
                rng.choice(3, k, p=[0.42, 0.46, 0.12])
            ]
            offset = sum(map(len, clusters))
            renderer.cluster_names.append(n)
            renderer.ranges[n] = (offset, offset + k)
            clusters.append(points(p + q * r, rgb, rng.uniform(2, 6, k), 0.78))
    renderer.set_stars(stars)
    for key, arr in [
        ("nebulae", neb),
        ("clusters", clusters),
        ("opaque", dark),
    ]:
        data = np.concatenate(arr)
        renderer.upload(key, data)
        if key == "nebulae":
            renderer.nebula_proxies = data


class Markers:
    def __init__(self, atlas):
        self.atlas = atlas
        self.names = [n for n, o in atlas.items() if not o.get("cosmic")]
        self.xyz = np.array([atlas[n]["xyz"] for n in self.names])
        # Distinct anchors keep nested structures selectable without stacked text.
        anchors = {
            "Galactic Bulge": [0, 0, 3500],
            "Galactic Bar": [-12000, 6150, 0],
            "Galactic Halo": [35000, 0, 80500],
            "Galactic Disk": [-30000, -19000, 0],
            "Fermi Bubbles": [0, 0, 23100],
            "Galactic Center": [0, 0, 140],
            "Local Bubble": [26630, 55, 600],
            "Orion Spur": spiral(4, 0.84),
        }
        for key, anchor in anchors.items():
            self.xyz[self.names.index(key)] = anchor
        self.lines = {n: outline(o) for n, o in atlas.items()}
        self.hits = []

    def visible(self, cam, size, prefs, selected):
        # In close-up keep the pulsar's label, ring and hit targets without
        # reintroducing unrelated galactic labels at planetary scales.
        if cam.dist < 0.04 and cam.mode != "Sky":
            obj = self.atlas.get(selected, {})
            if obj.get("category") != "Neutron stars":
                return []
            point, depth = cam.project(obj["xyz"], size)
            if depth > 0 and np.all(point >= 0) and np.all(point < size):
                return [(-10, depth, selected, tuple(point.astype(int)))]
            return []
        xy, depth = cam.project(self.xyz, size)
        w, h = size
        good = np.where(
            (depth > 0.003)
            & (xy[:, 0] >= 0)
            & (xy[:, 0] < w)
            & (xy[:, 1] >= 0)
            & (xy[:, 1] < h)
        )[0]
        items = []
        for i in good:
            n = self.names[i]
            o = self.atlas[n]
            c = o["category"]
            d = depth[i]
            if (
                "radius" in o
                and not o.get("model")
                and n not in ("Sun", "Alpha Centauri", "Proxima Centauri")
            ):
                continue
            if (
                "belt" in o
                or o.get("overview")
                and (
                    d > 350
                    or d < 0.05
                    or n
                    in (
                        "Solar System",
                        "Alpha Centauri system",
                        "Proxima Centauri system",
                    )
                )
            ):
                continue
            if (
                o.get("model")
                and not o.get("solo")
                and n
                not in (
                    "Alpha Centauri",
                    "Sirius",
                    "Polaris",
                    "Eta Carinae",
                    "WR 104",
                    "Cygnus X-1",
                    "V404 Cygni",
                )
            ):
                continue
            if o.get("system") and d < 0.08:
                continue
            if o.get("galaxy"):
                if not prefs["names"] or (d < o["zoom"] * 0.6 and n != selected):
                    continue
            elif d > 460000 or cam.dist > 510000:
                continue
            if (
                c in (BH, "Neutron stars", "History")
                and n not in ("Sagittarius A*", "M31*")
                and d > 4200
                and n != selected
            ):
                continue
            if o.get("m31") and not o.get("galaxy") and d > 350000:
                continue
            if cam.mode == "Sky":
                if c not in (STAR, CON, NEB, CLU, BH) or n == "Sun":
                    continue
                if c in (NEB, CLU) and not prefs[c]:
                    continue
            elif n != selected:
                if (
                    c == STAR
                    and n != "Sun"
                    and d > max(60, min(7000, o["distance"] * 2))
                ):
                    continue
                if c in (NEB, CLU) and (not prefs[c] or d > 34000):
                    continue
                if c == CON and (
                    d > 3500 or d < 140 or not prefs["Constellation names"]
                ):
                    continue
                if c == FORM and not prefs["Structure labels"]:
                    continue
                if (
                    n in ("Local Bubble", "Great Rift", "North Polar Spur")
                    and d > 14500
                ):
                    continue
                ranges = {
                    "Galactic Center": (260, 2600),
                    "Galactic Disk": (135000, 200000),
                    "Galactic Bar": (9500, 58000),
                    "Galactic Bulge": (3100, 48000),
                    "Galactic Halo": (129000, 320000),
                    "Fermi Bubbles": (36000, 88000),
                    "Orion Spur": (5900, 66500),
                }
                if n in ranges and not ranges[n][0] < d < ranges[n][1]:
                    continue
                if n.endswith(" Arm") and d < 12000:
                    continue
            priority = (
                -10
                if n == selected
                else -8
                if c == "Galaxies"
                else -5
                if n in ("Sun", "Sagittarius A*")
                else 0
                if c == SAT
                else 2
                if c == CON
                else 1
            )
            items.append((priority, d, n, tuple(xy[i].astype(int))))
        return sorted(items)
