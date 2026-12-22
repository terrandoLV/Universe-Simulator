# SPDX-License-Identifier: GPL-3.0-only
"""Atlas additions. Mass and radius in solar units, orbital period in days.
Negative references point to earlier pairs (-1 = first pair)."""

from urllib.parse import quote

from camera import direction
from galaxy import SUN

AU = 1 / 63241.077
RS = 0.00465047
Y = 365.25
WD = "White dwarf"
BD = "Brown dwarf"
WR = "Wolf–Rayet star"
NS = "Pulsar"
BH = "Black hole"
# RA, declination, approximate light years, demonstration, description,
# components and hierarchy (left, right, period, eccentricity).
PAIRS = {
    "Alpha Centauri system": (
        219.9,
        -60.83,
        4.37,
        "orbit",
        "Compare the two unequal ellipses around the center of mass.",
        [("Alpha Centauri", 1.1, 1.22, 5790), ("Alpha Centauri B", 0.91, 0.86, 5230)],
        [(0, 1, 79.91 * Y, 0.524)],
    ),
    "Sirius system": (
        101.29,
        -16.72,
        8.6,
        "orbit",
        "A hot white dwarf can be very faint. Its tiny surface emits much less total light than Sirius A.",
        [("Sirius", 2.063, 1.71, 9940), ("Sirius B", 1.018, 0.0081, 25300, WD)],
        [(0, 1, 50.13 * Y, 0.591)],
    ),
    "Albireo": (
        292.68,
        27.96,
        430,
        "orbit",
        "Compare the golden giant with blue Albireo B. The wide association is uncertain. Its outer orbit here is hypothetical.",
        [
            ("Albireo Aa", 5, 62, 4300),
            ("Albireo Ac", 2.7, 2.4, 11000),
            ("Albireo B", 3.7, 2.9, 13200),
        ],
        [(0, 1, 121 * Y, 0.2), (-1, 2, 100000 * Y, 0)],
    ),
    "Algol": (
        47.04,
        40.96,
        93,
        "stream",
        "The cooler subgiant passes in front of the hotter star. Gas crosses the gap as the donor fills its Roche lobe.",
        [
            ("Algol A", 3.17, 2.73, 13000),
            ("Algol B", 0.7, 3.48, 4500),
            ("Algol C", 1.7, 1.73, 7500),
        ],
        [(0, 1, 2.8673, 0), (-1, 2, 680, 0.227)],
    ),
    "Castor": (
        113.65,
        31.89,
        51,
        "orbit",
        "Each of the three points splits into a close pair. The distant red dwarfs form YY Geminorum. The outermost orbit is schematic.",
        [
            ("Castor Aa", 2.37, 2.1, 10300),
            ("Castor Ab", 0.39, 0.4, 3500),
            ("Castor Ba", 1.79, 1.65, 8800),
            ("Castor Bb", 0.39, 0.4, 3500),
            ("Castor Ca", 0.6, 0.62, 3800),
            ("Castor Cb", 0.6, 0.62, 3800),
        ],
        [
            (0, 1, 9.213, 0.488),
            (2, 3, 2.928, 0.0),
            (4, 5, 0.814, 0),
            (-1, -2, 459 * Y, 0.34),
            (-4, -3, 14000 * Y, 0),
        ],
    ),
    "Polaris system": (
        37.95,
        89.26,
        447,
        "pulse",
        "The Cepheid varies in brightness as its surface expands and contracts. The wide orbit is illustrative.",
        [
            ("Polaris", 5.1, 46, 6000, "Cepheid"),
            ("Polaris Ab", 1.3, 1.3, 6500),
            ("Polaris B", 1.4, 1.4, 6800),
        ],
        [(0, 1, 29.4 * Y, 0.635), (-1, 2, 50000 * Y, 0)],
    ),
    "Mizar and Alcor": (
        200.98,
        54.93,
        83,
        "orbit",
        "Two spectroscopic pairs form Mizar. Alcor has a faint companion of its own. The wide paths illustrate a possible hierarchy.",
        [
            ("Mizar Aa", 2.2, 2.4, 9000),
            ("Mizar Ab", 2.2, 2.4, 9000),
            ("Mizar Ba", 1.8, 1.8, 8000),
            ("Mizar Bb", 0.6, 0.6, 4000),
            ("Alcor A", 1.8, 1.8, 8000),
            ("Alcor B", 0.3, 0.3, 3300),
        ],
        [
            (0, 1, 20.54, 0.535),
            (2, 3, 175.6, 0.46),
            (4, 5, 500 * Y, 0),
            (-1, -2, 3000 * Y, 0.2),
            (-4, -3, 700000 * Y, 0),
        ],
    ),
    "Kepler-16": (
        289.075,
        51.76,
        245,
        "orbit",
        "Two moving suns share the sky of Kepler-16 b.",
        [("Kepler-16 A", 0.69, 0.649, 4450), ("Kepler-16 B", 0.203, 0.226, 3310)],
        [(0, 1, 41.08, 0.159)],
    ),
    "T Coronae Borealis": (
        239.88,
        25.92,
        3000,
        "fuel",
        "Hydrogen from a red giant piles up on the white dwarf. Compression heats the layer until nuclear burning runs away.",
        [("T CrB white dwarf", 1.35, 0.004, 35000, WD), ("T CrB giant", 1, 75, 3500)],
        [(0, 1, 227.57, 0)],
    ),
    "RS Ophiuchi": (
        267.56,
        -6.71,
        5000,
        "nova",
        "A nova blast plows through wind from a red giant. The white dwarf survives. The repeating flash is a demonstration, with no forecast implied.",
        [
            ("RS Oph white dwarf", 1.3, 0.005, 35000, WD),
            ("RS Oph giant", 0.8, 68, 3600),
        ],
        [(0, 1, 453.6, 0)],
    ),
    "Eta Carinae system": (
        161.265,
        -59.685,
        7500,
        "winds",
        "Two stellar winds meet in a curved shock. The stars approach closely once every five and a half years.",
        [("Eta Carinae", 95, 90, 18000), ("Eta Carinae B", 30, 20, 38000)],
        [(0, 1, 2023, 0.9)],
    ),
    "WR 104 system": (
        270.1,
        -23.62,
        8000,
        "spiral",
        "Dust condenses where the winds collide. Rotation winds the escaping material into a pinwheel.",
        [("WR 104", 10, 3, 45000, WR), ("WR 104 companion", 20, 9, 32000)],
        [(0, 1, 241.5, 0)],
    ),
    "WR 140": (
        305.12,
        43.85,
        5300,
        "shells",
        "Close approaches trigger episodes of dust production. Older arcs lie farther from the stars.",
        [("WR 140 A", 10, 4, 70000, WR), ("WR 140 B", 29, 15, 35000)],
        [(0, 1, 2896, 0.9)],
    ),
    "Cygnus X-1 system": (
        299.59,
        35.2,
        7200,
        "disk",
        "The black hole captures part of a supergiant wind. Gas spirals inward and heats up.",
        [("Cygnus X-1", 21, 0.00009, 0, BH), ("HDE 226868", 40, 22, 31000)],
        [(0, 1, 5.6, 0.018)],
    ),
    "V404 Cygni system": (
        306.02,
        33.87,
        7800,
        "flare",
        "An unstable disk around the black hole brightens in outbursts. This model isolates the close pair.",
        [("V404 Cygni", 9, 0.000038, 0, BH), ("V404 Cygni donor", 0.7, 5.5, 4500)],
        [(0, 1, 6.471, 0)],
    ),
    "SS 433 system": (
        287.95652,
        4.98273,
        18000,
        "jets",
        "A tilted disk launches two jets. Their axis sweeps around like a wobbling top. The compact object's nature is uncertain.",
        [("SS 433 accretor", 7, 0.00003, 0, BH), ("SS 433 donor", 15, 28, 8500)],
        [(0, 1, 13.08, 0)],
    ),
    "PSR B1913+16": (
        288.87,
        16.11,
        21000,
        "waves",
        "The Hulse–Taylor orbit loses energy to gravitational waves. Its period decreases by roughly 76 microseconds per year. Ripples exaggerate this effect.",
        [
            ("PSR B1913+16 A", 1.44, 0.000018, 50000, NS),
            ("PSR B1913+16 B", 1.39, 0.000018, 25000, "Neutron star"),
        ],
        [(0, 1, 0.322997, 0.617)],
    ),
    "PSR J0737-3039": (
        114.46,
        -30.66,
        2400,
        "waves",
        "Both neutron stars have been detected as pulsars. The rotating beams are slowed so you can follow them.",
        [
            ("PSR J0737-3039 A", 1.338, 0.000018, 50000, NS),
            ("PSR J0737-3039 B", 1.249, 0.000018, 40000, NS),
        ],
        [(0, 1, 0.10225, 0.0878)],
    ),
    "AR Scorpii": (
        245.45,
        -22.89,
        380,
        "flash",
        "A magnetic white dwarf sweeps pulses across its red companion.",
        [
            ("AR Sco white dwarf", 0.8, 0.011, 11000, "White dwarf pulsar"),
            ("AR Sco companion", 0.3, 0.35, 3200),
        ],
        [(0, 1, 0.1485, 0)],
    ),
    "HM Cancri": (
        121.6,
        15.46,
        1600,
        "stream",
        "These compact remnants complete an orbit in just over five minutes. A stream can strike the accretor directly.",
        [
            ("HM Cancri A", 0.6, 0.013, 35000, WD),
            ("HM Cancri B", 0.25, 0.025, 20000, WD),
        ],
        [(0, 1, 321.5 / 86400, 0)],
    ),
    "Procyon": (
        114.83,
        5.22,
        11.46,
        "orbit",
        "The cooling companion is the exposed core of a star that evolved faster than the bright primary.",
        [("Procyon A", 1.48, 2.05, 6530), ("Procyon B", 0.59, 0.012, 7740, WD)],
        [(0, 1, 40.84 * Y, 0.398)],
    ),
    "Luhman 16": (
        162.31,
        -53.32,
        6.5,
        "orbit",
        "Patchy clouds change the infrared light of these nearby brown dwarfs as they spin.",
        [("Luhman 16 A", 0.033, 0.1, 1350, BD), ("Luhman 16 B", 0.028, 0.1, 1200, BD)],
        [(0, 1, 26.6 * Y, 0.34)],
    ),
    "Gliese 229": (
        92.64,
        -21.86,
        18.8,
        "orbit",
        "The faint companion resolves into two brown dwarfs. The outer path around the red dwarf is illustrative.",
        [
            ("Gliese 229 Ba", 0.036, 0.1, 900, BD),
            ("Gliese 229 Bb", 0.032, 0.1, 800, BD),
            ("Gliese 229 A", 0.58, 0.55, 3700),
        ],
        [(0, 1, 12.13, 0.23), (-1, 2, 250 * Y, 0.4)],
    ),
    "Kepler-47": (
        295.31,
        46.92,
        3400,
        "orbit",
        "Three planets follow wider paths around the same two stars.",
        [("Kepler-47 A", 0.96, 0.96, 5636), ("Kepler-47 B", 0.34, 0.35, 3360)],
        [(0, 1, 7.448, 0.023)],
    ),
    "TOI-1338": (
        92.08,
        -59.54,
        1320,
        "orbit",
        "A planet crosses a moving star, so the interval between transits varies. A second planet was found through stellar velocities.",
        [("TOI-1338 A", 1.13, 1.33, 6050), ("TOI-1338 B", 0.31, 0.31, 3300)],
        [(0, 1, 14.608, 0.156)],
    ),
    "PSR B1957+20": (
        299.9,
        20.8,
        6500,
        "strip",
        "The Black Widow pulsar heats and strips its tiny companion. Escaping gas can block radio pulses.",
        [
            ("Black Widow pulsar", 1.6, 0.000018, 50000, NS),
            ("Black Widow companion", 0.025, 0.23, 2900),
        ],
        [(0, 1, 0.382, 0)],
    ),
    "PSR J1023+0038": (
        155.95,
        0.64,
        4500,
        "redback",
        "A redback pulsar alternates between radio pulses and episodes with an accretion disk. Radiation heats the facing hemisphere.",
        [
            ("Redback pulsar", 1.7, 0.000018, 50000, NS),
            ("Redback companion", 0.24, 0.39, 5500),
        ],
        [(0, 1, 0.198, 0)],
    ),
    "Hercules X-1": (
        254.46,
        35.34,
        21000,
        "columns",
        "In this X-ray binary, the magnetic field channels hot gas toward the poles of an accreting neutron star.",
        [("Her X-1 pulsar", 1.4, 0.000018, 50000, NS), ("HZ Herculis", 2.2, 2.7, 8000)],
        [(0, 1, 1.7, 0)],
    ),
}

SINGLES = [
    (
        "Van Maanen's Star",
        12.29,
        5.39,
        14,
        0.68,
        0.011,
        6200,
        WD,
        "A cool white dwarf shows traces of heavy elements from accreted debris.",
    ),
    (
        "ZTF J1901+1458",
        285.46,
        14.97,
        130,
        1.33,
        0.0031,
        46000,
        WD,
        "A massive magnetic white dwarf packs more mass than the Sun into a sphere comparable in size to the Moon.",
    ),
    (
        "WISE 0855-0714",
        133.78,
        -7.24,
        7.4,
        0.006,
        0.1,
        250,
        BD,
        "This very cold neighbor radiates mostly in the infrared. Cloud colors are illustrative.",
    ),
    (
        "Teide 1",
        56.82,
        24.37,
        440,
        0.052,
        0.15,
        2600,
        BD,
        "Lithium in the spectrum of this Pleiades member helped establish its substellar nature.",
    ),
    (
        "WR 102",
        266.4,
        -26.2,
        9800,
        16,
        0.6,
        200000,
        WR,
        "An extremely hot stripped star drives a powerful wind.",
    ),
    (
        "WR 124",
        287.79,
        16.86,
        15000,
        30,
        10,
        45000,
        WR,
        "Ejected knots surround this runaway star in the nebula M1-67.",
    ),
    (
        "WR 134",
        302.77,
        36.67,
        6000,
        18,
        5,
        63000,
        WR,
        "A structured wind produces changing emission lines.",
    ),
    (
        "Mira",
        34.84,
        -2.98,
        300,
        1.2,
        330,
        2900,
        "Long-period variable",
        "The cool giant swells and fades over about eleven months. Its companion is omitted.",
    ),
    (
        "R Coronae Borealis",
        237.85,
        28.16,
        4600,
        0.8,
        75,
        6900,
        "Dust variable",
        "Fresh carbon dust can hide the star before slowly dispersing.",
    ),
    (
        "Delta Cephei",
        337.29,
        58.42,
        890,
        5,
        43,
        5900,
        "Cepheid",
        "A fast rise and slower decline repeat every 5.37 days. Cepheid periods help determine distances.",
    ),
    (
        "V838 Monocerotis",
        106.02,
        -3.85,
        20000,
        8,
        380,
        3200,
        "Light echo",
        "Light from the 2002 outburst illuminates successive layers of surrounding dust.",
    ),
    (
        "Tabby's Star",
        301.56,
        44.46,
        1470,
        1.43,
        1.58,
        6750,
        "Irregular dips",
        "Irregular dips are stronger at blue wavelengths, consistent with fine obscuring dust.",
    ),
    (
        "R Sculptoris",
        21.74,
        -32.54,
        1200,
        1.5,
        300,
        2600,
        "Carbon star",
        "A companion shapes escaping material into a spiral inside a detached shell.",
    ),
    (
        "Przybylski's Star",
        177.31,
        -46.7,
        355,
        1.5,
        1.9,
        6600,
        "Magnetic Ap star",
        "Unusual concentrations of rare earths mark the spectrum. Colored patches illustrate chemical variations.",
    ),
    (
        "SIMP J01365663+0933473",
        24.24,
        9.56,
        20,
        0.012,
        0.12,
        1100,
        "Free-floating world",
        "Rapid rotation carries clouds across this isolated object near the planet and brown dwarf boundary.",
    ),
    (
        "PSO J318.5-22",
        318.53,
        -22.86,
        80,
        0.008,
        0.14,
        1160,
        "Free-floating world",
        "This young planetary-mass object glows with residual heat without a nearby sun.",
    ),
    (
        "S5-HVS1",
        343.72,
        -51.2,
        29000,
        2.35,
        2,
        9600,
        "Hypervelocity star",
        "Its trajectory points back toward the Galactic center. A close encounter with the central black hole may have ejected it.",
    ),
]
WORLDS = {
    "Kepler-47": [
        ("b", 0.296, 49.51, 3.05),
        ("d", 0.7, 187.35, 7),
        ("c", 0.964, 303.16, 4.7),
    ],
    "TOI-1338": [("b", 0.46, 95.17, 6.85), ("c", 0.79, 215.5, 8)],
    "WD 1856+534": [("b", 0.0204, 1.408, 10.4)],
    "KELT-9": [("b", 0.0346, 1.481, 21.2)],
    "GJ 1214": [("b", 0.0141, 1.58, 2.74)],
}
NEBULAE = [
    (
        "Hourglass Nebula",
        204.9,
        -67.38,
        8000,
        1,
        "Twin lobes narrow to a bright waist around an aging star.",
    ),
    (
        "Necklace Nebula",
        295.44,
        16.95,
        15000,
        2,
        "Dense knots mark a ring of gas ejected by a close pair.",
    ),
    (
        "Boomerang Nebula",
        191.51,
        -54.52,
        5000,
        2,
        "Rapid expansion cools gas in this bipolar outflow below the microwave background temperature.",
    ),
    (
        "Red Rectangle Nebula",
        94.99,
        -10.64,
        2300,
        1,
        "Dust scatters light along the walls of two opposing cones.",
    ),
    (
        "Homunculus Nebula",
        161.265,
        -59.685,
        7500,
        1.5,
        "The Great Eruption of Eta Carinae expelled two dusty lobes and a thin equatorial skirt.",
    ),
    (
        "Thackeray's Globules",
        174.1,
        -63.35,
        6500,
        6,
        "Compact clouds of cold gas stand out in silhouette against IC 2944.",
    ),
    (
        "Herbig–Haro 24",
        86.56,
        -0.1,
        1350,
        1,
        "Narrow jets from young stars drive luminous shocks into the surrounding gas.",
    ),
    (
        "Barnard 68",
        260.74,
        -23.83,
        500,
        0.5,
        "A dense molecular cloud blocks light from background stars.",
    ),
    (
        "Zeta Ophiuchi bow shock",
        249.29,
        -10.57,
        440,
        3,
        "A moving star pushes a curved shock into interstellar gas.",
    ),
    (
        "M1-67",
        287.79,
        16.86,
        15000,
        6,
        "Clumps of gas around WR 124 trace episodes of mass loss.",
    ),
]
THEORY = {
    "Quark star": (
        "Hybrid star",
        "In the gallery cutaway, gold marks a possible quark core inside a blue mantle of nuclear matter.",
        "Strange star",
        "Vela Pulsar",
    ),
    "Strange star": (
        "Self-bound star",
        "In the gallery cutaway, orange represents self-bound quark matter. The blue electron layer is greatly enlarged.",
        "Quark star",
        "Gravastar",
    ),
    "Boson star": (
        "Transparent lens",
        "Blue shading traces a possible density profile. Background light passes through the center.",
        "Primordial black hole",
        "Wormhole",
    ),
    "Gravastar": (
        "Thin shell",
        "In the gallery cutaway, gold marks the enlarged shell surrounding a vacuum-energy interior.",
        "Primordial black hole",
        "Quark star",
    ),
    "Primordial black hole": (
        "Schwarzschild lens",
        "The shadow and highly bent rays illustrate a nonrotating hole. Its origin cannot be determined from this view.",
        "Gravastar",
        "Boson star",
    ),
    "Wormhole": (
        "Ellis lens · two skies",
        "Blue and amber mark light from opposite sides of a hypothetical throat.",
        "Boson star",
        "Primordial black hole",
    ),
}


def extend(atlas):
    def add(n, ra, dec, dist, category, kind, story, zoom, **extra):
        o = atlas.setdefault(
            n,
            dict(
                name=n,
                category=category,
                classification=kind,
                ra=ra,
                dec=dec,
                distance=dist,
                xyz=SUN + direction(ra, dec) * dist,
                location="Milky Way",
                size="Illustrative extent",
                text=story,
                aliases=[],
                source="https://simbad.cds.unistra.fr/simbad/sim-id?Ident=" + quote(n),
            ),
        )
        o.update(zoom=zoom, **extra)
        return o

    def body(host, spec, story):
        n, mass, radius, temp, *types = spec
        kind = types[0] if types else "Stellar companion"
        h = atlas[host]
        radius_ly = radius * RS * AU
        o = add(
            n,
            h["ra"],
            h["dec"],
            h["distance"],
            "Stars",
            kind,
            story,
            5 * radius_ly,
            xyz=h["xyz"].copy(),
            system=host,
            parent=host,
            location=host,
            radius=radius_ly,
            axis=0,
            period=0,
            e=0,
            inc=0,
            spin=1,
            tilt=0,
            texture="sun",
            temperature=str(temp),
            model=kind,
            solar=mass,
            facts={"Model mass": f"{mass:g} Suns", "Model radius": f"{radius:g} solar"},
        )
        if kind == BH:
            o.pop("temperature")
            o["facts"]["Rendering"] = "Shadow scale schematic"
        if kind == NS:
            o["aliases"].append(
                "Millisecond pulsar"
                if "Widow" in n or "Redback" in n
                else "Binary pulsar"
            )
        return o

    for host, (ra, dec, d, fx, story, specs, pairs) in PAIRS.items():
        h = add(
            host,
            ra,
            dec,
            d,
            "Star systems",
            "Multiple star system",
            story,
            1,
            overview=True,
            system=host,
            pairs=pairs,
            effect=fx,
            members=[s[0] for s in specs],
        )
        if "ra" not in h:
            h.update(
                ra=atlas[specs[0][0]].get("ra", ra),
                dec=atlas[specs[0][0]].get("dec", dec),
            )
        if host.endswith(" system") and specs[0][0] in atlas:
            primary = atlas[specs[0][0]]
            h.update(xyz=primary["xyz"].copy(), distance=primary["distance"])
        h.setdefault("facts", {})["Stars"] = str(len(specs))
        h["text"] += (
            "\n\nUse the binary panel to select a pair. Masses, radii and orbital elements are approximate model inputs. Orientations and initial phases are illustrative."
        )
        for spec in specs:
            body(host, spec, story)
        masses = dict(enumerate(s[1] for s in specs))
        h["pair_axes"] = []
        for i, (l, r, p, e) in enumerate(pairs):
            masses[-i - 1] = masses[l] + masses[r]
            h["pair_axes"].append((masses[-i - 1] * (p / Y) ** 2) ** (1 / 3))
        h["masses"] = masses
        h["zoom"] = AU * h["pair_axes"][0] * 3.6 * (1 + pairs[0][3])
    atlas["PSR J0737-3039"]["aliases"] = ["Double pulsar"]
    atlas["PSR B1913+16"]["aliases"] = ["Hulse-Taylor binary"]
    atlas["SS 433"].setdefault("links", []).append("SS 433 system")
    atlas["SS 433 system"]["links"] = ["SS 433"]
    for n, ra, dec, d, m, r, t, k, story in SINGLES:
        o = add(
            n,
            ra,
            dec,
            d,
            "Planets" if k == "Free-floating world" else "Stars",
            k,
            story,
            1,
        )
        body(n, (n, m, r, t, k), story).update(
            parent="Milky Way", location="Milky Way", solo=True
        )
    atlas["SIMP J01365663+0933473"]["aliases"] += [
        "SIMD J01365663+0933473",
        "SIMP 0136",
    ]
    atlas["PSR B1957+20"]["aliases"].append("Black widow")
    atlas["PSR J1023+0038"]["aliases"].append("Redback")
    atlas["Hercules X-1"]["aliases"] += ["Accreting neutron star", "X-ray binary"]
    for name, ra, dec, d, m, r, t, k, story in [
        (
            "WD 1856+534",
            284.42,
            53.51,
            81,
            0.52,
            0.013,
            4700,
            WD,
            "A giant planet crosses a white dwarf much smaller than itself.",
        ),
        (
            "KELT-9",
            307.86,
            39.94,
            670,
            2.5,
            2.36,
            10170,
            "Hot star",
            "Extreme irradiation breaks molecules apart on the day side of KELT-9 b.",
        ),
        (
            "GJ 1214",
            258.83,
            4.96,
            48,
            0.18,
            0.22,
            3250,
            "Red dwarf",
            "High haze obscures molecular features in the spectrum of this sub-Neptune.",
        ),
        (
            "HL Tauri",
            67.91,
            18.23,
            470,
            1.3,
            2,
            4400,
            "Young star",
            "Dark gaps divide bright rings of dust in this planet-forming disk.",
        ),
        (
            "Fomalhaut",
            344.41,
            -29.62,
            25,
            1.92,
            1.84,
            8600,
            "A star",
            "Collisions among small bodies replenish a narrow outer belt of dust.",
        ),
    ]:
        h = add(
            name,
            ra,
            dec,
            d,
            "Star systems",
            k,
            story,
            AU * 3,
            overview=True,
            system=name,
            facts={"Stars": "1"},
        )
        body(name, (name + " star", m, r, t, k), story)
        if name not in WORLDS:
            belt = [8, 110] if name == "HL Tauri" else [130, 155]
            h["zoom"] = belt[1] * 3 * AU
            add(
                name
                + (" protoplanetary disk" if name == "HL Tauri" else " debris disk"),
                ra,
                dec,
                d,
                "System regions",
                "Dust disk",
                story,
                h["zoom"],
                parent=name,
                system=name,
                belt=belt,
            )
    for name, worlds in WORLDS.items():
        h = atlas[name]
        if "pairs" not in h:
            h["zoom"] = worlds[-1][1] * 3.4 * AU
        for letter, axis, p, r in worlds:
            rad = r * 6371 / 149597870 * AU
            n = name + " " + letter
            o = add(
                n,
                h["ra"],
                h["dec"],
                h["distance"],
                "Planets",
                "Exoplanet",
                h["text"].split("\n")[0],
                5 * rad,
                xyz=h["xyz"].copy(),
                system=name,
                parent=name,
                location=name,
                radius=rad,
                axis=axis,
                period=p,
                spin=p,
                e=0,
                inc=0,
                tilt=0,
                texture="hot" if name == "KELT-9" else "giant",
                facts={
                    "Period": f"{p:g} days",
                    "Orbit": f"{axis:g} AU",
                    "Model radius": f"{r:g} Earth",
                },
            )
            o["source"] = "https://exoplanetarchive.ipac.caltech.edu/overview/" + quote(
                name
            )
            if name.startswith("WD"):
                o["aliases"].append("WD 1856 b")
    for n, ra, dec, d, span, story in NEBULAE:
        add(
            n,
            ra,
            dec,
            d,
            "Nebulae",
            "Gas and dust",
            story,
            span * 2.35,
            span=span,
            sculpt=True,
        )
    atlas["Homunculus Nebula"]["parent"] = "Eta Carinae"
    for n, ra, dec, d, k, story in [
        (
            "HLX-1",
            17.61,
            -46.07,
            290e6,
            "Intermediate-mass black hole candidate",
            "The extreme X-ray luminosity makes this source a candidate for a black hole between stellar and supermassive scales.",
        ),
        (
            "OGLE-2011-BLG-0462",
            269.2,
            -30,
            5200,
            "Isolated black hole candidate",
            "A foreground lens changed both the brightness and apparent position of a background star.",
        ),
    ]:
        add(
            n,
            ra,
            dec,
            d,
            "Black holes",
            k,
            story,
            1.65,
            location="ESO 243-49" if n == "HLX-1" else "Milky Way",
        )["aliases"].append(k)
    for i, (n, (view, caption, first, second)) in enumerate(THEORY.items()):
        o = add(
            n,
            10 + i * 30,
            65,
            15000,
            "Theoretical Objects",
            "Speculative · " + view,
            caption,
            1.6,
            location="Hypothetical",
            speculative=True,
            illustration=(
                "Quark star",
                "Strange star",
                "Gravastar",
                "Boson star",
                "Wormhole",
                "Primordial black hole",
            ).index(n),
        )
        o.update(
            source="Theoretical objects",
            distance="Illustrative anchor",
            size="Diagram only",
            links=[first, second],
        )
        del o["ra"], o["dec"]

    for o in atlas.values():
        k = o.get("model")
        if o.get("pairs"):
            o["group"] = "Binaries"
        elif k in (WD, "White dwarf pulsar", BD, WR):
            o["group"] = {BD: "Brown dwarfs", WR: "Wolf–Rayet"}.get(k, "White dwarfs")
        elif k in (
            "Cepheid",
            "Long-period variable",
            "Dust variable",
            "Light echo",
            "Irregular dips",
            "Carbon star",
            "Magnetic Ap star",
        ):
            o["group"] = "Variables"
    for n, ra, dec, d, k, zoom, story in [
        (
            "NGC 4650A",
            191.0,
            -40.7,
            150e6,
            "Polar ring galaxy",
            210000,
            "A star-forming ring circles nearly at right angles to the central galaxy.",
        ),
        (
            "AT2019qiz",
            71.66,
            -10.23,
            215e6,
            "Tidal disruption event",
            12,
            "Tides stretched a passing star into debris. Some gas returned toward the black hole and powered a flare.",
        ),
        (
            "GW170817",
            197.45,
            -23.38,
            130e6,
            "Kilonova",
            12,
            "Two neutron stars merged. Radioactive decay heated fast ejecta, creating a glow that shifted toward red.",
        ),
    ]:
        add(
            n,
            ra,
            dec,
            d,
            "Galaxies" if n == "NGC 4650A" else "Events",
            k,
            story,
            zoom,
            cosmic=True,
            location="Beyond the Local Group",
            z=None,
            diam=None,
            why=story,
            lookup=n,
            facts={"View": "Illustrative"},
        )["aliases"].append(k)
