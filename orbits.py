# SPDX-License-Identifier: GPL-3.0-only
"""Analytical local coordinates. Lengths in AU within a system and ly outside it."""

import math
from copy import copy
from pathlib import Path

import moderngl as gl
import numpy as np
import pygame as pg

import binary
import terrain
from galaxy import points
from objects import color
from phenomena import effects, surface

AU = 1 / 63241.077
TIMES = [0, 1 / 86400, 1 / 24, 1, 30, 365.25]
CLOCK = ["Paused", "Real time", "1 hour/s", "1 day/s", "1 month/s", "1 year/s"]
ROOT = Path(__file__).parent


def rot(t):
    c, s = math.cos(t), math.sin(t)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def orbit(o, mean, tilt):
    """Time-dependent position. Keep the original mean anomaly fixed during iteration."""
    return ellipse(o, eccentric_anomaly(o["e"], mean), tilt)


def eccentric_anomaly(e, mean):
    mean = np.remainder(mean + math.pi, math.tau) - math.pi
    E = mean + 0.85 * e * np.sign(mean)
    for _ in range(10):
        E = E - (E - e * np.sin(E) - mean) / (1 - e * np.cos(E))
    return E


def ellipse(o, E, tilt):
    """Positions along an ellipse parameterized by eccentric anomaly."""
    e = o["e"]
    x, y = np.cos(E) - e, np.sin(E) * math.sqrt(1 - e * e)
    i = math.radians(o["inc"])
    v = np.stack((x, y * math.cos(i), y * math.sin(i)), axis=-1)
    return v @ rot(tilt).T * o["axis"] * (-1 if o.get("reverse") else 1)


class Systems:
    def __init__(self, a):
        self.a = a
        self.hosts = {
            n: o for n, o in a.atlas.items() if o.get("overview") or o.get("solo")
        }
        self.lab = binary.Lab(self)
        self.origins = {n: h["xyz"].copy() for n, h in self.hosts.items()}
        self.host_names = tuple(self.hosts)
        self.host_xyz = np.array([o["xyz"] for o in self.hosts.values()])
        self.groups = {
            n: [b for b in a.atlas.values() if b.get("system") == n and "radius" in b]
            for n in self.hosts
        }
        self.time = 0.0
        self.paths = {}
        self.elements = {}
        self.updated = {}
        self.active = None
        self.cache = {}
        self.ctx = a.ctx
        self.prog = self.ctx.program(
            vertex_shader=(ROOT / "shaders/world.vert").read_text(),
            fragment_shader=(ROOT / "shaders/world.frag").read_text(),
        )
        self.land = self.ctx.program(
            vertex_shader=(ROOT / "shaders/terrain.vert").read_text(),
            fragment_shader=(ROOT / "shaders/terrain.frag").read_text(),
        )
        self.land["grain"].value = 1
        u, v = np.meshgrid(np.linspace(0, 1, 97), np.linspace(0, 1, 49))
        data = np.stack((u, v), axis=-1)
        vertices = np.stack(
            [
                data[:-1, :-1],
                data[1:, :-1],
                data[1:, 1:],
                data[:-1, :-1],
                data[1:, 1:],
                data[:-1, 1:],
            ],
            axis=2,
        )
        self.mesh = self.ctx.simple_vertex_array(
            self.prog, self.ctx.buffer(vertices.astype("f4").tobytes()), "uv"
        )
        self.quad = self.ctx.simple_vertex_array(
            self.prog,
            self.ctx.buffer(np.array([[0, 0], [1, 0], [0, 1], [1, 1]], "f4").tobytes()),
            "uv",
        )
        self.land_quad = self.ctx.simple_vertex_array(
            self.land,
            self.ctx.buffer(np.array([[0, 0], [1, 0], [0, 1], [1, 1]], "f4").tobytes()),
            "uv",
        )
        self.rng = np.random.default_rng(25)
        for o in a.atlas.values():
            if "belt" in o:
                r = self.rng.uniform(*o["belt"], 4600)
                if o["name"].startswith("HL Tauri"):
                    r = self.rng.choice(
                        [16, 32, 48, 62, 82, 102], len(r)
                    ) + self.rng.normal(0, 2, len(r))
                t = self.rng.uniform(0, 6.283, len(r))
                xyz = np.column_stack(
                    (
                        np.cos(t) * r,
                        np.sin(t) * r,
                        r * self.rng.normal(0, 0.036, len(r)),
                    )
                )
                if o["name"] in ["Oort Cloud", "Heliopause", "Heliosphere"]:
                    xyz = self.rng.normal(size=xyz.shape)
                    xyz *= (r / np.linalg.norm(xyz, axis=1))[:, None]
                a.renderer.upload(
                    o["name"],
                    points(xyz, [0.72, 0.8, 1], self.rng.uniform(1, 4, len(r)), 0.5),
                )

    def positions(self, host):
        h = self.hosts[host]
        days = self.time + h.get("offset", 0)
        index = self.lab.index if h is self.lab.current else 0
        if self.updated.get(host) == (days, index):
            return
        origin = self.origins[host]
        bodies = self.groups[host]
        if host not in self.elements:
            parents = [self.a.atlas[o["parent"]] for o in bodies]
            tilts = [math.radians(p.get("tilt", 0)) for p in parents]
            angles = np.linspace(0, math.tau, 361)
            for o, tilt in zip(bodies, tilts):
                if o["axis"]:
                    self.paths[o["name"]] = ellipse(o, angles, tilt)
            e = np.array([o["e"] for o in bodies])
            inc = [math.radians(o["inc"]) for o in bodies]
            self.elements[host] = (
                parents,
                np.array([rot(t) for t in tilts]),
                e,
                np.array([math.sqrt(1 - o["e"] ** 2) for o in bodies]),
                np.array([math.cos(i) for i in inc]),
                np.array([math.sin(i) for i in inc]),
                np.array([o["axis"] * (-1 if o.get("reverse") else 1) for o in bodies]),
                np.array([o["period"] or np.inf for o in bodies]),
                np.array(
                    [
                        0 if o["category"] == "Stars" else i * 2.4 + 0.4
                        for i, o in enumerate(bodies)
                    ]
                ),
            )
        parents, rotations, e, minor, cos_i, sin_i, axes, periods, base = self.elements[
            host
        ]
        # Solve all bodies together, then compose parent offsets in catalog order.
        E = eccentric_anomaly(e, base + math.tau * ((days / periods) % 1))
        y = np.sin(E) * minor
        vectors = np.column_stack((np.cos(E) - e, y * cos_i, y * sin_i))
        offsets = (rotations @ vectors[:, :, None])[:, :, 0] * axes[:, None]
        for o, par, offset in zip(bodies, parents, offsets):
            o["local"] = (
                offset
                if o.get("model") or par.get("pairs")
                else par.get("local", 0) + offset
            )
            o["xyz"] = origin + o["local"] * AU
        if h.get("pairs"):
            nodes = binary.solve(h, days, eccentric_anomaly)
            h["local"] = nodes[-1 - index]
            h["xyz"] = origin + h["local"] * AU
            for i, n in enumerate(h["members"]):
                o = self.a.atlas[n]
                o["local"] = nodes[i]
                o["xyz"] = origin + nodes[i] * AU
        self.updated[host] = (days, index)

    def keep_outside(self, c):
        for host, system in self.hosts.items():
            if np.linalg.norm(c.eye - system["xyz"]) > 0.025:
                continue
            self.positions(host)
            for body in self.groups[host]:
                delta = c.eye - body["xyz"]
                distance = np.linalg.norm(delta)
                clearance = max(5e-12, body["radius"] * 1.2 * terrain.extent(body["name"]))
                if distance < clearance:
                    normal = delta / distance if distance else -c.forward
                    shift = normal * (clearance - distance)
                    c.eye += shift
                    c.pos += shift

    def target(self, o):
        if not o.get("system"):
            return o["zoom"], None, None
        self.positions(o["system"])
        if o.get("pairs"):
            i = self.lab.index
            aspect = max(0.52, (self.a.size[0] - 394) / self.a.size[1])
            factor = max(2.95, 2.65 / aspect) * (1 + o["pairs"][i][3])
            return (
                AU * o["pair_axes"][i] * factor,
                0.15,
                0.15 if o["name"] == "Algol" else 0.65,
            )
        if "radius" not in o:
            return o["zoom"], 0.1, 0.85
        r = o["radius"]
        ring = o["name"] in ["Saturn", "Uranus"]
        fill = 0.48 / (1 + .56 * (terrain.extent(o["name"]) - 1))
        ratio = max(0.5, (self.a.size[0] - 390) / self.a.size[1])
        if ring:
            fill = min(0.40, 0.365 * ratio)
        if o["category"] == "Stars" or o.get("model"):
            return r * 5, 0.2, 0.2
        light = -o["local"]
        az = math.atan2(light[0], -light[1])
        yaw = az + 0.49
        pitch = 0.22
        if o["name"] == "Saturn":
            # Aim about 19 degrees above the tilted ring plane.
            tilt = math.radians(o["tilt"])
            pitch = 0.33 - math.atan2(math.sin(tilt) * math.sin(yaw), math.cos(tilt))
        elif o["name"] == "Uranus":
            yaw = round(az / math.pi) * math.pi + 0.39
        return (
            r * math.sqrt(1 + 1 / (fill * math.tan(math.radians(25))) ** 2),
            yaw,
            pitch,
        )

    def draw_land(self, name, spin, tilt, center, size, lights):
        kind, axes, relief, pigment, seed = terrain.profile(name)
        # Transform both viewing and illumination rays into the rotating body frame.
        spin += terrain.PHASE.get(name, 0.)
        c, s = math.cos(spin), math.sin(spin)
        x, y = math.cos(tilt), math.sin(tilt)
        frame = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]]) @ np.array(
            [[x, 0, -y], [0, 1, 0], [y, 0, x]]
        )
        land = self.land
        land["center"].value = center
        land["radiusPx"].value = size
        land["light"].value = tuple(frame @ lights[0])
        land["light2"].value = tuple(frame @ lights[1])
        land["weights"].value = lights[2]
        land["localFrame"].write((frame @ self.a.cam.basis.T).T.astype("f").tobytes())
        land["bound"].value = terrain.extent(name)
        land["kind"].value = kind
        land["axes"].value = axes
        land["relief"].value = relief
        land["pigment"].value = pigment
        land["seed"].value = seed
        self.a.renderer.noise.use(1)
        self.land_quad.render(gl.TRIANGLE_STRIP)

    def texture(self, kind):
        if kind + ".jpg" in self.cache:
            return self.cache[kind + ".jpg"]
        p = ROOT / "assets" / "textures" / (kind + ".jpg")
        if kind == "giant":
            p = p.with_name("jupiter.jpg")
        if not p.exists():
            raise FileNotFoundError("Restore assets/textures from the atlas archive")
        w = [512, 1024, 2048][self.a.renderer.level]
        if p.name in self.cache:
            return self.cache[p.name]
        s = pg.transform.smoothscale(pg.image.load(str(p)), (w, w // 2))
        tex = self.ctx.texture(s.get_size(), 3, pg.image.tobytes(s, "RGB", True))
        tex.build_mipmaps()
        self.cache[p.name] = tex
        return tex

    def draw(self, viewport):
        a = self.a
        c = a.cam
        self.hits = []
        if c.mode == "Sky":
            return
        offsets = self.host_xyz - c.eye
        host = self.host_names[np.argmin(np.einsum("ij,ij->i", offsets, offsets))]
        origin = self.origins[host]
        sep = np.linalg.norm(c.eye - origin)
        chosen = a.atlas.get(a.location, {}).get("system")
        if chosen in self.hosts and np.linalg.norm(c.eye - self.origins[chosen]) < min(
            2.0, sep + 0.00001
        ):
            host = chosen
            origin = self.origins[host]
            sep = np.linalg.norm(c.eye - origin)
        if sep > 2.0:
            host = None
        state = (host, a.renderer.level)
        if self.active != state:
            for t in self.cache.values():
                t.release()
            self.cache.clear()
            self.active = state
        if host is None:
            return
        self.positions(host)
        hst = self.hosts[host]
        eye = (c.eye - origin) / AU
        obj = a.atlas.get(a.selected, {})
        if (
            obj.get("system") == host
            and "local" in obj
            and np.array_equal(c.pos, obj["xyz"])
        ):
            eye = obj["local"] - c.forward * c.dist / AU
        w, h = viewport
        f = c.focal(h)
        prog = self.prog
        screen = self.ctx.viewport[2:]
        prog["screen"].value = screen
        prog["offsetX"].value = w / screen[0] - 1.0
        prog["focal"].value = f
        self.land["screen"].value = screen
        self.land["offsetX"].value = w / screen[0] - 1.
        self.land["focal"].value = f
        prog["clock"].value = a.beams.time
        prog["clouds"].value = 3
        prog["surface"].value = 2
        prog["basis"].write(c.basis.T.astype("f").tobytes())
        rend = a.renderer
        rend.program["eye"].value = tuple(eye)
        for o in a.atlas.values():
            if o.get("system") == host and "belt" in o:
                R = o["belt"][1]
                fade = min(
                    1, 6 * R / max(0.00001, np.linalg.norm(eye)), c.dist / AU / R * 3
                )
                if fade > 0.02:
                    rend.draw(o["name"], 5, fade)
        if hst.get("pairs"):
            self.lab.guides(hst, origin)
        effects(a, hst, eye)
        stars = [o for o in self.groups[host] if o["category"] == "Stars"]
        bodies = []
        # Fade guides as the globe grows, before they cross the foreground.
        apparent = obj.get("radius", 0) / max(c.dist, 1e-16)
        guide_alpha = np.clip((0.14 - apparent) * 10.0, 0.0, 1.0)
        for o in self.groups[host]:
            n = o["name"]
            delta = o["local"] - eye
            v = c.basis @ delta
            r = o["radius"] / AU
            if o["axis"] and a.prefs["paths"] and a.show and guide_alpha > 0:
                par = a.atlas[o["parent"]]
                scale = c.dist / AU / o["axis"]
                opacity = guide_alpha * min(1, scale * 1.5, 14 / max(0.001, scale))
                if opacity > 0.07:
                    curve = self.paths[n] + (
                        0 if par.get("pairs") else par.get("local", 0)
                    )
                    a.paths([origin + curve * AU], (210, 218, 230, int(90 * opacity)))
            if v[2] <= 0:
                continue
            xy = v[:2] * [1, -1] * f / v[2] + np.array(viewport) * 0.5
            size = r * f / v[2]
            if np.any(xy < -size * 3) or np.any(xy > np.array(screen) + size * 3):
                continue
            if (
                o["category"] == "Moons"
                and c.dist / AU > o["axis"] * 190
                and n != a.selected
            ):
                continue
            bodies.append((v[2], n, o, delta, xy, size, r))
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        for z, n, o, delta, xy, size, r in sorted(bodies, reverse=True):
            star = o["category"] == "Stars" or bool(o.get("model"))
            if sep > 0.025 and not star:
                continue
            if sep > 0.4:
                continue
            if not np.isfinite(size) or size > max(viewport) * 100:
                continue
            p = a.ui.logical(xy)
            self.hits.append((n, p, size / a.ui.scale))
            if o.get("model") == "Black hole" and size > 0.7:
                local = copy(c)
                local.eye = -delta * 0.118 / r
                a.black_hole.render(local, viewport, a.beams.time, n, rend.noise)
                continue
            if star and (
                o.get("model") == "Pulsar" or o.get("classification") == "Pulsar"
            ):
                a.beams.draw(a, viewport, body=o, center=xy, size=size)

            def setv(k, v):
                prog[k].value = v

            center = tuple(c.basis @ delta / r)
            tilt = math.radians(o["tilt"])
            spin = math.tau * (((self.time + hst.get("offset", 0)) / (o["spin"] or 100)) % 1)
            light = -o["local"]
            lights = (light / max(np.linalg.norm(light), 1e-9), (0., 0., 0.), (1., 0.))
            if not star and hst.get("pairs"):
                rays = binary.lights(stars, o["local"])
                lights = (rays[0][0], rays[1][0], (rays[0][1], rays[1][1]))
            setv("center", center)
            # Keep a pixel-sized footprint even for unresolved neutron stars.
            setv("radiusPx", max(1e-12, size) if star else max(0.001, size))
            setv("tilt", tilt)
            setv("rotation", spin + (0.8 if n == "Earth" else 0.0))
            setv("light", tuple(lights[0]))
            setv("light2", tuple(lights[1]))
            setv("weights", lights[2])
            style, gain, expansion = surface(o, a.beams.time)
            setv("feature", style)
            setv("gain", gain)
            setv("motion", a.beams.time)
            setv("stretch", expansion)
            setv(
                "tint",
                tuple(
                    color(o.get("temperature", "5772"))
                    if star
                    else [1, 0.56, 0.21]
                    if o["texture"] == "hot"
                    else [
                        0.8 + 0.2 * math.sin(len(n)),
                        0.72 + 0.21 * math.cos(len(n)),
                        0.66 + 0.3 * math.sin(len(n) * 3),
                    ]
                    if o["texture"] in ["rock", "giant"]
                    else [1, 1, 1]
                ),
            )
            setv(
                "style",
                1
                if star
                else 2
                if n == "Earth"
                else 3
                if o["texture"] == "hot"
                else 4
                if n == "Uranus"
                else 6
                if o.get("escape") or n == "WASP-12 b"
                else 7
                if n == "Titan"
                else 0,
            )
            setv(
                "haze",
                0.0
                if o["texture"] in ("moon", "rock", "mercury") and n != "Titan"
                else 0.65
                if n in ("Venus", "Titan")
                else 0.32,
            )
            setv("layer", 1)
            self.quad.render(gl.TRIANGLE_STRIP)
            if size < 1.3:
                continue
            if o["texture"] == "rock" and n != "Titan" and style != 6:
                self.draw_land(n, spin, tilt, center, size, lights)
                continue
            if o["texture"] in ("rock", "hot"):
                rend.noise.use(2)
            else:
                self.texture(o["texture"]).use(2)
            if n == "Earth":
                self.texture("earth_clouds").use(3)
            setv("layer", 0)
            self.mesh.render()
            # The fragment shader clips the rear arc against the sphere.
            if n in ["Saturn", "Uranus"]:
                setv("layer", 2)
                self.mesh.render()

    def labels(self):
        a = self.a
        ui = a.ui
        used = [
            pg.Rect(x - r - 8, y - r - 8, 2 * r + 16, 2 * r + 16)
            for _, (x, y), r in self.hits
            if r > 52
        ]
        for n, (x, y), r in sorted(
            self.hits,
            key=lambda item: (
                item[0] != a.selected,
                a.atlas[item[0]]["category"] not in ["Stars", "Planets"],
                -item[2],
            ),
        ):
            if y < 94 or y > a.view[1] - 100 or x < 5 or x > a.view[0] - 5:
                continue
            if r <= 52 and any(box.collidepoint(x, y) for box in used):
                continue
            hit = pg.Rect(0, 0, max(20, r * 2), max(20, r * 2))
            hit.center = x, y
            a.markers.hits.append((hit, n))
            if r > 52 or not a.prefs["Star names"] and n != a.selected:
                continue
            box = pg.Rect(x + max(8, r + 4), y - 12, min(224, 16 + 9 * len(n)), 24)
            if a.atlas[n].get("model"):
                box.centerx = max(box.w // 2 + 4, min(a.view[0] - box.w // 2 - 4, x))
                box.bottom = y - max(13, r + 8)
                if any(box.colliderect(b) for b in used):
                    box.top = y + max(13, r + 8)
            if box.right > a.view[0]:
                box.right = x - 9
            if not any(box.colliderect(b) for b in used):
                ui.box(box, (5, 5, 5, 180), None)
                ui.label(
                    n,
                    *box.center,
                    14,
                    (255, 218, 154) if n == a.selected else (255, 255, 255),
                    True,
                    "center",
                    box.width - 6,
                )
                a.markers.hits.insert(0, (box, n))
                used.append(box)
