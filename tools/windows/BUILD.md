# Build the portable Windows release

Use a clean source extraction and 64-bit Windows. The tested toolchain uses CPython 3.12.2, NumPy 2.5.5, pygame-ce 2.5.8, ModernGL 5.13.0, glcontext 3.3.0, PyInstaller 6.22.3 and pyinstaller-hooks-contrib 2026.11. Run from the repository root in PowerShell.

```powershell
python -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install numpy==2.5.5 pygame-ce==2.5.8 moderngl==5.13.0 glcontext==3.3.0 pyinstaller==6.22.3 pyinstaller-hooks-contrib==2026.11
& $py -m pip download --no-deps --no-binary=:all: --no-build-isolation pygame-ce==2.5.8 -d build
& $py tools/windows/build.py --pygame-source build/pygame_ce-2.5.8.tar.gz
```

Alternatively, copy the original [PyPI source archive](https://pypi.org/project/pygame-ce/2.5.8/#files) from the Windows release’s Licenses folder into build. The script verifies its SHA-256 before packaging. To use a modified pygame-ce, rebuild and install that library in the virtual environment, adjust the source version and checksum in build.py for your own matching source archive and retain its notices.

The default build plays Drift. For the release soundtrack, append `--music "C:\Music\sub_clair-ambient-landscape-646415.mp3"` to the build command using your licensed local copy of [Ambient Landscape](https://pixabay.com/music/ambient-ambient-landscape-646415/). The recording is embedded for playback and excluded from source control. Keep build intermediates private. Use `--output` with a fresh directory to build again.

Extract or copy the whole dist/Universe Simulator folder. Test Universe Simulator.exe with --smoke, --audio-check, --check and --formations from a writable working directory. Check diagnostics.log after each run. The audio test briefly plays the selected track. For the soundtrack edition it must report Ambient Landscape. Test the source with `python check.py` and `python formation_checks.py`.

For distribution, keep the complete application folder, including Licenses and _internal, in Universe_Simulator_GitHub_Windows_x64.zip. Provide Universe_Simulator_GitHub.zip from the same reviewed tree alongside it at no additional charge. Include all build scripts. Exclude virtual environments, caches, local recordings and user preferences. Review the dependency notices after changing versions.
