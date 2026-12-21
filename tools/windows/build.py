# SPDX-License-Identifier: GPL-3.0-only
"""Assemble the Windows x64 distribution from a clean source tree."""
import argparse
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = "Universe Simulator"
PYGAME_HASH = "3c8e69088ead310037972c391306ea58e74d7296b35d1890067749235fd554ba"


def notices(folder, source):
    licenses = folder / "Licenses"
    shutil.copytree(HERE / "notices", licenses / "media")
    shutil.copy2(Path(sys.base_prefix) / "LICENSE.txt", licenses / "Python.txt")
    for package in ("numpy", "moderngl", "glcontext", "pyinstaller", "pyinstaller-hooks-contrib"):
        dist = distribution(package)
        dest = licenses / package
        for item in dist.files:
            if ".dist-info/licenses/" in str(item):
                target = dest.joinpath(*item.parts[2:])
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(dist.locate_file(item), target)
        if not dest.exists():
            raise RuntimeError(f"Missing license for {package}")
    if distribution("pygame-ce").version != "2.5.8":
        raise RuntimeError("pygame-ce must match the supplied library source")
    shutil.copy2(source, licenses / "pygame_ce-2.5.8.tar.gz")
    with tarfile.open(source) as tar:
        for member in tar:
            if member.isfile() and ("/docs/licenses/" in member.name or member.name.endswith("/docs/LGPL.txt")):
                (licenses / "media" / Path(member.name).name).write_bytes(tar.extractfile(member).read())
    for name in ("LICENSE", "SOURCES.md", "THIRD_PARTY.md"):
        text = (ROOT / name).read_text("utf8").replace("](data/", "](_internal/data/")
        text = text.replace("](tools/windows/notices/)", "](Licenses/media/)")
        text = text.replace("[build guide](tools/windows/BUILD.md)", "build guide in tools/windows/BUILD.md")
        text = text.replace("[render_gallery.py](tools/render_gallery.py)", "render_gallery.py in the source archive")
        (folder / name).write_text(text, "utf8")
    manual = (ROOT / "README.md").read_text("utf8")
    guide = manual[manual.index("## Universe Academy"):manual.index("## Start on Windows")]
    guide += manual[manual.index("## A first trip"):manual.index("## Run from source")]
    guide += manual[manual.index("## Formation views"):]
    guide = "\n".join(line.split(" Run `python formation_checks")[0] for line in guide.splitlines()
                      if not line.startswith(("- If a module", "Run `python")))
    (folder / "README.md").write_text((HERE / "WINDOWS.md").read_text("utf8") + "\n" +
                                      guide.replace("`assets/gallery`", "`_internal/assets/gallery`"), "utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pygame-source", type=Path, required=True)
    parser.add_argument("--music", type=Path, help="Local licensed Ambient Landscape recording")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    if sha256(args.pygame_source.read_bytes()).hexdigest() != PYGAME_HASH:
        parser.error("Expected the original pygame-ce 2.5.8 source archive from PyPI")
    out = args.output.resolve()
    folder = out / NAME
    if folder.exists():
        parser.error("Use a new output folder to avoid overwriting a build")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        # Only the frozen build gets the optional recording. Never copy the audio directory.
        if args.music:
            (stage / "bundled_music.py").write_text("recording = " + repr(args.music.read_bytes()), "ascii")
        command = [sys.executable, "-m", "PyInstaller", "--onedir", "--windowed",
                   "--noupx", "--name", NAME, "--icon", str(HERE / "sim.ico"),
                   "--workpath", str(stage / "build"), "--distpath", str(out),
                   "--paths", str(ROOT), "--paths", str(stage), "--hidden-import", "glcontext.wgl",
                   "--collect-binaries", "pygame", "--log-level", "WARN"]
        for name in ("assets/gallery", "assets/textures", "assets/audio/drift.wav", "data", "shaders"):
            path = ROOT / name
            command += ["--add-data", f"{path};{name if path.is_dir() else 'assets/audio'}"]
        subprocess.run(command + [str(HERE / "portable.py")], cwd=stage, check=True)
    # The UI uses installed system fonts. Omit pygame's unused demo font and logo.
    for asset in ("freesansbold.ttf", "pygame_icon.bmp"):
        (folder / "_internal" / "pygame" / asset).unlink(missing_ok=True)
    notices(folder, args.pygame_source)
    if any(folder.rglob("*.mp3")):
        raise RuntimeError("Unexpected loose soundtrack")
    print(folder)


if __name__ == "__main__":
    main()
