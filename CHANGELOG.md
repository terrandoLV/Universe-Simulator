# Universe Simulator changelog

## Unreleased

- Added 17 screenshots of the atlas, object panels, Universe Academy and cosmic map to the [README](README.md#screenshots-from-v130) so you can preview the simulator before downloading.

## [v1.3.0](https://github.com/terrandoLV/Universe-Simulator/releases/tag/v1.3.0) · 2026-12-23

- Replaced gallery screenshots with telescope observations, survey fields, data charts and credited illustrations. The three stellar cutaways are unchanged.
- Enlarged pictures show full credits. **Open source** leads to the archive or research paper, and **Terms** opens the applicable license or usage policy.
- Asteroids, comet nuclei and small moons now have rotating, irregular shapes and individual terrain. Look for Vesta’s equatorial grooves, Phobos’s impact basin and the joined lobes of 67P and Arrokoth. Rocky worlds without maps no longer reuse the Moon’s surface.

## [v1.2.0](https://github.com/terrandoLV/Universe-Simulator/releases/tag/v1.2.0) · 2026-12-22

### Added

- **Binary controls** let you explore 28 systems. Follow a companion, switch between nested pairs, drag through an orbit or play it backward. Compare masses and radii, show velocity and gravity directions, or turn Algol edge-on and watch the light curve dip.
- **Two moving suns** illuminate circumbinary worlds. Visit Kepler-47 and TOI-1338, then compare a planet around a white dwarf with a free-floating world.
- **Stellar interactions** show gas streams, accretion disks, colliding winds, nova flashes, pinwheel dust and two rotating pulsars. These effects and the Roche outlines are illustrative.
- The **offline atlas** now has 614 entries and 140 new gallery views. Browse stellar types, ten new gas and dust formations, merger debris and a polar ring galaxy. Six speculative models have their own Theoretical Objects category.
- **Universe Academy** adds three guided courses and 15 stops on binary motion, compact stars and stellar debris, with quizzes and bookmarks.
- **Black hole lensing** bends the surrounding star field and brings the far side of the accretion disk into view above and below the shadow. Orbit a black hole to see the arcs change with your viewing angle.
- **Pulsars and magnetars** now have textured surfaces, bright poles, curved magnetic field lines and rotating beams. Pulsars shine blue-white and magnetars glow amber.
- **Quasars, blazars, microquasars and radio galaxies** show continuous jets with bright knots moving outward. Radio jets line up with their lobes. You can also see jets at M87*, the Centaurus A black hole, GRO J1655-40 and GRS 1915+105, and in the wider views of M87, Centaurus A and 2MASX J23453268-0449256.

### Changed

- **Theoretical Objects** now have six new models. The quark star, strange star and gravastar show complete surfaces in 3D. Their gallery pictures retain the cutaways. Compare a transparent boson star with a black hole shadow and look through an Ellis wormhole toward a second sky. Close-up views are labeled speculative and omit the physical scale.
- Choose **Read** to jump to the field notes in 75 articles. The 46 new guides explain unusual stars, compact binaries, stellar explosions and theoretical objects, including which details come from observations and which depend on a model.
- The **Milky Way** has a luminous white core, rose and violet inner arms, and blue gas filaments that follow the warped outer disk. The glow softens edge-on. Star glints and fine gas strands fade as you move in for a closer look.
- **Accretion disks** show moving bands of gas that orbit faster near the inner edge. The approaching side looks brighter. GRS 1915+105 has a blue-white disk, while the dormant Gaia BH1, BH2 and BH3 show a faint outline without a bright disk.
- Arrival angles give a clearer view of black hole shadows, disks and jets. Jet length and apparent disk size decrease gradually as you zoom out.
- Press **Space** to pause the disk, beam and jet animations. Press **Tab** to hide the interface while keeping the effects visible.

### Fixed

- **Neutron stars** stay visible beyond two light-years. As you zoom out, the beams and magnetic field lines fade while the star shrinks to a point. Selection rings and labels now sit clear of the enlarged surface.
- **PSR B1257+12** keeps its beams centered on the pulsar when you visit its planets. The star also stays visible during the transition from a close-up to a distant system view.
- Visited stars, planetary systems and local black holes retain a point of light when their detailed models become too small to see. The black hole transition accounts for window size.

### Rendering and tests

- The renderer reuses precomputed light paths for a nonrotating black hole. The [modeling notes](SOURCES.md#black-hole) explain the limits of background lensing and the illustrative colors, sizes and motion.
- Expanded zoom tests to check the rendered star and both beams independently of labels and selection rings. Additional checks cover distant stars, planetary systems, black holes and quasars.
- Tested 21 black hole and quasar views at seven camera settings each and checked 731 zoom cases on each of the Low, Medium and High presets.

## [v1.1.0](https://github.com/terrandoLV/Universe-Simulator/releases/tag/v1.1.0) · 2026-12-21

### Added

- The **Magellanic Stream** now trails from both Magellanic Clouds in two branching bands of gas. Blue and violet filaments trace denser knots and fade toward the tips. The guide curves follow the trails.
- **Smith Cloud** has a dense head and a diffuse tail. **Sagittarius B2**, the **Orion Molecular Cloud Complex**, the **Central Molecular Zone** and the **Radcliffe Wave** have distinct patterns of gas, dust and bright knots.
- Dark dust in the **Great Rift** obscures the glow behind it. The **Local Bubble** and **Fermi Bubbles** have translucent shells, and the **North Polar Spur** follows a curved radio emission arc.
- Young stars trace the tilted **Gould Belt**. The **Sagittarius Stellar Stream** and **M31 Giant Stellar Stream** form extended arcs of stars and diffuse light.
- The **Galactic Warp** bends the outer Milky Way disk above and below its central plane. Stars, gas and dust follow the same bend.
- Included this changelog in both editions and expanded the [modeling notes](SOURCES.md) to explain the illustrative colors, depths and shapes.

### Changed

- Eleven large features stay faint in the background so the Milky Way, Andromeda and nearby objects remain easy to see. Selecting one restores its full brightness over 0.28 seconds. Switching targets reverses the fade without regenerating the model.
- This behavior applies to the Magellanic Stream, both stellar streams, Fermi Bubbles, Galactic Warp glow, Central Molecular Zone, Radcliffe Wave, Great Rift, Local Bubble, North Polar Spur and Gould Belt. The underlying disk keeps its shape. Smith Cloud, Sagittarius B2 and the Orion Molecular Cloud Complex retain their brightness when selection changes.
- Travel now frames each structure from an angle that shows its shape. Nearby guide outlines fade to reveal the model. Turn on **Background stars** to see these structures outside Sky mode.

### Rendering and tests

- Added distance fading and quality-dependent detail. Nearby models load on approach and reuse cached geometry. The background cache now tracks brightness transitions.
- Extended fixed-camera checks across Low, Medium and High to verify dimming, stable textures and restoration after reselection.

## [v1.0.1](https://github.com/terrandoLV/Universe-Simulator/releases/tag/v1.0.1) · 2026-12-21

### Changed

- Both editions now include [Space Atmosphere](https://opengameart.org/content/space-atmospere) by [Alexandr Zhelanov](https://soundcloud.com/alexandr-zhelanov) under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The unchanged recording loops offline without a separate download.
- Simplified Windows packaging to use the same recording as the source edition and verify it during the build. Updated music credits, build instructions and playback checks.
- Added a direct download link for the latest Windows package to the README.

## [v1.0.0](https://github.com/terrandoLV/Universe-Simulator/releases/tag/v1.0.0) · 2026-12-21

### Initial release

- Explore 474 named objects in 3D, from the Solar System and nearby planetary systems through the Milky Way, Andromeda and the cosmic web.
- Search the atlas, follow orbital paths, explore constellation patterns, compare sizes and measure distances. Browse an offline gallery and save favorite destinations.
- Inspect detailed nebulae, supernova remnants, star clusters and black holes. Nearby formations retain their detail when another object is selected.
- Follow 15 Universe Academy courses with 155 chapters, five quick tours, quizzes, saved progress and optional Windows narration.
- Choose from three graphics presets. The standalone Windows x64 package runs without a separate Python installation. Matching source, build scripts, license notices and checksums accompany the release.
