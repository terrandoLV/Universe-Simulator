# SPDX-License-Identifier: GPL-3.0-only
"""Render the public gallery's model views with an offline OpenGL context."""
import json
from pathlib import Path
import sys

import pygame as pg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import Atlas
from main import window


def main():
    index = ROOT / "data/gallery.json"
    rows = json.loads(index.read_text(encoding="utf8"))
    size = (1024, 768)
    ctx = window(size, True)
    atlas = Atlas(ctx, True)
    atlas.action(("level", 2))
    target = ctx.simple_framebuffer(size)
    target.use()
    for name, row in rows.items():
        path = ROOT / "assets/gallery" / row["file"]
        # The live surfaces differ from these educational cross-sections.
        if name in ("Quark star", "Strange star", "Gravastar"):
            continue
        if row["kind"] != "Simulator view":
            continue
        pg.event.pump()
        atlas.choose(name, True)
        atlas.show = False
        atlas.tick(40)
        atlas.render()
        assert ctx.error == "GL_NO_ERROR", name
        image = pg.image.frombytes(target.read(), size, "RGB", True)
        pg.image.save(image, str(path))
        source = atlas.atlas[name].get("source")
        sections = {"Stars": "stars-and-constellations", "Deep sky": "deep-sky",
                    "Galaxy": "galaxy-and-coordinate-system", "Black hole": "black-hole"}
        if source in sections:
            source = "SOURCES.md#" + sections[source]
        row.update(kind="Simulator view", credit="Universe Simulator • model",
                   caption=f"{name} in the simulation. Colors and apparent sizes are illustrative.",
                   source=source or "SOURCES.md")
    index.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    ctx.screen.use()
    target.release()
    pg.quit()


if __name__ == "__main__":
    main()
