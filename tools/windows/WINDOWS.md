# Universe Simulator for Windows x64

Extract the entire ZIP to a folder. Open **Universe Simulator.exe** and keep **_internal** beside it. No Python installation, launcher or network connection is required. You need a graphics driver supporting desktop OpenGL 3.3. This build is unsigned.

Press **/** to search, **Y** for guided lessons and **F11** for full screen. Use **Esc** to open the menu. Optional narration uses Windows PowerShell and System.Speech. The first launch may restart once to request high-performance graphics. Pass `--default-gpu` to skip this request. Preferences, progress and startup errors use `%LOCALAPPDATA%/MeridianAtlas`.

## Music and licenses

The release integrates [Ambient Landscape by Sub_Clair](https://pixabay.com/music/ambient-ambient-landscape-646415/) as background music under the [Pixabay Content License](https://pixabay.com/service/terms/). The recording is separate from the code and artwork licenses. Do not redistribute it as a standalone track. Drift is the included fallback and plays in builds made without that recording.

Original program code is licensed under [GPL-3.0-only](LICENSE), without warranty. Get the matching **Universe_Simulator_GitHub.zip** source archive from the same release. It includes build instructions and scripts. Original educational material, illustrations and Drift are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Credit Universe Simulator contributors and retain the [individual notices](THIRD_PARTY.md), [catalog credits](SOURCES.md) and [image index](_internal/data/gallery.json).

The Licenses folder contains runtime notices, including Python's Windows conditions, NumPy and its bundled components, ModernGL, glcontext, PyInstaller and pygame-ce. This software uses pygame-ce 2.5.8 under LGPL-2.1-or-later. See Licenses/media/LGPL.txt and the included original pygame-ce source archive. You may modify and rebuild the library and debug those changes. Follow the build instructions in the matching application source to use a compatible modified library. This software is based in part on the work of the Independent JPEG Group. Portions use FreeType, copyright The FreeType Project (www.freetype.org).
