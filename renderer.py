# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path

import moderngl as gl
import numpy as np

from galaxy import filaments, generate, points

ROOT = Path(__file__).parent
GAS = {"filaments", "veil", "shade", "mist", "dust", "andmist", "lanes", "nebulae", "opaque", "tidal_gas"}


class Renderer:
    def __init__(self, ctx, level=1):
        self.ctx = ctx
        ctx.enable(gl.BLEND | gl.PROGRAM_POINT_SIZE)
        self.program = ctx.program(
            vertex_shader=(ROOT / "shaders/stars.vert").read_text(),
            fragment_shader=(ROOT / "shaders/stars.frag").read_text(),
        )
        self.clouds = {}
        self.target = np.zeros((1, 8), dtype="f4")
        self.upload("unresolved", self.target)
        self.background = None
        self.last_view = self.saved_view = None
        self.preset(level)
        # Very faint, fixed directions supply depth cues between sparse regions.
        rng = np.random.default_rng(247)
        field = rng.normal(size=(7800, 3))
        # Tileable, single-channel noise shared by all nearby gas sprites.
        noise = np.zeros((128, 128))
        for cells, weight in [(6, 0.42), (12, 0.28), (24, 0.17), (48, 0.1), (96, 0.07)]:
            lattice = rng.random((cells, cells))
            axis = np.arange(128) * cells / 128.0
            i = axis.astype(int)
            j = (i + 1) % cells
            f = axis - i
            f = f * f * (3 - 2 * f)
            row = lattice[:, i] * (1 - f) + lattice[:, j] * f
            noise += weight * (row[i] * (1 - f[:, None]) + row[j] * f[:, None])
        data = np.clip((noise - 0.24) * 455, 0, 255).astype("u1")
        self.noise = ctx.texture((128, 128), 1, data.tobytes())
        self.noise.build_mipmaps()
        self.noise.use(1)
        self.program["noiseTex"].value = 1
        self.upload(
            "far",
            points(
                field,
                rng.uniform([0.48, 0.61, 0.82], [1.0, 1.0, 1.0], field.shape),
                rng.uniform(1.55, 4.4, len(field)),
                rng.uniform(0.09, 0.52, len(field)),
            ),
        )

    def upload(self, name, data, *, storage=None):
        storage = self.clouds if storage is None else storage
        if name in storage:
            for obj in storage.pop(name):
                obj.release()
        buf = self.ctx.buffer(data.astype("f4", copy=False).tobytes())
        layout = "3f 3f f f /i" if name in GAS else "3f 3f f f"
        storage[name] = (
            self.ctx.vertex_array(
                self.program, [(buf, layout, "pos", "color", "diameter", "power")]
            ),
            buf,
        )

    def set_stars(self, stars):
        self.star_index = {name: i for i, name in enumerate(stars)}
        xyz, colors = zip(*stars.values())
        self.star_xyz = np.asarray(xyz, dtype=np.float64)
        self.star_batch = points(np.zeros_like(self.star_xyz), colors, 19, 1)
        self.upload("named", self.star_batch)

    def draw_stars(self, cam, selected):
        # At M31 distances a float32 coordinate can step by 0.25 ly.
        # Subtract in double precision before packing this small GPU batch.
        self.star_batch[:, :3] = self.star_xyz - cam.eye
        vao, buf = self.clouds["named"]
        buf.write(self.star_batch)
        self.draw("named", 2)
        index = self.star_index.get(selected)
        if index is not None:
            self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
            self.program["kind"].value = 4
            vao.render(gl.POINTS, vertices=1, first=index)

    def unresolved(self, cam, obj):
        """Keep the visited local source visible as its detail becomes subpixel."""
        if not obj or obj.get("cosmic"):
            return
        category = obj["category"]
        if category == "Black holes":
            # The ring becomes subpixel sooner on smaller windows. Hand off
            # to the catalog point before the lens disappears.
            scale = .118 * cam.focal(self.ctx.viewport[3])
            near, far = min(45., scale/4), min(110., scale/1.5)
            rgb = (.6, .76, 1.) if obj["name"].startswith("Gaia BH") else (1., .64, .28)
        elif obj.get("system"):
            # At this scale a planetary system blends into one stellar point.
            near, far, rgb = .24, .38, (.83, .91, 1.)
        elif category == "Stars":
            near, far = 5000., 12000.
            rgb = self.star_batch[self.star_index[obj["name"]], 3:6]
        else:
            return
        delta = obj["xyz"] - cam.eye
        distance = np.linalg.norm(delta)
        if not near < distance < 510000:
            return
        blend = min(1., (distance-near)/(far-near), (510000-distance)/50000)
        self.target[0, :3] = delta
        self.target[0, 3:6] = rgb
        self.target[0, 6:] = (14., blend)
        self.clouds["unresolved"][1].write(self.target)
        self.draw("unresolved", 6)

    def preset(self, level):
        self.saved_view = self.last_view = None
        self.level = level
        self.program["quality"].value = float(level)
        for name, data in zip(("stars", "mist", "dust"), generate(level)):
            self.upload(name, data)
            if name == "stars":
                radius = np.linalg.norm(data[:, :3], axis=1)
                bright = data[(data[:, 6] > 6.4) & (radius < 70000)]
                highlights = bright[::(2, 5, 10)[level]].copy()
                highlights[:, 6] = np.linspace(20, 78, len(highlights))
                self.upload("glints", highlights)
        self.upload("filaments", filaments(level))

    def draw(self, name, kind=0, opacity=1.0, dark=False, *, storage=None, first=0, count=-1):
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA if dark else gl.ONE
        self.program["kind"].value = kind
        self.program["opacity"].value = opacity
        vao, buf = (self.clouds if storage is None else storage)[name]
        if name in GAS:
            # Unlike points, quads stay visible when only their center leaves
            # the viewport. All clouds in the layer still use one draw call.
            vao.render(gl.TRIANGLE_STRIP, vertices=4, instances=buf.size // 32)
        else:
            vao.render(gl.POINTS, first=first, vertices=count)

    def start(self, eye, basis, size, focal, shift=0.0, dist=100000.0, offset_x=0.0):
        self.program["localView"].value = max(0.0, min(1.0, (50000.0 - dist) / 40000))
        self.program["shift"].value = shift
        self.program["offsetX"].value = offset_x
        self.overview = np.clip((dist - 26000) / 35000, 0, 1)
        self.dust_strength = 0.20 + 0.8 * min(1.0, abs(basis[2][2]) * 1.6)
        self.ctx.viewport = (0, 0, *size)
        self.ctx.clear(0.003, 0.006, 0.016)
        self.program["basis"].write(np.array(basis).T.astype("f4").tobytes())
        self.program["eye"].value = tuple(eye)
        self.program["resolution"].value = size
        self.program["focal"].value = focal

    def reuse_background(self, key, pixels):
        """Only cache after two identical views. Never read pixels back to the CPU."""
        if self.background is not None and self.background.size != pixels:
            self.background.color_attachments[0].release()
            self.background.release()
            self.background = None
            self.saved_view = None
        self.capture = key == self.last_view and pixels == self.ctx.screen.size
        self.last_view = key
        if self.capture and self.saved_view == key:
            self.ctx.copy_framebuffer(self.ctx.screen, self.background)
            return True
        return False

    def save_background(self):
        if self.capture:
            if self.background is None:
                # Only color is reused. A depth attachment would double memory.
                self.background = self.ctx.framebuffer(
                    self.ctx.renderbuffer(self.ctx.screen.size)
                )
            self.ctx.copy_framebuffer(self.background, self.ctx.screen)
            self.saved_view = self.last_view

    def galaxy(self, opacity=1):
        # Reduce overlapping light when looking along the disk.
        light = opacity * (1 - self.overview * (1 - self.dust_strength**1.13))
        self.draw("mist", 1, light * (1.09, 1, .91)[self.level])
        if self.overview:
            self.draw("filaments", 10, light * self.overview * (.92, .67, .51)[self.level])
        self.draw("dust", 1, opacity * self.dust_strength * .83, True)
        self.draw("stars", 0, opacity * (0.72 + 0.28 * self.dust_strength))
        if self.overview:
            self.draw("glints", 11, opacity * self.overview * 1.3)
        if self.dust_strength < 0.58:
            self.draw(
                "dust", 1, opacity * 0.062 * (0.58 - self.dust_strength) / 0.38, True
            )
