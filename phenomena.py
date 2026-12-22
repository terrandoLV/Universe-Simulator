# SPDX-License-Identifier: GPL-3.0-only
"""Illustrative light variations and camera-relative particles in one reusable batch."""

import math

import numpy as np

from galaxy import points
from stellar import AU, BD, WD, WR


def surface(o, t):
    k, n = o.get("model"), o["name"]
    feature = {
        WD: 1,
        BD: 2,
        "Free-floating world": 2,
        WR: 3,
        "Magnetic Ap star": 4,
    }.get(k, 0)
    gain = stretch = 1.0
    if n == "AR Sco companion":
        gain = 0.9 + 0.65 * max(0, math.sin(5 * t))
    if n == "RS Oph white dwarf":
        gain = 1 + 3 * math.exp(-(t % 7))
    if n == "T CrB white dwarf":
        gain = 0.62 + (t * 0.09) % 1
    if n == "GJ 1214 b":
        feature = 6
    if n in ("Redback companion", "Black Widow companion", "AR Sco companion"):
        feature = 5
    if n == "Sirius B":
        gain = 0.24
    if n == "Mira":
        gain = 0.6 + 0.4 * math.cos(0.7 * t)
        stretch = 1 - 0.14 * math.cos(0.7 * t)
    if k == "Cepheid":
        wave = math.sin(t) + 0.33 * math.sin(2 * t)
        stretch = 1 - 0.055 * wave
        gain = 0.86 + 0.14 * wave
    if n == "R Coronae Borealis":
        gain = 0.98 - 0.93 * math.exp(-0.38 * ((t % 14) - 4) ** 2)
    if n == "Tabby's Star":
        gain = 1 - 0.23 * max(0, math.cos(t * 2)) ** 12 * abs(math.sin(0.36 * t))
    return feature, gain, stretch


def effects(a, h, eye):
    n = h["name"]
    fx = h.get("effect")
    t = a.beams.time
    if h.get("solo"):
        fx = {
            "V838 Monocerotis": "echo",
            "R Sculptoris": "spiral",
            "WR 124": "shells",
            "WR 102": "winds",
            "WR 134": "shells",
        }.get(n)
    if not fx or fx in ("orbit", "pulse"):
        return
    if h.get("solo"):
        origin = np.zeros(3)
        d = h["radius"] / AU * 1.5
        u = np.array([1.0, 0, 0])
    else:
        origin = h["nodes"][0]
        v = h["nodes"][1] - origin
        d = np.linalg.norm(v)
        u = v / d
    if np.linalg.norm(eye - origin) > d * 60:
        return
    side = np.array([-u[1], u[0], 0])
    pole = np.array([0.0, 0.0, 1.0])
    count = (550, 1050, 1650)[a.renderer.level]
    x = np.arange(count)[:, None] / count
    angle = x * math.tau
    noise = np.sin(angle * 187.3 + t)

    def ring(q):
        return u * np.cos(q) + side * np.sin(q)

    batches = []

    def emit(p, rgb, width, power):
        batches.append(points((origin - eye) / d + p, rgb, width, power * 900 / count))

    blue = [0.21, 0.61, 1.0]
    fire = [1, 0.38, 0.09]
    if fx in ("waves", "shells", "echo", "nova"):
        for j in range(3):
            age = (t * 0.13 + j / 3) % 1
            center = -origin / d if fx == "waves" else 0
            p = center + ring(angle) * (0.3 + age * 1.24) * (
                1 + 0.025 * np.cos(2 * angle - t * 3)
            )
            if fx != "waves":
                p += pole * noise * 0.09
            emit(
                p,
                blue if fx in ("waves", "echo") else fire,
                5 + age * 7,
                0.145 * (1 - age),
            )
    if fx == "spiral":
        winding = ring(3 * angle - t)
        for j in range(3):
            scatter = np.sin(angle * (113.4 + j * 16) + j * 2)
            emit(
                winding * (0.1 + 1.45 * x + 0.03 * scatter) + pole * noise * 0.045,
                fire,
                10,
                0.24 * (1 - x[:, 0]),
            )
        if n == "R Sculptoris":
            emit(ring(angle) * 1.47 + pole * noise * 0.14, fire, 8, 0.14)
    if fx == "winds":
        arc = (x - 0.5) * 2
        emit(
            (0.65 + 0.42 * arc**2) * u + arc * side + pole * noise * 0.13,
            blue,
            12,
            0.18,
        )
        emit(
            (0.65 + 0.42 * arc**2) * u + arc * side + pole * noise * 0.13 + u * 0.04,
            fire,
            6,
            0.25,
        )
    if fx in ("strip", "redback", "flash"):
        pulse = 0.45 + 0.4 * math.sin(t * 5)
        emit(x * u + noise * 0.02 * side, blue, 7, pulse * 0.19)
        if fx != "flash":
            emit(
                (1 + x) * u
                + side * x * (noise * 0.22 - x * 0.46)
                + pole * x * 0.18 * np.cos(angle * 119),
                fire,
                7,
                0.32 * (1 - x[:, 0]),
            )
    if fx in ("stream", "disk", "flare", "fuel", "nova", "jets", "columns", "redback"):
        z = (x + t * 0.33) % 1
        emit(
            (1 - 0.87 * z) * u
            + 0.16 * np.sin(z * math.pi) * side
            + pole * noise * 0.018,
            [1, 0.68, 0.32],
            6,
            0.24,
        )
        radius = 0.04 + 0.15 * x
        amp = {
            "flare": 0.7 + 0.55 * math.sin(t * 2),
            "fuel": 0.35 + (t * 0.09) % 1,
            "nova": 0.4 + 3 * math.exp(-(t % 7)),
        }.get(fx, 0.85)
        emit(
            radius * ring(angle * 47 - t * 3) + pole * noise * 0.015, fire, 8, amp * 0.4
        )
        emit(0.11 * ring(angle * 0.45 + t * 4), [0.54, 0.82, 1], 7, 0.19)
        if fx == "jets":
            q = t * 0.6 - x * 2
            axis = pole + 0.35 * (u * np.cos(q) + side * np.sin(q))
            for sign in (-1, 1):
                emit(
                    sign * x * axis + side * 0.012 * noise,
                    blue,
                    6,
                    0.42 * (1 - x[:, 0]),
                )
        if fx == "columns":
            for sign in (-1, 1):
                emit(
                    0.13 * (1 - x) * ring(13 * angle)
                    + sign * pole * 0.14 * np.sin(x * math.pi),
                    blue,
                    6,
                    0.23,
                )
    if batches:
        data = np.concatenate(batches)
        r = a.renderer
        if (
            "interaction" not in r.clouds
            or r.clouds["interaction"][1].size < data.nbytes
        ):
            r.upload("interaction", data)
        else:
            r.clouds["interaction"][1].write(data)
        r.program["eye"].value = (0.0, 0.0, 0.0)
        r.draw("interaction", 5, count=len(data))
        r.program["eye"].value = tuple(eye)
