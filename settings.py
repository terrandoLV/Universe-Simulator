# SPDX-License-Identifier: GPL-3.0-only
import json
import os
from pathlib import Path

DEFAULT = {
    "Star names": True,
    "Constellation lines": True,
    "Constellation names": True,
    "Structure labels": True,
    "Nebulae": True,
    "Star clusters": True,
    "Coordinate grid": False,
    "Background stars": True,
    "Slow rotation": False,
    "Show FPS": False,
    "music": 25,
    "paths": 1,
    "names": 1,
    "distances": 1,
    "connections": 0,
    "boundaries": 0,
    "localgrid": 0,
    "arrival": 0,
    "rate": 1,
    "journey": 1,
    "level": 1,
    "sensitivity": 1.0,
    "favorites": [],
    "recent": [],
}
PROFILE = (
    Path(os.environ.get("LOCALAPPDATA", Path.home()))
    / "MeridianAtlas"
    / "preferences.json"
)


def read():
    p = DEFAULT.copy()
    try:
        saved = json.loads(PROFILE.read_text(encoding="utf8"))
        for k, v in saved.items():
            if k in p and type(v) == type(p[k]):
                p[k] = v
        p["music"] = min(100, max(0, p["music"]))
        p["journey"] = min(3, max(0, p["journey"]))
        p["rate"] = min(5, max(0, p["rate"]))
        p["level"] = min(2, max(0, p["level"]))
        p["sensitivity"] = min(2.0, max(0.25, p["sensitivity"]))
        for k in ("favorites", "recent"):
            p[k] = [n for n in p[k] if isinstance(n, str)]
    except (OSError, ValueError, AttributeError):
        pass
    return p


def save(p):
    PROFILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = PROFILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, ensure_ascii=False), encoding="utf8")
    tmp.replace(PROFILE)
