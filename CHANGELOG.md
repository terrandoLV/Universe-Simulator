# Universe Simulator changelog

## Unreleased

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
