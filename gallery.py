# SPDX-License-Identifier: GPL-3.0-only
"""Offline object plates. Cache only the most recently viewed images."""

import json
from functools import lru_cache
from pathlib import Path

import pygame as pg

ROOT = Path(__file__).parent


@lru_cache(1)
def catalog():
    try:
        return json.loads((ROOT / "data/gallery.json").read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {}


@lru_cache(3)
def original(filename):
    try:
        return pg.image.load(str(ROOT / "assets/gallery" / filename)).convert()
    except (OSError, pg.error):
        return None


@lru_cache(6)
def scaled(filename, size, radius=0):
    photo = original(filename)
    if photo is not None:
        image = pg.transform.smoothscale(photo, size)
        if radius:
            mask = pg.Surface(size, pg.SRCALPHA)
            pg.draw.rect(mask, "white", mask.get_rect(), border_radius=radius)
            image = image.convert_alpha()
            image.blit(mask, (0, 0), special_flags=pg.BLEND_RGBA_MIN)
        return image


def display(u, record, box, radius=0):
    pixels = u.rect(box)
    image = scaled(record["file"], pixels.size, radius)
    if image is None:
        return False
    u.s.blit(image, pixels)
    return True


def preview(u, name, clip, y, radius):
    record = catalog().get(name)
    if not record:
        return y
    width = min(clip.w - 12, max(134, int((clip.height - 45) * 4 / 3)))
    box = pg.Rect(0, y, width, width * 3 // 4)
    box.centerx = clip.centerx
    if y < clip.bottom and box.bottom + 30 > clip.top:
        if not display(u, record, box, radius):
            u.label("Image unavailable", clip.centerx, box.centery, 14, anchor="center")
        else:
            click = pg.Rect(box.x, box.y, box.width, box.height + 31).clip(clip)
            hover = click.collidepoint(u.mouse)
            u.actions.append((click, "photo"))
            u.box(
                (box.x, box.bottom, box.w, 31),
                (56, 56, 56) if hover else (27, 27, 27),
                None,
            )
            u.label(
                record["kind"], box.x + 8, box.bottom + 15, 13, b=True, limit=box.w - 85
            )
            u.label("Enlarge  +", box.right - 8, box.bottom + 15, 13, anchor="midright")
    return box.bottom + 44


def viewer(a):
    u = a.ui
    info = catalog().get(a.selected)
    if not info:
        return
    width = min(u.w - 72, (u.h - 146) * 4 // 3, round(1024 / u.scale))
    box = pg.Rect(0, 0, width, width * 3 // 4)
    box.center = (u.w // 2, u.h // 2 - 7)
    u.box((box.x - 12, box.y - 56, box.w + 24, box.h + 126))
    u.label(a.selected, box.x + 4, box.y - 29, 20, b=True, limit=width - 60)
    u.button((box.right - 33, box.y - 46, 34, 33), "×", "dismiss", px=22)
    display(u, info, box)
    u.label(
        info["kind"] + "   /   " + info["credit"],
        box.x + 3,
        box.bottom + 20,
        14,
        b=True,
        limit=width - 6,
    )
    u.label(
        info["caption"],
        box.x + 3,
        box.bottom + 44,
        14,
        (205, 205, 205),
        limit=width - 6,
    )
