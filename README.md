# Universe Simulator

Fly from Earth to the moons of Saturn, visit nearby planetary systems and cross the Local Group to Andromeda and beyond in a native Python desktop window. The atlas runs offline after installation. A mouse with a wheel and a middle button gives the full set of controls.

## [Download for Windows x64 (standalone ZIP)](https://github.com/terrandoLV/Universe-Simulator/releases/latest/download/Universe_Simulator_GitHub_Windows_x64.zip)

Extract the entire ZIP and open `Universe Simulator.exe`. Keep the adjacent `_internal` directory. No separate Python installation is needed. See [Windows build instructions](tools/windows/BUILD.md) to create your own executable.

**Run from source on Windows** • Install 64-bit Python 3.11 or newer, run `install.bat`, then open `launch.bat`. You need desktop OpenGL 3.3. Press **/** to search for Orion Nebula, **Y** for lessons or **U** for the observable universe. For the cosmic map, press **M** and choose **Cosmic map**.

[Changelog](CHANGELOG.md) · [Installation](#start-on-windows) · [First trip](#a-first-trip) · [Manual setup and tests](#run-from-source) · [Sources](SOURCES.md) · [Licensing](THIRD_PARTY.md)

## Screenshots from v1.3.0

![Saturn and its rings against the Milky Way, with the atlas navigation controls visible](docs/screenshots/saturn.png)

Select any screenshot to open the full 1600 × 960 view.

### Using the simulator

| **Object information** | **Travel and camera controls** |
| --- | --- |
| ![Earth with its photograph, measurements and comparison tools](docs/screenshots/earth.png) | ![Saturn with the travel, camera and favorites buttons](docs/screenshots/saturn-panel.png) |
| **Universe Academy · Courses** | **Inside a lesson** |
| ![Academy course cards and difficulty filters](docs/screenshots/academy.png) | ![A guided stop at M87* with the lesson text and navigation controls](docs/screenshots/lesson.png) |
| **Observable universe · U** | **Cosmic map · M → Cosmic map** |
| ![Three-dimensional cosmic web with labeled distant galaxies](docs/screenshots/universe.png) | ![Horizon projection with radius and target selection controls](docs/screenshots/cosmic-map.png) |

<details>
<summary>Image credits for the interface thumbnails</summary>

Earth by NASA/NOAA, Saturn by NASA/JPL/Space Science Institute, and the Milky Way by Meridian Atlas ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)). Jupiter by NASA, ESA, J. DePasquale (STScI) and A. Simon (NASA-GSFC), Betelgeuse by ESO/M. Montargès et al., and M87* by the EHT Collaboration ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). See the [gallery records](data/gallery.json) for original sources, framing and reuse terms.

</details>

### Exploring the atlas

| **Milky Way** | **Andromeda** |
| --- | --- |
| ![Our galaxy with labeled spiral arms and the Sun](docs/screenshots/milky-way.png) | ![Andromeda and its satellite galaxies](docs/screenshots/andromeda.png) |
| **M87* · Black hole** | **Crab Pulsar** |
| ![A glowing disk and jets around the black hole in M87](docs/screenshots/m87.png) | ![Pulsar beams and magnetic field lines inside the Crab Nebula](docs/screenshots/crab-pulsar.png) |
| **Ring Nebula** | **Orion Nebula** |
| ![A bright shell of gas around the central star](docs/screenshots/ring-nebula.png) | ![A pink and blue star-forming cloud in Orion](docs/screenshots/orion.png) |
| **Algol · Binary stars** | **Arrokoth · Contact binary** |
| ![Two stars in the Algol system with their orbital paths](docs/screenshots/algol.png) | ![The two joined lobes of Arrokoth](docs/screenshots/arrokoth.png) |
| **Pillars of Creation · Eagle Nebula** | **Wormhole · Theoretical model** |
| ![Dark columns of gas against the bright Eagle Nebula](docs/screenshots/pillars.png) | ![Simulated gravitational lensing around a wormhole](docs/screenshots/wormhole.png) |

## License

Original code is licensed under [GNU GPL version 3 only](LICENSE) (`GPL-3.0-only`) and comes without warranty. Original educational text and illustrations use [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See [credits and usage terms](THIRD_PARTY.md) for the catalogs, gallery, soundtrack, textures and dependencies.

## Music

[Space Atmosphere](https://opengameart.org/content/space-atmospere) by [Alexandr Zhelanov](https://soundcloud.com/alexandr-zhelanov) is licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The original MP3 is included unchanged and loops during playback. Both editions play offline.

## Universe Academy

Press **Y** or click **Tours** for 18 guided courses with 170 chapters. **Quick tours** retains the five shorter routes. Start with *Our Cosmic Address*. Browse by difficulty, review completed tours or jump to a bookmark. **First** starts at chapter one. **Resume** restores the most recently visited stop. Card durations are estimates. Reading time varies with the number of pages at each stop.

- Drag the guide window by its title bar. **Continue** takes you through the lesson, full field notes, facts and measurements, then on to the next stop. **Back** revisits a page. Click the photo to enlarge it. **Optional labs** contains the interactive demonstrations. Select **Return to dialogue** to resume reading. Atlas details leaves the lesson.
- Use Left and Right for dialogue pages, Enter to advance, Prev stop and Next stop to jump between destinations, Space to pause playback, F to refocus, Tab to hide the HUD and Esc to close a tool or exit the lesson. The minus button collapses the panel. Select **Show guide** to reopen it.
- Manual waits for you. Automatic uses reading time. Cinematic lengthens journeys, collapses the guide and shows short captions. **Skip flight** completes a trip immediately. Camera controls remain available.
- On Windows, optional **Voice** reads the dialogue pages with local Windows PowerShell and System.Speech. Music softens during narration. It requires an installed voice and defaults to off. A missing speech service leaves text available.
- Finish a route for a completion badge. Take a five-question review or leave it for later. Outside clicks are ignored. Exit quiz or Esc asks you to confirm. Keep playing or Esc returns to your answers. Last scores, bookmarks and progress stay in `%LOCALAPPDATA%/MeridianAtlas/academy.json`. The automated walkthrough `python academy_checks.py` uses temporary in-memory progress.
- Lab buttons step through schematic examples. The light calculator uses the current model distance for nearby Solar System bodies and a 1 AU example for zero, unknown or very large distances. Burst timing, collisions, wavelengths, climates and stellar pathways are illustrative. Historical stops can use modern objects as reference points. Future chapters describe possibilities.

## Universe explorer

Click **Universe** under the location heading for tools, or press **U** to fly straight to the observable horizon. For a guided introduction, choose **Guided tours** and start with Earth. Read each stop in the side panel. Space pauses the tour, Enter advances and Esc ends it. **Skip** finishes the current flight.

| Control | Action |
| --- | --- |
| U / L / G | Observable Universe, Local Group, galaxy view |
| H / B | Solar System as before, or nearest major black hole at cosmic scales |
| K / V / N | Toggle web, void outlines or cosmic names |
| M | Switch between the two galaxy maps and the cosmic map |
| / | Search by name or alias. Try M87, M87*, TON 618 or JADES-GS-z14-0 |
| Backspace / Esc | Restore a location or interrupt a flight |

Click the breadcrumb trail to revisit a parent. Use **Next scale** to move outward. At the horizon it opens the map. In the cosmic map, choose the radius and projection, then click a dot to pin nearby matches before choosing a destination. Related objects in the side panel can belong to overlapping structures.

Select **Compare size** or **Measure distance** under a picture. Click either name to change it and type to filter. The log display compresses diameter ratios so small objects remain visible. True scale can make them smaller than a pixel. Read the size basis under each symbol. Black holes use illustrative nonrotating horizons. The separation is a straight line between model centers at the current simulation time. Schematic anchors have no measured separation.

The timeline is a separate reconstruction. Drag the slider through eleven epochs. Its logarithmic spacing includes a minimum gap for nearby dates. Use **Exit** to return. The lens demonstration, jet particles, band overlays and Bullet Cluster gas and mass diagram are educational illustrations. Distance tint uses measured redshift where available for named sources and illustrative radial colors for the simulated web.

The map uses 9,112 redshift tracers and a seeded network with 20,000, 60,000 or 150,000 decorative points across three scales. Scale layers load on first use. These tracers are scenery. Only the 614 named entries have information panels. The web, void shapes and galaxy models are schematic. See [data and limitations](SOURCES.md#observable-universe) for the distance model and references.

Run `python cosmic_checks.py` in the installed environment for the eight long routes, the new catalog, tours, comparison presets and preset benchmarks. The original `check.py` and `journeys.py` remain available.

## Offline picture gallery

Select any of the 614 objects and click the picture in its information panel to enlarge it. Press Esc or click the close button to return. Each 1024 × 768 JPEG is stored locally in `assets/gallery`. The viewer loads pictures on demand and keeps a small cache.

The enlarged view identifies the image type and its creator. **Open source** opens the cited archive, research paper or reference in your browser. **Terms** opens the applicable license or usage policy. These optional links need internet access. A survey field shows the surrounding sky and may leave the target unresolved. Several components can share a system image. Artist concepts and theory models show possible appearances. See the [gallery notes](SOURCES.md#picture-gallery).

## Start on Windows

1. If using the ZIP, extract the entire folder to a writable location. Keep the assets, data and shaders folders next to main.py.
2. Install 64-bit [Python](https://www.python.org/downloads/) 3.11 or newer if needed. Choose “Add Python to PATH”. Python 3.12 was used for testing.
3. Double-click **install.bat** once. This creates a local .venv and downloads NumPy, Pygame Community Edition, ModernGL and its small context dependency. Internet access is needed for a fresh installation.
4. Double-click **launch.bat**. The launcher also calls the installer if the local environment is absent.

On Windows the launcher requests high performance for private copies of Python in the virtual environment. Existing overrides are respected. Run `.venv/Scripts/python.exe main.py --default-gpu` to skip the preference request. Settings shows the active renderer.

The graphics driver must expose desktop OpenGL 3.3 or later. The window is resizable. The white interface follows Windows display scaling and renders text and icons at native pixel resolution. Gold marks key objects and pink marks nebulae on the map. For comfortable reading use at least 1024 × 640. The ZIP excludes the machine-specific Python environment.

## Run in PyCharm

Open the extracted **Universe Simulator** folder as your project. Choose the existing interpreter `.venv/Scripts/python.exe` created by install.bat. Right-click **main.py** and select **Run 'main'**. Use the project folder as the working directory.

## A first trip

- **Follow the Magellanic Stream.** Search for it with **/** and press Enter. Orbit to see the gas trails from both Magellanic Clouds. Select a neighboring object to see the trails fade into the background. Keep **Background stars** enabled.

- **Try a planetary journey.** Press **/**, type Earth and press Enter. Open the Moon through the Explore section of Earth's article. Choose Solar System in the breadcrumb trail, then Saturn. Scroll Saturn's article to visit Titan. Press Backspace to return.
- **Visit another sun.** Search TRAPPIST-1, then open planet e. Use **Travel & orbits** to change journey speed, switch on a slow arrival orbit, or advance the system by one simulated day per second. Use real time or pause for a steady close-up.
- **Cross the Local Group.** Press **L**, then select Andromeda Galaxy and press **T**. Its article links to NGC 206, star clusters and the nucleus. **B** visits M31* from here. Search Earth to return home. Searching M31 distinguishes the galaxy from the Andromeda constellation.

- **Find home.** Click the gold Sun marker to open its record. Double-click it or choose **Travel to object** for a close view. Press **H** for an overview of the Solar System.
- **Stand inside Orion.** Press **C**. The viewpoint is at the Sun, close enough to Earth for the same stellar pattern. Hover over principal stars for distances. Choose **Explore in 3D** and drag with the right button. Watch the Belt separate in depth. **Earth view** restores the pattern.
- **Explore a nursery.** Press **/**, type **M42**, then press Enter. Compare the Orion Nebula with the Tarantula Nebula, then look up R136 and R136a1. These last three objects share a host galaxy at very different scales.
- **Visit the center.** Press **B** and drag to tilt the disk around Sagittarius A*. Search for Fermi Bubbles to see the reach of gamma-ray emission on a much larger scale.
- **Look beyond the disk.** Press **M** and choose **Satellite overview**. The Milky Way, Large Magellanic Cloud and Small Magellanic Cloud are displayed together. Press **G** to return.

## Reading the new views

Press **I** and open **Theoretical Objects**. Rotate the quark star, strange star and gravastar to see their surfaces. Open each gallery picture to explore the proposed interior. Follow a background star through the center of the Boson star, then compare the two skies in Wormhole. These speculative illustrations have no measured position or scale.

Choose **Read** in an object panel to jump to its field notes. Use the mouse wheel or Page Down to continue and **Top** to return to the picture. In a binary system choose **Article** first. The 46 guides are available in 75 articles because components share their system’s explanation. See [model assumptions and references](SOURCES.md#theoretical-objects).

## Binary stars and exotic objects

Open **I → Binaries**, choose **Algol** and travel there. Choose **Edge-on** and **Play**. After three quarters of a cycle the cooler star blocks the hot primary. Watch the light curve dip. Turn the view above the orbital plane to see why the eclipses disappear.

- Choose a component to follow it. **System** returns to the selected pair. In Castor, switch from Pair 1 to Pair 5 to see how a close pair fits inside a much wider orbit. The numbered pairs run from inner to outer levels.
- **Play** runs one orbit in 20 seconds by default. **Faster**, **Slower** and **Reverse** change that system's motion. Click the speed readout to return to the atlas clock. Drag the horizontal bar to pause and seek within a cycle. **Reset** pauses at the initial orbital configuration. Space pauses or resumes motion.
- **Paths** follows the P shortcut. **Center** marks the active pair’s balance point. **Roche lobes** sketches the approximate regions around the two masses. **Gravity** shows acceleration directions in the orbital plane. **Velocity** shows the direction and relative speed of each orbital motion.
- **Article** opens the gallery, description and links. **Binary controls** returns to the panel. For an existing star such as Sirius, look for its system in the library. SS 433 retains its original wide view and links to the close pair.
- Try **WR 104 system** for spiral dust, **PSR J0737-3039** for two rotating pulsars and **Kepler-47** for worlds with two suns. The library also groups white dwarfs, brown dwarfs, Wolf–Rayet stars and variables. Theoretical Objects are speculative illustrations with invented positions.

Run `python binary_checks.py` to check the hierarchy, time controls, illumination and viewing tools on all graphics presets.

## Navigation

| Control | Result |
| --- | --- |
| Left click a marker or its name | Select and open the information panel |
| Double-click | Make a short approach and orbit the object |
| T / Travel to object | Take a longer, distance-dependent flight |
| O | Toggle free flight and orbit |
| L | Frame the Local Group |
| P | Toggle orbital paths |
| Space | Pause or resume orbital motion |
| Backspace | Revisit the previous viewpoint |
| Right drag | Orbit the target, look around in free flight or turn in sky mode |
| Middle drag | Pan or turn the sky |
| Wheel | Zoom smoothly, adjust the sky field of view, or scroll the panel under the pointer |
| W / S and A / D | Move forward / backward and strafe left / right |
| Q / E | Move down / up along the camera's vertical axis |
| Shift | Triple flight speed |
| F | Recenter on the selection and resume orbiting, or explore a constellation in 3D |
| R / G | Reset to the Milky Way / frame the current galaxy |
| H / B | Solar System / central black hole of the current galaxy |
| C | Open the sky at Orion or switch the selected pattern between sky and 3D |
| F11 | Toggle desktop fullscreen anywhere, including search |
| I | Browse the object library by type. Choose a category, then type to narrow its list |
| Settings or Escape menu | Mute, resume or change the music volume in 5% steps. The track loops offline and the volume is saved locally |
| M | Open or close the map. Click a point to fly there or a marker to visit its object |
| / | Open search. Type part of a name, an alternate name or an identifier |
| Up / Down, Enter | Select and visit a search result |
| Tab | Hide or show the interface. In search, cycle the filters |
| Page Up / Page Down | Scroll the open article |
| Escape | Close an overlay, cancel a journey or open the menu |

The top-right bookmark opens favorites. The adjacent sliders open graphics, sensitivity and layer controls. Close the article with **×** to keep exploring the selected object across the full window. **Object details** reopens it. **Previous location** restores the prior viewpoint and selection. The menu has an exit button. The bottom-left scale estimates distances in the plane of the orbit target. Speed is in light-years per second of navigation. Sky mode locks the camera to the Sun and uses directional input to turn.

## Reading the map and catalog

Hover over a map marker to highlight it. Click a crowded group to see its members ordered by distance from the pointer. Hover over a name to locate it, then click to travel. Use the wheel or Prev and Next to browse longer lists. Escape dismisses the list first. Isolated markers still take you straight to the object.

The atlas has 614 records, including 69 planets and isolated worlds, 23 moons, 12 smaller Solar System bodies and 25 constellations. The extrasolar families include Alpha Centauri, with Proxima available as a separate nested system. Search also acts as a destination menu. Select a category, Favorites or Recent. Try Veil Nebula or Cygnus Loop for the same remnant, and B327 or B037 for the same cluster. Constellation member names and Hipparcos identifiers can also lead to their pattern. Only curated targets have articles.

Mly means million light-years. Local Group distance labels use Earth as the reference, and distant galaxy disks are enlarged up to four times for legibility. The map opens on the nearer galaxy. Switch maps using the Milky Way and Andromeda tabs. The highlighted ring in Andromeda is the 10 kpc star-forming ring. A light-year (ly) is a distance. AU denotes the mean Earth–Sun separation. Solar radii, masses and luminosities express sizes, masses and radiated power relative to the Sun. Temperatures are in kelvin. Right ascension (RA) and declination (Dec) give a direction in the sky. The angular extent for a constellation describes its illustrated guide field. Stars that look close together can be thousands of light-years apart.

**Object sizes and brightness are exaggerated.** The decorative points, color, dust, cloud shapes, boundaries, illustrative accretion disk and particle motion are visual aids. The galaxy is a four-arm teaching model with a 100,000 ly disk and the Sun 26,700 ly from the center. Galaxy structure is still under study. Sky mode uses real catalog directions for 5,854 stars with a faint schematic Galactic background. The map projects positions onto the Galactic plane and marks an off-map camera at the rim.

The local JSON files contain approximate data and field notes. See [SOURCES.md](SOURCES.md) for references, coordinate conventions, data licensing and limits. The app does not run a gravity simulation or predict the sky for a particular date, location or time.

## Performance and troubleshooting

| Preset | Procedural stellar population | Effects |
| --- | ---: | --- |
| Low | 15,000 | Fewer cloud sprites, simple glow and smaller clusters |
| Medium | 40,000 | Textured nebulae and standard glow |
| High | 80,000 | Denser clusters, additional particles and enhanced glow |

These counts apply to the Milky Way. Andromeda uses 15,000, 40,000 or 70,000 points up close. Each galaxy fades to a 3,000-point model at long range. Texture widths are 512, 1024 or 2048 pixels. A separate faint backdrop provides directional cues. The galaxy uses cached NumPy arrays and GPU point batches. The window targets 60 frames per second and slows when minimized. Enable **Show FPS** in settings. If performance drops, try Low, reduce the window size and turn off the grid. Closing the panel gives you the full window for navigation.

- If a module is missing, run install.bat. If the folder was moved between computers, extract a fresh copy of the ZIP and install there.
- For graphics errors, update the manufacturer's graphics driver and use a local desktop session that exposes OpenGL 3.3. Startup failures show a message and, when writable, save a traceback in atlas-error.log.
- If files are missing, extract the full ZIP again. Press R to recover a lost camera. Press Tab to restore hidden controls.
- Favorites, recent visits and settings are stored in `%LOCALAPPDATA%\MeridianAtlas\preferences.json` on Windows. The app falls back to defaults if the file cannot be parsed.

## Run from source

From the project directory in PowerShell, use the following commands if you prefer a manual install.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On another desktop OS with compatible drivers, use the corresponding virtual environment interpreter, typically .venv/bin/python. Testing was performed on Windows.

Run `./launch.bat --smoke` to start a hidden window for ten frames. Run `.\.venv\Scripts\python.exe check.py --benchmark` to exercise the catalog, input, map, panels, sky mode and three quality levels. The optional benchmark measures 120 uncapped frames per preset in a hidden 1280 × 800 OpenGL window with the interface visible. It is a rendering throughput test. Actual display rates depend on the driver, hardware, display resolution, active view and power settings.

## Project guide

- main.py and app.py manage startup, events and rendering order.
- galaxy.py, renderer.py, black_hole.py and shaders/ create the GPU scene.
- camera.py handles navigation and projection. constellations.py links stellar directions to spatial positions.
- objects.py loads data/ and builds target geometry. interface.py, overlays.py, search.py and settings.py implement the controls.
- check.py runs the offline checks. Run `.venv/Scripts/python.exe journeys.py` for the ten travel routes, cancellation, retargeting, wheel limits and system renders.
- Visit Phobos, Vesta, Halley’s Comet, 67P and Arrokoth and drag to see their changing silhouettes. The shapes, terrain and colours are procedural interpretations. Individual craters and longitudes are illustrative.
- orbits.py manages local astronomical units, Kepler motion and shared planet meshes. local_group.py builds distant galaxies. navigation.py supplies the travel HUD. See SOURCES.md for surface map credits.


## Formation views

Search for **Orion Nebula**, **Pillars of Creation**, **Ring Nebula**, **Butterfly Nebula**, **Crab Nebula**, **Cassiopeia A** or **SN 1987A**. Travel to the object and drag with the right mouse button to inspect it from several angles. Compare the scattered young stars in the Pleiades with the concentrated globular cluster Omega Centauri.

Detailed views load as you approach each formation and stay visible when you select another object. The renderer reuses GPU batches and fades the simpler distant marker. Models use illustrative geometry and false color. They do not recover exact depths or abundances from photographs. Supernova markers illustrate aftermath, with schematic shells for unresolved historical events. Run `python formation_checks.py` to test the three presets.
