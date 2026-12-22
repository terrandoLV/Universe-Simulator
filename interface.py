# SPDX-License-Identifier: GPL-3.0-only
"""Pygame draws a transparent HUD. Upload once and composite with OpenGL."""

import math
from functools import lru_cache

import moderngl as gl
import numpy as np
import pygame as pg

from gallery import preview
from objects import BH, CLU, CON, NEB, SAT, STAR

WHITE = (255, 255, 255)
SUB = (196, 196, 196)
GOLD = (255, 202, 128)
EDGE = (83, 83, 83, 232)
DARK = (13, 13, 13, 243)
BASE = (26, 26, 26, 241)
HOVER = (52, 52, 52, 255)
BG = (6, 6, 6, 224)
CORNER_RADIUS = 8


@lru_cache(32)
def font(px, bold=False):
    import os
    from pathlib import Path

    regular = (
        Path(os.environ.get("WINDIR", "C:/Windows"))
        / "Fonts"
        / ("segoeuib.ttf" if bold else "segoeui.ttf")
    )
    path = (
        str(regular)
        if regular.exists()
        else pg.font.match_font("dejavusans,arial", bold=bold)
    )
    return pg.font.Font(path, px if path else int(px * 1.4))


@lru_cache(1000)
def glyph(text, px, col, bold):
    return font(px, bold).render(text, True, col)


@lru_cache(768)
def ink(text, px, bold):
    return glyph(text, px, WHITE, bold).get_bounding_rect(min_alpha=32)


@lru_cache(768)
def fit_label(t, px, b, limit, minimum):
    while px > minimum and font(px, b).size(t)[0] > limit:
        px -= 1
    if font(px, b).size(t)[0] > limit:
        while t and font(px, b).size(t + "…")[0] > limit:
            t = t[:-1]
        t += "…"
    return t, px


def distance(d):
    if isinstance(d, str):
        return d
    if d >= 1e9:
        return f"{d / 1e9:.3g} Gly"
    if d >= 1e6:
        return f"{d / 1e6:.3g} Mly"
    if d == 0:
        return "Solar origin"
    if d < 0.00001:
        return f"{d * 9.46073e12:,.0f} km"
    if d < 0.1:
        return f"{d * 63241.077:,.3g} AU"
    if d < 1:
        return f"{d:,.3f} ly"
    return f"{d:,.2f} ly".replace(".00 ", " ") if d < 100 else f"{d:,.0f} ly"


@lru_cache(256)
def wrap(text, width, px):
    lines = []
    current = ""
    for word in text.split():
        combined = (current + " " + word).strip()
        if current and font(px).size(combined)[0] > width:
            lines.append(current)
            current = word
        else:
            current = combined
    lines.append(current)
    return lines


@lru_cache(32)
def icon_image(what, color, size):
    """Supersample small icons once at each display scale."""
    surface = pg.Surface((224, 224), pg.SRCALPHA)
    transparent = (*color, 0)
    surface.fill(transparent)

    def point(x, y):
        return round(112 + 4 * x), round(112 + 4 * y)

    def stroke(points, width=7, closed=False):
        pg.draw.lines(surface, color, closed, [point(*p) for p in points], width)

    if what == "search":
        pg.draw.circle(surface, color, point(-2, -2), 29, 7)
        stroke([(3, 3), (9, 9)])
    elif what == "favorites":
        stroke([(-7, -9), (7, -9), (7, 10), (0, 5), (-7, 10)], 7, True)
    elif what == "settings":
        for x, y in [(-4, -7), (4, 0), (-4, 7)]:
            stroke([(-10, y), (10, y)])
            pg.draw.circle(surface, color, point(x, y), 15)
            pg.draw.circle(surface, transparent, point(x, y), 8)
    elif what == "logo":
        a = np.linspace(0, 4.2, 120)
        r = 5 + 4.4 * a
        for k in range(3):
            t = a + 2 * k * math.pi / 3
            stroke(zip(r * np.cos(t), 0.76 * r * np.sin(t)), 5)
        pg.draw.circle(surface, color, point(0, 0), 15)
    return pg.transform.smoothscale(surface, (size, size))


class UI:
    def __init__(self, ctx):
        self.ctx = ctx
        self.tex = None
        self.menu_key = None
        self.program = ctx.program(
            vertex_shader="""#version 330
        out vec2 uv;
        void main(){
          vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
          gl_Position=vec4(p*2.-1.,0.,1.);
          uv=vec2(p.x,1.-p.y);
        }""",
            fragment_shader="""#version 330
        in vec2 uv;
        uniform sampler2D ui;
        out vec4 result;
        uniform sampler2D underneath;
        uniform float reveal;
        void main(){
            result=texture(ui,uv);
            if(reveal<1.0){
                vec4 old=texture(underneath,uv);
                float alpha=mix(old.a,result.a,reveal);
                vec3 rgb=mix(old.rgb*old.a,result.rgb*result.a,reveal);
                result=vec4(rgb/max(alpha,0.00001),alpha);
            }
        }""",
        )
        self.quad = ctx.vertex_array(self.program, [])
        self.program["underneath"].value = 4
        self.underneath = None
        self.transitions = {}
        self.crossfade = False
        self.slide = None
        self.scroll = 0
        self.maxscroll = 0
        self.actions = []
        self.panel = None

    def layout(self, size):
        # Layout coordinates are independent of physical input and drawing pixels.
        import sys

        scale = 1.0
        if sys.platform == "win32":
            import ctypes

            try:
                hwnd = pg.display.get_wm_info()["window"]
                scale = (
                    ctypes.windll.user32.GetDpiForWindow(ctypes.c_void_p(hwnd)) / 96.0
                )
            except (AttributeError, KeyError, OSError):
                pass
        self.scale = max(1.0, min(scale, size[0] / 860, size[1] / 570))
        self.w, self.h = self.logical(size)
        return self.w, self.h

    def px(self, value):
        return round(value * self.scale)

    def physical(self, p):
        return self.px(p[0]), self.px(p[1])

    def logical(self, p):
        return round(p[0] / self.scale), round(p[1] / self.scale)

    def rect(self, r):
        r = pg.Rect(r)
        x, y = self.physical(r.topleft)
        return pg.Rect(x, y, self.px(r.right) - x, self.px(r.bottom) - y)

    def clip(self, r):
        self.s.set_clip(self.rect(r) if r is not None else None)

    def circle(self, col, p, radius, width=0):
        draw = getattr(pg.draw, "aacircle", pg.draw.circle)
        draw(self.s, col, self.physical(p), self.px(radius), self.px(width))

    def line(self, col, a, b):
        pg.draw.line(self.s, col, self.physical(a), self.physical(b), self.px(1))

    def aaline(self, col, a, b):
        pg.draw.aaline(self.s, col, self.physical(a), self.physical(b))

    def lines(self, col, closed, pts, width):
        pg.draw.lines(
            self.s, col, closed, [self.physical(p) for p in pts], self.px(width)
        )

    def aalines(self, col, closed, pts):
        if self.scale != 1:
            pts = np.asarray(pts) * self.scale
        if isinstance(pts, np.ndarray):
            pts = pts.tolist()
        pg.draw.aalines(self.s, col, closed, pts)

    def begin(self, size):
        if self.tex is None or self.tex.size != size:
            if self.tex:
                self.tex.release()
            if self.underneath is not None:
                self.underneath.release()
                self.underneath = None
            self.crossfade = False
            self.s = pg.Surface(size, pg.SRCALPHA, 32)
            self.tex = self.ctx.texture(size, 4)
            self.tex.swizzle = "BGRA"
            self.tex.filter = (gl.NEAREST, gl.NEAREST)
        self.s.fill((0, 0, 0, 0))
        self.now = pg.time.get_ticks()
        self.reveal = 1.0
        self.mouse = self.logical(pg.mouse.get_pos())
        self.actions = []
        self.panel = None

    @staticmethod
    def ease(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)

    def transition(self, slot, key):
        # Retain the live HUD under a newly opened panel only during its fade.
        previous, start = self.transitions.get(slot, (None, self.now))
        if key != previous:
            start = self.now
            self.transitions[slot] = (key, start)
            if slot == "menu":
                self.crossfade = bool(previous and key and self.underneath is not None)
                if self.crossfade:
                    # Keep the previous menu visible while its replacement appears.
                    self.tex, self.underneath = self.underneath, self.tex
        if key is None:
            return
        self.reveal = self.ease((self.now - start) / 420)
        if self.reveal >= 1:
            return
        if self.underneath is None:
            self.underneath = self.ctx.texture(self.tex.size, 4)
            self.underneath.swizzle = "BGRA"
            self.underneath.filter = (gl.NEAREST, gl.NEAREST)
        if slot != "menu" or not self.crossfade:
            self.underneath.write(self.s.get_view("1"))
        self.underneath.use(4)

    def indicator(self, target):
        # Interpolate both edges and retarget from the current position on rapid clicks.
        if self.slide is None:
            if target is None:
                return None
            self.slide = (target, target, self.now)
        origin, goal, start = self.slide
        t = self.ease((self.now - start) / 340)
        rect = tuple(a + (b - a) * t for a, b in zip(origin, goal))
        if target is None:
            return None
        if target != goal:
            self.slide = (rect, target, self.now)
        return tuple(round(x) for x in rect)

    def finish(self, upload=True):
        self.program["reveal"].value = self.reveal
        self.ctx.viewport = (0, 0, *self.tex.size)
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        if upload:
            self.tex.write(self.s.get_view("1"))
        self.tex.use()
        self.quad.render(gl.TRIANGLES, vertices=3)

    def action(self, p):
        for r, value in reversed(self.actions):
            if r.collidepoint(p):
                return value

    def box(self, r, col=DARK, edge=EDGE):
        r = pg.Rect(r)
        pixels = self.rect(r)
        radius = min(self.px(CORNER_RADIUS), pixels.w // 2, pixels.h // 2)
        pg.draw.rect(self.s, col, pixels, border_radius=radius)
        if edge:
            pg.draw.rect(self.s, edge, pixels, self.px(1), border_radius=radius)
        return r

    def label(self, t, x, y, px=15, c=WHITE, b=False, anchor="midleft", limit=None):
        t = str(t)
        px = self.px(px)
        if limit:
            t, px = fit_label(t, px, b, self.px(limit), self.px(12))
        img = glyph(t, px, c, b)
        r = img.get_rect(**{anchor: self.physical((x, y))})
        self.s.blit(img, r)
        return pg.Rect(self.logical(r.topleft), self.logical(r.size))

    def centered(self, rect, text, px, color=WHITE, bold=True, padding=0):
        # Center the visible letters within the final physical pixel bounds.
        # Font surfaces also include unequal bearings and line spacing.
        text, px = fit_label(
            str(text), self.px(px), bold, self.px(rect.w - padding), self.px(12)
        )
        box = self.rect(rect)
        bounds = ink(text, px, bold)
        dest = (
            box.x + (box.w - bounds.w) // 2 - bounds.x,
            box.y + (box.h - bounds.h) // 2 - bounds.y,
        )
        self.s.blit(glyph(text, px, color, bold), dest)

    def button(self, r, text, action, active=False, px=15, solid=False):
        r = pg.Rect(r)
        hover = r.collidepoint(self.mouse)
        self.box(
            r,
            (222, 222, 222)
            if solid and hover
            else WHITE
            if solid
            else HOVER
            if hover or active
            else BASE,
            None if solid else WHITE if active else EDGE,
        )
        self.centered(r, text, px, (10, 10, 10) if solid else WHITE, padding=10)
        self.actions.append((r, action))
        return r

    def icon(self, x, y, what, c=WHITE):
        image = icon_image(what, c, self.px(56))
        self.s.blit(image, image.get_rect(center=self.physical((x, y))))

    def chrome(self, a, fps):
        w, h = self.w, self.h
        cam = a.cam
        self.icon(42, 42, "logo")
        self.label(a.location, 78, 30, 20, WHITE, True, limit=w * 0.28 - 80)
        lod = (
            "Cosmological"
            if cam.dist > 8e6
            else "Local Group"
            if cam.dist > 500000
            else "Planetary"
            if cam.dist < 0.04
            and a.atlas.get(a.selected, {}).get("category") != "Neutron stars"
            else "Galactic"
            if cam.dist > 35000
            else "Regional"
            if cam.dist > 40
            else "Object"
        )
        self.label(
            "Solar viewpoint" if cam.mode == "Sky" else f"{lod}   /   {cam.mode}",
            78,
            54,
            14,
            SUB,
        )
        top, height, gap = 20, 36, 8
        sw = min(410, int(w * 0.37))
        r = self.box(
            ((w - sw) // 2, top, sw, height),
            DARK,
            WHITE if a.overlay == "search" else EDGE,
        )
        self.icon(r.x + 23, r.centery, "search", SUB)
        self.label(
            a.query + "|" if a.overlay == "search" else "Search the atlas",
            r.x + 44,
            r.centery,
            16,
            WHITE if a.overlay == "search" else SUB,
            limit=sw - 90,
        )
        slash = self.box((r.right - 36, r.centery - 11, 23, 23), BASE, EDGE)
        self.centered(slash, "/", 14, SUB)
        self.actions.append((r, "search"))
        right = w - 20
        for key in ("settings", "favorites"):
            r = pg.Rect(right - height, top, height, height)
            right = r.left - gap
            self.box(
                r, HOVER if r.collidepoint(self.mouse) or a.overlay == key else DARK
            )
            self.icon(*r.center, key, WHITE)
            self.actions.append((r, key))
            if r.collidepoint(self.mouse):
                tip = self.box((r.right - 90, r.bottom + 3, 90, 23))
                self.label(key.title(), *tip.center, 13, WHITE, False, "center")
        self.button(
            (right - 122, top, 122, height), "Travel & orbits", "controls", px=14
        )
        nav = [
            ("G", "Galaxy"),
            ("H", "Home"),
            ("C", "Sky"),
            ("M", "Map"),
            ("I", "Library"),
            ("Y", "Tours"),
        ]
        widths = [106, 89, 83, 87, 104] if w > 990 else [91, 85, 68, 74, 94]
        widths.append(95 if w > 990 else 82)
        x = (w - sum(widths)) // 2
        self.box((x - 7, h - 72, sum(widths) + 14, 53), DARK, EDGE)
        current = {"library": "I", "map": "M", "academy": "Y"}.get(a.overlay, a.active)
        items = []
        target = None
        for (key, name), width in zip(nav, widths):
            r = pg.Rect(x, h - 66, width, 41)
            text, px = fit_label(
                name, self.px(15), True, self.px(width - 43), self.px(12)
            )
            label_width = round(ink(text, px, True).w / self.scale)
            inset = (width - 23 - 7 - label_width) // 2
            square = pg.Rect(x + inset, h - 57, 23, 23)
            items.append((key, text, r, square, px))
            if key == current:
                target = (x - (w // 2), width, inset)
            self.actions.append((r, key))
            if r.collidepoint(self.mouse) and not a.overlay:
                self.box(r, (37, 37, 37), None)
            x += width
        slider = self.indicator(target)
        if slider:
            left, width, inset = slider
            left += w // 2
            self.box((left, h - 66, width, 41), HOVER, None)
        for key, name, r, square, px in items:
            self.box(square, BASE, EDGE)
            self.centered(square, key, 13)
            bounds = ink(name, px, True)
            row = self.rect(r)
            self.s.blit(
                glyph(name, px, WHITE, True),
                (
                    self.px(square.right + 7) - bounds.x,
                    row.y + (row.h - bounds.h) // 2 - bounds.y,
                ),
            )
        if slider:
            # Invert the lettering beneath the moving white key so it stays readable.
            cap = self.box((left + inset, h - 57, 23, 23), (240, 240, 240), EDGE)
            self.clip(cap.inflate(-2, -2))
            for key, name, r, square, px in items:
                if cap.colliderect(r):
                    self.centered(square, key, 13, DARK)
                    self.label(name, r.x + 39, h - 46, 15, DARK, True, limit=r.w - 43)
            self.clip(None)
        if cam.mode == "Sky":
            self.label(f"{cam.fov:.0f}° field of view", 24, h - 53, 15, WHITE, True)
            self.label("From the Sun", 24, h - 31, 14, SUB)
        elif a.theory_view():
            self.label("Speculative", 24, h - 53, 14, (255, 210, 148), True)
            self.label("Not to scale", 24, h - 31, 14, SUB)
        else:
            # Reserve space for the distance label before the shortcut bar.
            span = min(108, max(34, (w - sum(widths)) // 2 - 125))
            scale = cam.dist / cam.focal(h) * span
            unit = 10 ** math.floor(math.log10(scale))
            step = max(v * unit for v in (1, 2, 5) if v * unit <= scale)
            length = int(span * step / scale)
            self.label(
                distance(cam.speed * (3 if pg.key.get_mods() & pg.KMOD_SHIFT else 1))
                + "/s",
                25,
                h - 60,
                14,
                SUB,
            )
            self.lines(
                WHITE,
                False,
                [
                    (26, h - 39),
                    (26, h - 33),
                    (26 + length, h - 33),
                    (26 + length, h - 39),
                ],
                2,
            )
            room = (w - sum(widths)) // 2 - 14
            if room < 160:
                self.label(distance(step), 16, h - 17, 13, WHITE, limit=room - 16)
            else:
                self.label(
                    distance(step),
                    36 + length,
                    h - 36,
                    14,
                    WHITE,
                    limit=room - 36 - length,
                )
        if a.prefs["Show FPS"]:
            self.label(f"{fps:.0f} FPS", w - 24, h - 59, 14, WHITE, True, "midright")
        r = self.label(
            "Esc   Exit" if a.academy.active else "Esc   Menu",
            w - 20,
            h - 34,
            14,
            SUB,
            False,
            "midright",
        )
        self.actions.append(
            (
                r.inflate(18, 12),
                ("academy", "exit", None) if a.academy.active else "menu",
            )
        )

    def markers(self, a):
        m, cam = a.markers, a.cam
        w, h = a.view
        m.hits = []
        occupied = []
        for priority, d, n, p in m.visible(cam, a.view, a.prefs, a.selected):
            x, y = map(int, p)
            o = a.atlas[n]
            cat = o["category"]
            chosen = n == a.selected
            if a.selected in a.sky.groups and cam.mode != "Sky":
                continue
            if cam.mode == "Sky" and (cat != CON or not a.prefs["Constellation names"]):
                continue
            if chosen and cat == CON and cam.mode != "Sky":
                continue
            if y < 78 or y > h - 86 or x < 10 or x > w - 10:
                continue
            if cat == STAR and chosen and d < 4:
                continue
            if o.get("galaxy") and cam.dist < 400000 and d > 500000 and not chosen:
                continue
            if cat == SAT and cam.dist < 135000 and d > 100000 and not chosen:
                continue
            col = GOLD if n in ("Sun", "Sagittarius A*") else WHITE
            hover = math.hypot(x - self.mouse[0], y - self.mouse[1]) < 12
            if any(r.collidepoint(x, y) for r in occupied) and not chosen:
                continue
            if cat == CON and cam.mode == "Sky":
                if x < 85 or x > w - 85:
                    continue
                rect = pg.Rect(x - 82, y - 15, 164, 30)
                if chosen:
                    rect.center = (w // 2, 101)
                if any(rect.colliderect(r) for r in occupied):
                    continue
                self.label(
                    n.upper(),
                    *rect.center,
                    16,
                    WHITE if chosen else SUB,
                    True,
                    "center",
                )
                m.hits.append((rect, n))
                occupied.append(rect)
                continue
            resolved = chosen and cat == "Neutron stars" and n == a.location
            if chosen or hover:
                col = WHITE
                radius = round(14 + 2 * math.sin(pg.time.get_ticks() * 0.004))
                if resolved:
                    radius += max(0, round(a.beams.star_radius(h, d)) - 9)
                if cat == BH and d < 6:
                    radius = min(round(a.cam.focal(h) * 0.13 / d) + 12, h // 3)
                if cat != BH or d > 6:
                    self.circle(col, (x, y), radius, 1)
            elif cat != CON:
                self.circle(col, (x, y), 6 if priority < 0 else 4, 1)
                self.circle(col, (x, y), 2)
            m.hits.append((pg.Rect(x - 10, y - 10, 21, 21), n))
            if (
                not chosen
                and not hover
                and (
                    (cat == STAR and not a.prefs["Star names"])
                    or (cat == CON and not a.prefs["Constellation names"])
                )
            ):
                continue
            if chosen and d < o["zoom"] * 1.6 and cat in (BH, STAR, NEB, CLU, CON):
                continue
            if cat == CON and cam.mode == "Sky":
                if not a.prefs["Constellation names"]:
                    continue
                txt = n.upper()
            else:
                txt = n
            if o.get("galaxy") and a.prefs["distances"] and cam.dist > 500000:
                txt += (
                    f"  {np.linalg.norm(o['xyz'] - a.atlas['Solar System']['xyz']) / 1e6:.2f} Mly"
                    if n != "Milky Way"
                    else "  Home"
                )
            width = math.ceil(font(self.px(14), True).size(txt)[0] / self.scale) + 18
            side = -1 if x < w * 0.42 else 1
            if cam.dist > 500000:
                side = 1 if x < w / 2 else -1
            y2 = y + 27 if y > h * 0.55 else y - 28
            if cam.dist > 500000 and n == "Andromeda Galaxy":
                y2 = y - 29
            x2 = x + side * (radius + 14 if resolved else 24)
            rect = pg.Rect(x2 if side > 0 else x2 - width, y2 - 13, width, 26)
            if (
                rect.x < 3
                or rect.right > w - 3
                or any(rect.inflate(10, 9).colliderect(r) for r in occupied)
            ):
                continue
            if cat == CON and not chosen and cam.mode != "Sky" and len(occupied) > 4:
                continue
            self.aaline(
                col,
                (x + side * (radius if resolved else 5), y + (5 if y2 > y else -5)),
                (x2, y2),
            )
            self.box(rect, BG, None)
            self.label(txt, *rect.center, 14, col, True, "center")
            occupied.extend([rect, pg.Rect(x - 14, y - 14, 28, 28)])
            m.hits.append((rect, n))

    def info(self, a):
        # Keep one exact copy of the panel and its clickable regions. Its
        # footprint is outside the scene clip, below the top toolbar.
        w = min(374, self.w * 2 // 5)
        area = self.rect((self.w - w - 18, 82, w, self.h - 170))
        hover = self.mouse if self.mouse[0] >= self.w - w - 18 else None
        key = (
            a.selected,
            self.s.get_size(),
            self.scale,
            self.scroll,
            a.selected in a.prefs["favorites"],
            hover,
        )
        if getattr(self, "panel_key", None) == key:
            pg.surfarray.pixels2d(self.s.subsurface(area))[:] = self.panel_pixels
            self.actions.extend(self.panel_actions)
            self.panel = self.saved_panel
            return
        start = len(self.actions)
        self.draw_info(a)
        if hover is not None:
            # Moving over buttons can change the hover style every frame.
            # Don't copy a new large snapshot on each mouse event.
            self.panel_key = None
            return
        self.panel_actions = self.actions[start:]
        self.saved_panel = self.panel
        self.panel_pixels = pg.surfarray.array2d(self.s.subsurface(area))
        self.panel_key = key

    def draw_info(self, a):
        o = a.atlas[a.selected]
        w = min(374, self.w * 2 // 5)
        x = self.w - w - 18
        self.panel = self.box((x, 82, w, self.h - 170), DARK, EDGE)
        self.actions.append((self.panel, "none"))
        if a.systems.lab.current:
            self.button(
                (x + 18, 94, min(168, w - 160), 30),
                "Binary controls",
                ("binary", "Panel"),
                px=14,
            )
        else:
            self.label(
                o["category"].upper(),
                x + 20,
                108,
                13,
                WHITE,
                True,
                limit=w - 158 if o.get("guide") else w - 70,
            )
        self.button((x + w - 45, 94, 30, 30), "×", "close", px=20)
        self.label(o["name"], x + 20, 143, 25, WHITE, True, limit=w - 39)
        self.label(o["classification"], x + 20, 173, 15, SUB, limit=w - 39)
        iscon = o["category"] == CON
        end = self.panel.bottom
        left = x + 19
        space = (w - 45) // 2
        self.button(
            (left, end - 96, space, 36),
            "Earth view" if iscon else "Travel to object",
            "travel",
            solid=True,
        )
        self.button(
            (left + space + 7, end - 96, space, 36),
            "Explore in 3D" if iscon else "Focus camera",
            "focus",
        )
        self.button(
            (left, end - 51, space, 36),
            "Remove favorite"
            if a.selected in a.prefs["favorites"]
            else "Add to favorites",
            "fav",
        )
        self.button(
            (left + space + 7, end - 51, space, 36), "Previous location", "back"
        )
        clip = pg.Rect(x + 16, 192, w - 31, end - 300)
        self.clip(clip)
        y = clip.y - self.scroll
        y = preview(self, a.selected, clip, y, self.px(CORNER_RADIUS))
        for slot, (label, cmd) in enumerate(
            [("Compare size", "compare"), ("Measure distance", "measure")]
        ):
            r = pg.Rect(left + slot * (space + 4), y, space - 2, 31)
            if r.colliderect(clip):
                self.button(r, label, cmd, px=13)
                self.actions[-1] = (r.clip(clip), cmd)
        y += 40
        fields = [
            ("From Earth", distance(o["distance"])),
            ("Extent" if iscon else "Size", o["size"]),
            ("Location", o["location"]),
        ]
        for key in ("mass", "temperature", "luminosity", "age"):
            if key in o:
                value = o[key]
                if key == "temperature":
                    value = "Uncertain" if value == "?" else f"{int(value):,} K"
                fields.append((key.title(), value))
        if "ra" in o and o["name"] != "Sun":
            fields.append(("RA / Dec", f"{o['ra']:.2f}°   {o['dec']:+.2f}°"))
        if o.get("cosmic") and o["aliases"]:
            fields.append(("Also known as", o["aliases"][0]))
        fields.extend(o.get("facts", {}).items())
        for k, v in fields:
            self.line((55, 55, 55), (left, y), (x + w - 20, y))
            self.label(k, left, y + 15, 14, SUB)
            self.label(v, x + w - 22, y + 15, 14, WHITE, True, "midright", w - 134)
            y += 30
        y += 17
        links = o.get("links", [])
        if o["name"] == "Milky Way":
            links = [
                "Solar System",
                "Sagittarius A*",
                "TRAPPIST-1",
                "Galactic Bar",
                "Galactic Disk",
                "Large Magellanic Cloud",
                "Small Magellanic Cloud",
                "Andromeda Galaxy",
            ]
        if links:
            self.label("EXPLORE", left, y, 13, WHITE, True)
            y += 19
            for i, target in enumerate(links):
                yy = y + 34 * (i // 2)
                if yy + 31 > clip.top and yy < clip.bottom:
                    self.button(
                        (left + (space + 4) * (i % 2), yy, space - 2, 30),
                        target,
                        ("result", target),
                        px=13,
                    )
                    r, key = self.actions.pop()
                    self.actions.append((r.clip(clip), key))
            y += 34 * ((len(links) + 1) // 2) + 18
        if o.get("guide"):
            self.clip(None)
            jump = max(0, y + self.scroll - clip.top - 14)
            at_notes = self.scroll >= jump
            self.button(
                (x + w - 135, 94, 82, 30),
                "Top" if at_notes else "Read",
                ("read-guide", 0 if at_notes else jump),
                px=14,
            )
            self.clip(clip)
        self.label(
            "WHY IS THIS OBJECT INTERESTING?" if o.get("cosmic") else "FIELD NOTES",
            left,
            y,
            13,
            WHITE,
            True,
        )
        y += 23
        notes = []
        if o.get("cosmic"):
            if len(o["aliases"]) > 1:
                notes.append("Names   ·   " + ", ".join(o["aliases"]))
            ref = o["source"].removeprefix("https://")
            if "nph-sesame" in ref:
                ref = "CDS Sesame · " + o["lookup"]
            notes.append("Source   ·   " + ref.replace("/", " / "))
        paragraphs = o["text"].split("\n\n")
        headings = set()
        for title, body in o.get("guide", []):
            headings.add(title)
            paragraphs.append(title)
            paragraphs.extend(body.split("\n\n"))
        for par in (
            paragraphs
            + notes
            + [
                "Estimates are approximate. Object sizes and glow are exaggerated for visibility.",
                "References   /   See SOURCES.md"
                if "https://" in o["source"]
                else "References   /   " + o["source"] + " · See SOURCES.md",
            ]
        ):
            heading = par in headings
            color = (255, 210, 148) if heading else WHITE if par in paragraphs else SUB
            for line in wrap(par, self.px(w - (64 if heading else 46)), self.px(16)):
                if clip.top - 12 < y < clip.bottom + 12:
                    self.label(line, left, y, 16, color, heading)
                y += 24 if heading else 22
            y += 12
        self.clip(None)
        self.maxscroll = max(0, y + self.scroll - clip.bottom)
        self.scroll = min(self.scroll, self.maxscroll)
        if self.maxscroll:
            track = clip.h
            length = max(24, int(track**2 / (track + self.maxscroll)))
            self.bar = pg.Rect(x + w - 12, clip.top, 9, track)
            self.box(
                (
                    x + w - 9,
                    clip.y + (track - length) * self.scroll / self.maxscroll,
                    3,
                    length,
                ),
                SUB,
                None,
            )
            self.actions.append((self.bar, "scrollbar"))
