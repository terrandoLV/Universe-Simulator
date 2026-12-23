# License and attribution guide

Universe Simulator is a collection of code, astronomical catalogs and educational media. Keep the notices for each component with any copies. The reference links in [SOURCES.md](SOURCES.md) and [the gallery index](data/gallery.json) describe the science and the origins of the illustrations. Linking a reference does not grant rights to material on that site.

## Offline gallery

Retain the [per-image record](data/gallery.json) and [source notes](SOURCES.md#picture-gallery) with copies of the gallery. The records give the creator, source, changes and applicable license or usage policy. Artwork from outside contributors is excluded from the blanket licenses for project code and original educational content. Check the indicated policy before using images in advertising, merchandise or other contexts outside this educational release. No institution endorses this simulator.

## Original work

- **Software** — Python, GLSL shaders, batch launchers and generation tools are released under [GNU GPL version 3 only](LICENSE) (GPL-3.0-only). The software is provided without warranty. When distributing a compiled version, follow section 6 of the GPL for the corresponding source and preserve relevant dependency notices.
- **Educational content** — Original lesson text, atlas descriptions, illustrations, gallery renders, and diagrams are released under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Credit “Universe Simulator contributors”, identify the work and link to the project or source where available. Keep the license link, indicate changes and share adaptations under the same license. Underlying material retains the terms below. These licenses do not assert ownership of scientific facts or third-party material.

## Music

[Space Atmosphere](https://opengameart.org/content/space-atmospere) by [Alexandr Zhelanov](https://soundcloud.com/alexandr-zhelanov) is licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The original MP3 is included unchanged and loops during playback. The recording retains its own license.

## Included data and artwork

| Files | Source and terms | Adaptation |
| --- | --- | --- |
| `data/sky.json`, `stars.json`, `constellations.json` and gallery 072–096 | David Nash / Astronexus, [HYG v4.1](https://github.com/astronexus/HYG-Database/tree/main/hyg/CURRENT), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | Selected stars, unit conversions, adjusted distances, guide lines, annotations and chart projections |
| `data/expansion.json`, `data/survey.json` and OpenNGC-derived fields and views | Mattia Verga and [OpenNGC contributors](https://github.com/mattiaverga/OpenNGC), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) | Subsets, coordinate conversions, distance estimates and educational annotations |
| Eleven JPEGs in `assets/textures/` excluding `wmap.jpg` | [Solar System Scope](https://www.solarsystemscope.com/textures/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Renamed maps, projected onto model bodies, lit, scaled and sometimes recolored |
| `assets/textures/wmap.jpg` and gallery 328, 361 and 362 | NASA / WMAP Science Team, [mission](https://science.nasa.gov/mission/wmap/wmap-overview/), [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) | Microwave sky sampled onto a shell, framed or annotated for education. NASA material is excluded from the project license grants. No endorsement is implied. |

The gallery uses “Meridian” and “Meridian Atlas” as earlier names for project illustrations. The [catalog notes](SOURCES.md) describe the science references, including the NASA Exoplanet Archive, JPL, CDS and ESA.

## Installed dependencies

The repository contains source and resources. The installer fetches packages separately. The following versions were used to test this copy. See each installed distribution for its full notices and any additional bundled-library terms.

| Package | Tested version | License |
| --- | --- | --- |
| [NumPy](https://numpy.org/doc/stable/license.html) | 2.5.5 | BSD-3-Clause with additional component notices |
| [pygame-ce](https://pypi.org/project/pygame-ce/) | 2.5.8 | LGPL-2.1-or-later |
| [ModernGL](https://github.com/moderngl/moderngl) | 5.13.0 | MIT |
| [glcontext](https://github.com/moderngl/glcontext) | 3.3.0 | MIT |

The Windows voice feature calls the locally installed speech engine. The source archive excludes the Python runtime, voice files, platform fonts and executables. The Windows build includes a Python runtime and the packages listed above. Its Licenses folder includes their notices, the pygame-ce source archive, and PyInstaller and hook notices. The original icon is covered by the project artwork license.

## Windows packaging

The Windows launcher uses [PyInstaller](https://pyinstaller.org/en/stable/license.html) with the unmodified bootloader under its distribution exception. Python’s bundled license covers interpreter components and describes conditions for the Microsoft runtime. See Licenses/Python.txt in the Windows release.

The [media notices](tools/windows/notices/) supplement the pygame-ce source distribution’s notices for SDL and its companion libraries, FreeType, graphics and audio codecs. These third-party notices retain their own terms. The Windows package includes the original pygame-ce source under LGPL-2.1-or-later. No restriction on debugging modifications to the library is imposed. See the [build guide](tools/windows/BUILD.md) in the source distribution.
