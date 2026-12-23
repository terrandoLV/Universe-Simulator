# SPDX-License-Identifier: GPL-3.0-only
import math
from pathlib import Path

import numpy as np
import pygame as pg

import settings
from structures import VIEWS
from beams import Beams
from black_hole import BlackHole
from camera import Camera, angles
from constellations import Sky
from cosmic_ui import Explorer
from formations import draw_clusters, draw_events, draw_nebulae
from interface import SUB, UI, WHITE
from local_group import M31, Group
from navigation import navigation
from objects import (
    BH,
    CLU,
    CON,
    NEB,
    Markers,
    decorations,
    load,
)
from orbits import TIMES, Systems
from terrain import extent
from overlays import Map, grid, overlay
from renderer import Renderer
from search import Search


AUDIO_DIR = Path(__file__).parent / "assets/audio"


class Atlas:
    def __init__(self, ctx, test=False):
        self.ctx = ctx
        self.test = test
        self.atlas = load()
        self.search = Search(self.atlas)
        self.map = Map()
        self.markers = Markers(self.atlas)
        self.prefs = settings.DEFAULT.copy() if test else settings.read()
        self.window = None
        self.fullscreen = False
        self.audio_ok = False
        self.previous_volume = self.prefs["music"] or 25
        if not test:
            self.music(self.prefs["music"])
        self.ui = UI(ctx)
        self.cam = Camera()
        self.black_hole = BlackHole(ctx)
        self.beams = Beams(ctx)
        self.renderer = Renderer(ctx, self.prefs["level"])
        self.systems = Systems(self)
        self.group = Group(self)
        self.cosmos = Explorer(self)
        from academy import Academy

        self.academy = Academy(self)
        self.tracking = None
        self.elapsed = 0.0
        self.previous_rate = 1
        self.sky = Sky(self.atlas, self.renderer)
        decorations(self.renderer, self.atlas)
        self.running = self.show = True
        self.selected = self.overlay = None
        self.location = "Milky Way"
        self.active = "G"
        self.query = ""
        self.panel_open = False
        self.stack = []
        self.lastclick = (0, None, (-500, -500))
        self.drag = None
        self.message = ""
        self.until = 0
        self.size = self.ui.layout(pg.display.get_window_size())
        self.view = self.size
        self.notice("Illustrative scale   /   Object sizes are exaggerated", 5200)

    def music(self, volume):
        volume = min(100, max(0, volume))
        self.prefs["music"] = volume
        if volume:
            self.previous_volume = volume
        try:
            if not self.audio_ok:
                pg.mixer.init()
                pg.mixer.music.load(str(AUDIO_DIR / "Space Atmosphere.mp3"))
                self.music_title = "Space Atmosphere"
                pg.mixer.music.set_volume(volume / 100)
                pg.mixer.music.play(loops=-1)
                self.audio_ok = True
            pg.mixer.music.set_volume(volume / 100)
            if volume:
                pg.mixer.music.unpause()
            else:
                pg.mixer.music.pause()
        except (OSError, pg.error):
            self.audio_ok = False

    def notice(self, msg, ms=2500):
        self.message = msg
        self.until = pg.time.get_ticks() + ms

    def save(self):
        if not self.test:
            try:
                settings.save(self.prefs)
            except OSError:
                self.notice("Could not save preferences to this profile.")

    def remember(self):
        self.stack.append(
            (
                self.cam.state(),
                self.selected,
                self.location,
                self.active,
                self.panel_open,
            )
        )
        self.stack = self.stack[-32:]

    def choose(self, n, travel=False, focus=False, record=True, approach=False):
        if record:
            self.remember()
        o = self.atlas[n]
        c = o["category"]
        self.cosmos.band = 0
        self.selected = n
        self.systems.lab.select(o)
        self.panel_open = True
        self.ui.scroll = 0
        self.show = True
        self.overlay = None
        self.tracking = None
        self.elapsed = 0.0
        if not travel and not focus and self.cam.mode != "Sky":
            if "radius" in o:
                self.systems.positions(o["system"])
                self.tracking = n
            self.cam.aim(o["xyz"])
        if travel or focus:
            self.location = n
            self.active = (
                "H" if n in ("Sun", "Solar System") else "B" if c == BH else ""
            )
            rec = self.prefs["recent"]
            self.prefs["recent"] = ([n] + [j for j in rec if j != n])[:20]
            self.save()
            dest = o["xyz"]
            if c in (NEB, CLU) and not self.prefs[c]:
                self.prefs[c] = True
            if c == CON:
                self.active = "C"
                if focus:
                    self.cam.go(o["center"], o["zoom"], 0.6, 0.51)
                else:
                    self.cam.sky(
                        np.array(o["direction"]), min(105, max(18, o["angle"] * 1.5))
                    )
                return
            if o.get("speculative"):
                yaw, pitch = (.76, .63) if o["illustration"] < 3 else (.2, .84)
            elif o.get("sculpt"):
                yaw,pitch=.07,1.09
            elif n == "Magellanic Stream":
                yaw, pitch = -0.83, 0.47
            elif n in VIEWS:
                yaw, pitch = VIEWS[n]
            elif self.cam.mode == "Sky":
                yaw, pitch = 0.18, 0.46
            else:
                yaw, pitch = self.cam.yaw, self.cam.pitch
            d = o["zoom"]
            if focus:
                d = max(d, min(self.cam.dist, d * 6))
            if c == BH and not focus:
                pitch = 0.24
            if n == "North Polar Spur":
                dest = self.markers.lines[n][0].mean(axis=0)
            if n.endswith(" Arm"):
                dest = np.zeros(3)
                pitch = 1.13
                d = max(118000, 108000 * self.size[1] / max(1, self.size[0] - 390))
            if n == "Galactic Disk":
                pitch = 0.74
            if o.get("system"):
                d, yaw, pitch = self.systems.target(o)
                if focus:
                    d = max(d, min(self.cam.dist, d * 5))
                dest = o["xyz"]
            if n == M31:
                yaw, pitch = angles(
                    self.group.frame[2] * 0.86 + self.group.frame[1] * 0.5
                )
                d = max(d, 192000 * self.size[1] / max(1, self.size[0] - 394))
            if n == "Milky Way":
                yaw, pitch, d = 0.11, 0.589, self.home_dist()
            if o.get("cosmic"):
                yaw, pitch = (
                    angles(-np.array(o["xyz"]) + np.array([26700.0, 0, 0]))
                    if isinstance(o["distance"], (float, int))
                    else (0.17, 0.46)
                )
                # Frame both poles above and below the accretion disk.
                if (c == BH or o.get("bh")) and not focus:
                    pitch = .26
                elif self.beams.has_jet(o):
                    pitch = math.copysign(min(abs(pitch), .46), pitch)
                if n in (
                    "Observable Universe",
                    "Cosmic Web",
                    "Cosmic Microwave Background",
                ):
                    d = max(d, 118e9 * self.size[1] / max(1, self.size[0] - 394))
            self.tracking = n
            self.cam.speed_factor = (0.6, 1, 1.7, 3)[self.prefs["journey"]]
            self.cam.go(
                dest,
                d,
                yaw,
                pitch,
                duration=1.4 if focus else 1.95 if approach else None,
            )

    def action(self, key):
        if isinstance(key, tuple) and key[0] == "read-guide":
            self.ui.scroll = min(self.ui.maxscroll, key[1])
            return
        if isinstance(key,tuple) and key[0]=="binary":
            self.systems.lab.action(key[1])
            return
        if not key or key == "none":
            return
        if key == "Y" or isinstance(key, tuple) and key[0] == "academy":
            self.academy.command(key)
            return
        if self.academy.active and (
            key
            in (
                "R",
                "G",
                "L",
                "B",
                "C",
                "H",
                "U",
                "back",
                "BACKSPACE",
                "timeline",
                "cancel",
            )
            or isinstance(key, tuple)
            and key[0] in ("tour", "result", "point")
        ):
            self.academy.stop()
        if self.cosmos.action(key):
            return
        if isinstance(key, tuple):
            cmd, v = key
            if cmd=="rate":
                self.systems.lab.speed=0
            if cmd in ("journey", "rate"):
                self.prefs[cmd] = v
                self.save()
            if cmd == "option":
                self.prefs[v] ^= 1
                self.save()
            if cmd == "music":
                self.music(v)
                self.save()
            if cmd == "map-clear":
                self.map.clear()
            if cmd == "map-page" and self.map.choices:
                self.map.page = (self.map.page + v) % self.map.pages
            if cmd == "map-galaxy":
                self.map.clear()
                self.map.andromeda = v
            if cmd == "browse":
                self.action("search")
                self.search.reset(v)
            if cmd == "filter":
                self.search.reset(v)
            if cmd == "result":
                self.choose(v, True)
            if cmd == "point":
                self.remember()
                self.overlay = self.selected = None
                self.tracking = None
                self.map.fly(self, v)
                self.location = "Map position"
                self.active = ""
            if cmd == "level" and v != self.renderer.level:
                self.prefs["level"] = v
                self.renderer.preset(v)
                decorations(self.renderer, self.atlas)
                self.save()
            if cmd == "toggle":
                self.prefs[v] = not self.prefs[v]
                self.save()
            if cmd == "sens":
                self.prefs["sensitivity"] = max(
                    0.25, min(2.0, self.prefs["sensitivity"] + v)
                )
                self.save()
            return
        if key in ("G", "R", "H", "L", "satellites", "back"):
            self.tracking = None
        if key == "controls":
            self.overlay = "controls"
            return
        if key == "cancel":
            self.cam.cancel()
            self.tracking = None
            self.location = "Free flight"
            self.cam.mode = "Free"
            return
        if key == "L":
            self.remember()
            self.overlay = self.selected = None
            self.location = "Local Group"
            self.active = "L"
            self.cam.go(
                self.group.center * 0.5,
                max(2600000, 3550000 * self.size[1] / self.size[0]),
                -1.02,
                0.34,
                duration=None,
            )
            return
        if key == "T" and self.selected:
            self.choose(self.selected, True)
        elif key == "O" and self.cam.mode != "Sky":
            self.cam.cancel()
            if self.cam.mode == "Free" and self.selected:
                self.choose(self.selected, focus=True)
            else:
                self.cam.mode = "Free" if self.cam.mode == "Orbit" else "Orbit"
        elif key == "P":
            self.prefs["paths"] ^= 1
            self.save()
        elif key == "BACKSPACE":
            self.action("back")
        elif key == "SPACE":
            if self.prefs["rate"]:
                self.previous_rate = self.prefs["rate"]
                self.prefs["rate"] = 0
            else:
                self.prefs["rate"] = self.previous_rate
        elif key in ("photo-source", "photo-terms") and self.overlay == "photo":
            from gallery import source_url
            import webbrowser

            url = source_url(self.selected, "licenseUrl" if key == "photo-terms" else "source")
            if url:
                webbrowser.open_new_tab(url)
        elif key == "dismiss":
            self.overlay = None
        elif key in ("search", "favorites"):
            self.query = ""
            self.search.reset("Favorites" if key == "favorites" else "All")
            self.overlay = "search"
            self.show = True
        elif key == "I":
            self.show = True
            self.overlay = None if self.overlay == "library" else "library"
        elif key == "M":
            self.map.clear()
            if self.overlay != "map":
                self.map.andromeda = self.group.near_m31()
            self.show = True
            self.overlay = None if self.overlay == "map" else "map"
        elif key in ("menu", "settings", "photo"):
            self.overlay = key
        elif key == "satellites":
            self.remember()
            self.overlay = self.selected = None
            self.cam.go([-12000, 61000, -49000], 305000, -1.22, 0.50)
            self.location = "Local Group"
            self.active = ""
        elif key == "details":
            self.panel_open = True
        elif key == "quit":
            self.running = False
        elif key == "close":
            self.panel_open = False
            self.overlay = None
        elif key in ("travel", "focus") and self.selected:
            self.choose(self.selected, key == "travel", key == "focus")
        elif key == "back":
            if self.stack:
                state, self.selected, self.location, self.active, self.panel_open = (
                    self.stack.pop()
                )
                self.systems.lab.select(self.atlas.get(self.selected,{}))
                self.cam.go(*state, duration=None)
                if (
                    self.selected
                    and self.location == self.selected
                    and state[4] == "Orbit"
                ):
                    self.tracking = self.selected
                self.ui.scroll = 0
            else:
                self.action("G")
        elif key == "fav":
            fav = self.prefs["favorites"]
            if self.selected in fav:
                fav.remove(self.selected)
            else:
                fav.append(self.selected)
            self.save()
        elif key == "G" and self.group.near_m31():
            self.choose(M31, True)
            self.active = "G"
            self.panel_open = False
        elif key in ("G", "R"):
            self.remember()
            self.overlay = self.selected = None
            self.active = "G"
            self.location = "Milky Way"
            self.cam.go([0, 0, 0], self.home_dist(), 0.11, 0.589, duration=None)
            if key == "R":
                self.prefs["Slow rotation"] = False
        elif key == "H":
            self.remember()
            self.overlay = self.selected = None
            self.active = "H"
            self.location = "Solar System"
            self.choose("Solar System", True, record=False)
        elif key == "C":
            if self.cam.mode == "Sky":
                if self.selected in self.sky.groups:
                    self.choose(self.selected, focus=True)
                else:
                    self.action("H")
            else:
                self.choose(
                    self.selected if self.selected in self.sky.groups else "Orion", True
                )
        elif key == "B":
            self.choose("M31*" if self.group.near_m31() else "Sagittarius A*", True)
        elif key == "F" and self.selected:
            self.choose(self.selected, focus=True)

    def home_dist(self):
        return max(104000, 150000 * self.size[1] / self.size[0])

    def scroll(self, amount, pos):
        ui = self.ui
        if self.overlay == "picker":
            self.cosmos.page = max(
                0, min(self.cosmos.pages - 1, self.cosmos.page - amount)
            )
            return
        if self.overlay == "map" and self.map.choices:
            self.map.page = max(0, min(self.map.pages - 1, self.map.page - amount))
            return
        if self.overlay == "search":
            count = len(self.search.matches(self))
            self.search.offset = max(
                0, min(count - self.search.page, self.search.offset - amount * 3)
            )
            self.search.cursor = self.search.offset
            return
        if self.overlay:
            return
        if self.show and ui.panel and ui.panel.collidepoint(pos):
            ui.scroll = max(0, min(ui.maxscroll, ui.scroll - amount * 58))
        else:
            if self.cam.flight:
                self.tracking = None
            self.cam.zoom(amount)

    def handle(self, e):
        if self.academy.handle(e) or self.cosmos.handle(e):
            return
        if e.type == pg.QUIT:
            self.running = False
            return
        if e.type == pg.KEYDOWN and e.key == pg.K_F11:
            if self.window is not None and not getattr(e, "repeat", False):
                try:
                    if self.fullscreen:
                        self.window.set_windowed()
                    else:
                        self.window.set_fullscreen(desktop=True)
                    self.fullscreen = not self.fullscreen
                except pg.error:
                    self.notice("Fullscreen unavailable on this display.")
            return
        if (
            e.type == pg.KEYDOWN
            and self.overlay == "map"
            and self.map.choices
            and e.key == pg.K_ESCAPE
        ):
            self.map.clear()
            return
        if e.type == pg.KEYDOWN and self.overlay == "search":
            self.search.key(self, e)
            return
        if (
            e.type == pg.KEYDOWN
            and self.overlay
            and e.key not in (pg.K_ESCAPE, pg.K_m, pg.K_i)
        ):
            return
        if e.type == pg.KEYDOWN:
            if e.key in (pg.K_PAGEUP, pg.K_PAGEDOWN) and self.ui.panel:
                self.scroll(4 if e.key == pg.K_PAGEUP else -4, self.ui.panel.center)
                return
            if e.key == pg.K_TAB:
                self.show = not self.show
            elif e.key == pg.K_ESCAPE and self.cam.flight and not self.overlay:
                self.cam.cancel()
                self.tracking = None
                self.location = "Free flight"
                self.cam.mode = "Free"
            elif e.key == pg.K_ESCAPE:
                self.overlay = None if self.overlay else "menu"
                self.show = True
            elif e.key == pg.K_SLASH:
                self.action("search")
            else:
                self.action(pg.key.name(e.key).upper())
        if e.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEMOTION):
            pos = self.ui.logical(e.pos)
        if e.type == pg.MOUSEMOTION:
            rel = tuple(v / self.ui.scale for v in e.rel)
        if e.type == pg.MOUSEWHEEL:
            self.scroll(e.y, self.ui.logical(pg.mouse.get_pos()))
        if e.type == pg.MOUSEBUTTONUP:
            self.drag = None
        if e.type == pg.MOUSEBUTTONDOWN:
            if e.button == 1:
                if self.overlay:
                    action = self.ui.action(pos)
                    if action == "map-click":
                        self.map.pick(self, pos)
                    else:
                        self.action(action)
                    return
                now = pg.time.get_ticks()
                then, name, point = self.lastclick
                if name and now - then < 420 and math.dist(point, pos) < 10:
                    self.lastclick = (0, None, point)
                    self.choose(name, True, record=False, approach=True)
                    return
                key = self.ui.action(pos) if self.show else None
                if key=="binary-phase":
                    self.drag="phase"
                    self.systems.lab.scrub(pos[0])
                    return
                if key == "scrollbar":
                    self.drag = 1
                if key:
                    self.action(key)
                    return
                for r, n in self.markers.hits + self.sky.hits:
                    if r.collidepoint(pos):
                        now = pg.time.get_ticks()
                        double = (
                            self.lastclick[1] == n and now - self.lastclick[0] < 420
                        )
                        self.choose(n, double, record=not double, approach=double)
                        self.lastclick = now, n, pos
                        return
            elif not self.overlay and e.button in (2, 3):
                self.drag = e.button
        if e.type == pg.MOUSEMOTION:
            if self.drag in (2, 3) and self.cam.flight:
                self.tracking = None
            if self.drag=="phase":
                self.systems.lab.scrub(pos[0])
            if self.drag == 1:
                bar = self.ui.bar
                self.ui.scroll = int(
                    np.clip((pos[1] - bar.y) / bar.h, 0, 1) * self.ui.maxscroll
                )
            if self.drag == 2:
                self.cam.pan(*rel, self.size[1])
            if self.drag == 3:
                self.cam.turn(*rel, self.prefs["sensitivity"])

    def tick(self, dt):
        self.group.update_emphasis(self.selected, dt)
        self.cosmos.advance(dt)
        if self.academy.active:
            self.academy.tick(dt)
            if self.academy.paused:
                dt = 0
        cam = self.cam
        cam.speed_factor = (0.6, 1, 1.7, 3)[self.prefs["journey"]]
        if not self.overlay:
            k = pg.key.get_pressed()
            movement = (
                k[pg.K_d] - k[pg.K_a],
                k[pg.K_w] - k[pg.K_s],
                k[pg.K_e] - k[pg.K_q],
            )
            if any(movement):
                self.tracking = None
                cam.move(*movement, dt, pg.key.get_mods() & pg.KMOD_SHIFT)
            if (
                self.prefs["Slow rotation"]
                and not cam.flight
                and not self.drag
                and cam.mode == "Orbit"
            ):
                cam.yaw += dt * 0.055
        if cam.mode == "Orbit" and self.selected in self.renderer.star_index:
            # Catalog sprites have no physical radius. Stop well inside the
            # maximum sprite size, before clipping the star or its marker.
            target = cam.flight[3][0] if cam.flight else cam.pos
            if np.array_equal(target, self.atlas[self.selected]["xyz"]):
                cam.floor = 0.02
        if (
            not cam.flight
            and cam.mode == "Orbit"
            and (
                np.linalg.norm(cam.pos) < 0.01
                or self.tracking
                and self.atlas[self.tracking]["category"] == BH
                and not self.atlas[self.tracking].get("system")
            )
        ):
            cam.goal = max(cam.goal, 0.36)
        self.systems.rate = TIMES[self.prefs["rate"]]
        self.systems.time += dt * self.systems.rate
        self.systems.lab.advance(dt)
        if self.prefs["rate"]:
            self.beams.time += dt
        if self.tracking != self.selected:
            self.tracking = None
        o = self.atlas.get(self.tracking, {})
        if o and cam.mode == "Orbit":
            if o["category"] == "Neutron stars" and not o.get("system"):
                # Keep the orbit resolvable at Galactic coordinates.
                cam.floor = 1e-7
            if o.get("pairs"):
                self.systems.positions(o["system"])
                if cam.flight:
                    cam.flight[3][0][:] = o["xyz"]
                else:
                    cam.pos = o["xyz"].copy()
            if "radius" in o:
                self.systems.positions(o["system"])
                cam.floor = o["radius"] * (
                    2.55 if self.tracking in ("Saturn", "Uranus") else 1.52 * extent(self.tracking)
                )
                if cam.flight:
                    cam.flight[3][0][:] = o["xyz"]
                else:
                    cam.pos = o["xyz"].copy()
            if not cam.flight:
                self.elapsed += dt
                if self.prefs["arrival"] and o.get("radius") and not self.drag:
                    cam.yaw += dt * 0.018
        if o.get("speculative") and cam.mode == "Orbit":
            cam.floor = .48
            cam.goal = max(cam.goal, cam.floor)
        if o.get("cosmic") and cam.mode == "Orbit":
            cam.floor = 0.36 if o.get("bh") or o.get("category") == BH else 0.002
            if not cam.flight:
                cam.goal = max(cam.floor, cam.goal)
        cam.update(
            0
            if self.cosmos.tour
            and self.cosmos.paused
            or self.academy.active
            and (self.academy.paused or self.overlay)
            else dt
        )
        if cam.mode == "Free" and not cam.flight:
            self.systems.keep_outside(cam)

    def paths(self, paths, col):
        for path in paths:
            xy, z = self.cam.project(path, self.view)
            good = (z > 0) & (np.max(abs(xy), axis=1) < 16000)
            edges = np.flatnonzero(np.diff(np.r_[False, good, False]))
            for start, end in edges.reshape(-1, 2):
                if end - start >= 2:
                    self.ui.aalines(col, False, xy[start:end])

    def theory_view(self):
        o = self.atlas.get(self.location, {})
        return (o.get("speculative", False) and self.cam.mode == "Orbit"
                and not self.cam.flight and np.linalg.norm(self.cam.eye-o["xyz"]) < 12)

    def render(self, fps=0):
        pixels = pg.display.get_window_size()
        self.size = w, h = self.ui.layout(pixels)
        if w < 2 or h < 2:
            return
        ui, cam, r = self.ui, self.cam, self.renderer
        side = (
            (min(374, w * 2 // 5) + 20)
            if self.selected and self.show and self.panel_open
            else 0
        )
        self.view = (max(1, w - side), h)
        # Leave room for near-side arms above the navigation bar.
        cam.shift = (
            0.0
            if cam.mode == "Sky"
            else 0.149
            * np.clip((400000 - cam.dist) / 230000, 0.0, 1.0)
            * min(1.0, max(0.0, (cam.dist - 75000.0) / 26000.0))
            * max(0.0, 1.0 - abs(cam.pitch - 0.59))
        )
        # Aim in the unobstructed area, but draw the sky across the entire
        # window, including the space above and below the details panel.
        viewport = (pixels[0] - ui.px(side), pixels[1])
        r.start(
            cam.eye,
            cam.basis,
            pixels,
            cam.focal(pixels[1]),
            cam.shift,
            cam.dist,
            viewport[0] / pixels[0] - 1.0,
        )
        # Reuse only the static sky. Planets, black holes and UI remain live.
        view_key = (
            pixels,
            viewport,
            cam.eye.tobytes(),
            cam.basis.tobytes(),
            cam.dist,
            cam.shift,
            cam.fov,
            cam.mode,
            self.selected,
            tuple(self.group.levels.items()),
            r.level,
            self.prefs["Background stars"],
            self.prefs[NEB],
            self.prefs[CLU],
        )
        distant = cam.mode != "Sky" and (
            cam.dist > 10e6 or np.linalg.norm(cam.eye) > 12e6
        )
        if distant and self.prefs["Background stars"] and self.overlay != "timeline":
            r.draw("far", 6, 0.38)
        if not distant and not r.reuse_background(view_key, pixels):
            if self.prefs["Background stars"]:
                if cam.mode != "Sky":
                    r.draw("far", 6)
                self.group.render()
                if cam.mode == "Sky":
                    r.draw("sky", 5)
            if cam.mode != "Sky":
                if self.prefs[NEB]:
                    draw_nebulae(self)
                if self.prefs[CLU]:
                    draw_clusters(self)
            if cam.mode != "Sky":
                r.draw_stars(cam, self.selected)
            r.save_background()
        self.group.holes(viewport)
        self.cosmos.draw()
        if cam.mode != "Sky":
            draw_events(self)
            target = self.atlas.get(self.location, {})
            r.unresolved(cam, self.atlas.get(target.get("system"), target))
            self.beams.draw(self, viewport)
        if not self.show:
            self.systems.draw(viewport)
            self.sky.hits = []
            self.markers.hits = []
            return
        ui.begin(pixels)
        ui.clip((0, 0, *self.view))
        if (
            self.prefs["Coordinate grid"]
            or self.prefs["localgrid"]
            and cam.dist > 500000
        ) and cam.mode != "Sky":
            grid(self)
        if self.selected:
            paths = self.markers.lines[self.selected]
            pulse = int(177 + 30 * math.sin(pg.time.get_ticks() * 0.002))
            if self.selected.endswith(" Arm") or self.selected == "Orion Spur":
                for path in paths:
                    xy, z = cam.project(path, self.view)
                    if z.min() > 0:
                        ui.lines((*WHITE, 63), False, xy.tolist(), 9)
            if self.selected == "Magellanic Stream" and self.prefs["Background stars"]:
                distance = np.linalg.norm(cam.eye - self.atlas[self.selected]["xyz"])
                pulse = int(pulse * np.clip((distance - 450000) / 400000, 0, 1))
            if self.selected in VIEWS and self.prefs["Background stars"]:
                obj = self.atlas[self.selected]
                ratio = np.linalg.norm(cam.eye - obj["xyz"]) / obj["zoom"]
                pulse = int(pulse * np.clip((ratio - 1.5) / 1.5, 0, 1))
            if self.selected in r.ranges:
                obj = self.atlas[self.selected]
                pulse = int(
                    pulse
                    * np.clip(
                        (np.linalg.norm(cam.eye - obj["xyz"]) / obj["zoom"] - 1.3)
                        / 1.6,
                        0,
                        1,
                    )
                )
            if pulse:
                self.paths(paths, (*WHITE, pulse))
        self.sky.draw(self)
        self.group.guides()
        if not self.theory_view() and (
            0.04 <= cam.dist <= 10e6
            or cam.mode == "Sky"
            or (
                cam.dist < 0.04
                and self.atlas.get(self.selected, {}).get("category") == "Neutron stars"
            )
        ):
            ui.markers(self)
        else:
            self.markers.hits = []
        self.systems.draw(viewport)
        self.systems.labels()
        self.cosmos.labels()
        ui.clip(None)
        ui.chrome(self, fps)
        panel = self.selected if self.selected and self.panel_open else None
        if not self.overlay:
            ui.transition(
                "panel",
                (panel, self.academy.part) if panel and self.academy.active else panel,
            )
        if panel and self.academy.active:
            if self.academy.tab:
                self.academy.panel()
        elif panel and self.systems.lab.current and self.systems.lab.open:
            self.systems.lab.panel()
        elif panel:
            ui.info(self)
        elif self.selected:
            ui.button(
                (w - 179, 82, 156, 34),
                "Show guide" if self.academy.active else "Object details",
                "details",
            )
        if pg.time.get_ticks() < self.until and not self.selected and not self.overlay:
            ui.label(self.message, w // 2, h - 98, 14, SUB, False, "center")
        navigation(self)
        if self.academy.active:
            self.academy.hud()
            if panel and not self.academy.tab:
                self.academy.dialogue()
        else:
            self.cosmos.hud()
        ui.transition("menu", self.overlay)
        # These menus replace the whole HUD texture. Keep it on the GPU while
        # unchanged, but preserve button routing and the live 3D view beneath.
        key = None
        if (
            self.overlay in ("photo", "library", "settings", "menu", "controls")
            and ui.reveal == 1
            and ui.physical((w, h)) == pixels
        ):
            key = (
                self.overlay,
                self.selected,
                ui.tex,
                ui.scale,
                ui.mouse,
                self.audio_ok,
                self.previous_volume,
                tuple((k, v) for k, v in self.prefs.items() if not isinstance(v, list)),
            )
            if key == ui.menu_key:
                ui.actions.extend(ui.menu_actions)
                ui.finish(upload=False)
                return
        ui.menu_key = key
        if self.overlay:
            start = len(ui.actions)
            overlay(self)
            if key is not None:
                ui.menu_actions = ui.actions[start:]
        ui.finish()
