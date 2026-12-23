# SPDX-License-Identifier: GPL-3.0-only
"""Illustrative shape and material profiles in units of the catalogue radius."""

from functools import lru_cache
from zlib import crc32

# Shader feature, principal axes, relief, regolith colour. Lobes use their own axes.
PROFILES = {
    "Phobos": (1, (1.23, 1.01, 0.82), 0.105, "ad9381"),
    "Deimos": (15, (1.32, 0.96, 0.80), 0.127, "bfa999"),
    "Proteus": (2, (1.06, 1, 0.94), 0.065, "928b88"),
    "Nereid": (0, (1.10, 0.99, 0.92), 0.055, "a4a6a0"),
    "Vesta": (3, (1.12, 1.07, 0.88), 0.068, "b6a89e"),
    "Pallas": (0, (1.10, 1.02, 0.91), 0.064, "929299"),
    "Hygiea": (0, (1.04, 1, 0.96), 0.032, "79797e"),
    "Ceres": (4, (1.03, 1.03, 0.95), 0.015, "97938e"),
    "Halley's Comet": (5, (1.62, 0.82, 0.74), 0.135, "68574d"),
    "67P/Churyumov–Gerasimenko": (6, (1, 1, 1), 0.096, "948579"),
    "Arrokoth": (7, (1, 1, 1), 0.033, "bf7053"),
    "Haumea": (8, (1.46, 1.04, 0.69), 0.012, "e2e1df"),
}
PALETTES = {
    "Pluto": (9, "c58d6b"),
    "Sedna": (0, "b25135"),
    "Makemake": (0, "d79a75"),
    "Eris": (0, "dfe2eb"),
    "Io": (10, "ebbd5b"),
    "Europa": (11, "e9dcc9"),
    "Enceladus": (11, "deefff"),
    "Iapetus": (12, "d8cabb"),
    "Mimas": (13, "c4c1bb"),
    "Charon": (14, "aba7a4"),
    "Ganymede": (0, "aea08e"),
    "Callisto": (0, "82746a"),
    "Miranda": (11, "b9b7b3"),
    "Triton": (0, "dfc9c2"),
    "Umbriel": (0, "86878c"),
    "Oberon": (0, "a19189"),
    "Titania": (0, "b7aba1"),
    "Ariel": (0, "c0bdb9"),
    "Rhea": (0, "cececa"),
    "Dione": (0, "c9c8c5"),
    "Tethys": (0, "dedddc"),
}


@lru_cache(None)
def profile(name):
    code = crc32(name.encode())
    default = ("bc8971", "a19c88", "927b6f", "a99980", "929ca4")[code % 5]
    kind, colour = PALETTES.get(name, (0, default))
    kind, axes, roughness, colour = PROFILES.get(name, (kind, (1, 1, 1), 0, colour))
    return (
        kind,
        axes,
        roughness,
        tuple(v / 255 for v in bytes.fromhex(colour)),
        (code % 65536) / 65536,
    )


def extent(name):
    if name not in PROFILES:
        return 1.0
    kind, axes, relief, _, _ = profile(name)
    if kind in (6, 7):
        return 1.94
    return max(axes) + 1.6 * relief


# Illustrative prime meridians expose characteristic landmarks at epoch zero.
PHASE = {
    "Phobos": 2.24,
    "Deimos": -0.36,
    "Halley's Comet": 2.0,
    "67P/Churyumov–Gerasimenko": 2.55,
    "Pluto": -2.06,
    "Pallas": 2.0,
}
