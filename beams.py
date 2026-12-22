# SPDX-License-Identifier: GPL-3.0-only
"""Illustrative magnetic poles and bipolar outflows, projected in camera space."""
import math
from pathlib import Path

import moderngl as gl
import numpy as np

from cosmos import unit_axes

VERT = """#version 330
uniform vec2 screen, origin;
uniform float extent;
out vec2 offset;
void main(){
    offset = (vec2(gl_VertexID & 1, gl_VertexID >> 1)*2.-1.)*extent;
    gl_Position = vec4(2.*(origin+offset)/screen-1.,0.,1.);
}"""


class Beams:
    def __init__(self, ctx):
        self.ctx = ctx
        self.time = 0.
        shader = Path(__file__).parent / "shaders" / "beams.frag"
        self.program = ctx.program(vertex_shader=VERT, fragment_shader=shader.read_text())
        self.quad = ctx.vertex_array(self.program, [])

    @staticmethod
    def has_jet(o):
        return (o.get("category") == "Quasars"
                or o.get("classification") == "Microquasar"
                or o.get("name") in ("M87*", "Centaurus A black hole",
                                     "GRO J1655-40", "GRS 1915+105"))

    @staticmethod
    def star_radius(height, depth):
        # Match the close view, then compress the scale down to a stellar point.
        scale = min(1., (2. / depth)**.14)
        return max(2.5, height * min(.115, .052 * (.9 / depth)**.32) * scale)

    def draw(self, a, viewport, *, body=None, center=None, size=None):
        c = a.cam
        if c.mode == "Sky":
            return
        o = body if body is not None else a.atlas.get(a.location, {})
        kind = o.get("classification")
        neutron = body is not None or o.get("category") == "Neutron stars"
        host = o.get("name") in ("M87", "Centaurus A", "2MASX J23453268-0449256")
        radio = kind == "Radio galaxy" or host
        if not (neutron or radio or self.has_jet(o)):
            return
        _, h = viewport
        scale = 1.
        focal = c.focal(h)
        if body is None:
            center, depth = c.project(o["xyz"], viewport)
            if depth <= 0:
                return
            distance = np.linalg.norm(c.eye - o["xyz"])
            if neutron:
                # Keep the core through the same range as its Galactic marker.
                fade = min(1., (510000 - distance) / 50000)
            else:
                ratio = distance / o["zoom"]
                scale = max(1., ratio)**-.78
                fade = min(1., (16 - ratio) / 8)
            if fade <= 0:
                return
        else:
            # The planetary renderer already projected this star in local AU.
            scale = min(1., (.0003 / c.dist)**.55)
            fade = min(1., max(0., (.04 - c.dist) / .03))
            if not fade:
                return
        t = self.time
        mode = 0
        radius = 0.
        if neutron:
            mode = 2 if kind == "Magnetar" else 1
            phase = t * (1.05 if mode == 2 else 2.) + len(o["name"])
            axis = np.array([.56 * math.cos(phase), .56 * math.sin(phase), 1.])
            if body is None:
                radius = self.star_radius(h, depth)
                reach = radius * 9
            else:
                radius = max(size, .004*h)
                reach = max(.32*h*scale, 8*radius)
                mode = 3
        elif radio:
            # The lobes in cosmos.detail lie at +/- half the local X scale.
            axis = unit_axes(o)[0]
            reach = focal * o["zoom"] / (4.2 * depth)
            if host:
                # Project the normal of the tilted host disk in cosmos.detail.
                tilt = math.acos(min(1., o.get("ratio", .72)))
                axis = np.array([0., -math.sin(tilt), math.cos(tilt)]) @ unit_axes(o)
                reach *= 1.55
                fade *= min(1., depth / (.4 * o["zoom"]))
            mode = 4
        else:
            axis = np.array([0., 0., 1.])
            if o.get("bh") or o.get("category") == "Black holes":
                radius = .118 * focal / depth
            elif o.get("category") == "Quasars":
                mode = 5
            reach = h * .52 * scale + radius
        axis = c.basis @ (axis / np.linalg.norm(axis))
        projected = np.linalg.norm(axis[:2])
        direction = axis[:2] / projected if projected > 1e-8 else (0., 1.)
        span = max(1., min(reach * projected, 3 * h))
        extent = max(span * 1.1, radius * (6 if neutron else 1.5))
        if mode == 5:
            extent = max(extent, .21*h*scale)
        screen = self.ctx.viewport[2:]
        if np.any(center < -extent) or np.any(center > np.array(screen) + extent):
            return
        values = dict(screen=screen, origin=(center[0], h-center[1]), extent=extent,
                      axis=tuple(direction), tilt=axis[2], radius=radius, span=span,
                      clock=t, diskScale=scale, mode=mode, opacity=fade, noiseTex=1)
        for key, value in values.items():
            self.program[key].value = value
        a.renderer.noise.use(1)
        self.ctx.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        self.quad.render(gl.TRIANGLE_STRIP, vertices=4)
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
