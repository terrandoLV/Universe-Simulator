# SPDX-License-Identifier: GPL-3.0-only
# SPDX-License-Identifier: GPL-3.0-only
"""Schwarzschild disk images with an illustrative, enlarged angular scale."""

from pathlib import Path

import moderngl as gl
import numpy as np

VERT = """#version 330
uniform vec2 center, screen;
uniform float radius;
out vec2 offset;
void main(){
    offset = (vec2(gl_VertexID & 1, gl_VertexID >> 1)*2.-1.)*7.;
    gl_Position = vec4((center+radius*offset)*2./screen-1., 0., 1.);
}"""


def light_paths():
    """Tabulate inverse radius at each polar angle for parallel incoming rays.

    u = Schwarzschild radius / r. The critical impact parameter is one
    shadow radius. Quadratic spacing resolves paths grazing the photon sphere.
    The extra row stores the total deflection of escaping rays in radians.
    """
    q = np.linspace(-1., 1., 1025)
    impact = np.maximum(.001, 1 + q*abs(q)*np.where(q < 0, 1., 6.))
    paths = np.zeros((514, len(q)), 'f4')
    step = np.pi / 512
    velocity = 2 / (np.sqrt(27.) * impact)
    u = np.zeros_like(q)
    for i in range(1, 1025):
        # Velocity Verlet for u'' = 3u^2/2 - u. Stop at capture or escape.
        velocity += .5*step*u*(1.5*u-1.)
        v = u + step*velocity
        escaped = (v < 0) & (u > 0)
        paths[-1, escaped] = step*(i-1 + u[escaped]/(u[escaped]-v[escaped])) - np.pi
        u = np.clip(v, 0., 1.)
        velocity += .5*step*u*(1.5*u-1.)
        velocity[(u == 0) | (u == 1)] = 0
        if i % 2 == 0:
            paths[i//2] = u
    # Paths still looping at two turns exceed the sky displacement limit.
    paths[-1, (impact >= 1) & (paths[-1] == 0)] = np.pi
    return paths


class BlackHole:
    def __init__(self, ctx):
        self.ctx = ctx
        shader = Path(__file__).parent / "shaders" / "black_hole.frag"
        self.program = ctx.program(vertex_shader=VERT, fragment_shader=shader.read_text())
        self.quad = ctx.vertex_array(self.program, [])
        self.paths = None
        self.sky = None
        self.theory = None

    def render(self, cam, size, time, name, noise):
        xy, z = cam.project(np.zeros(3), size)
        if z < .15 or z > 130:
            return
        focal = cam.focal(size[1])
        radius = .118 * focal / z
        if radius <= .7:
            return
        screen = self.ctx.viewport[2:]
        if np.any(xy < -7*radius) or np.any(xy > np.array(screen)+7*radius):
            return
        self.prepare_paths()
        self.capture_sky(screen)
        self.paths.use(5)
        noise.use(1)
        # Sky-plane basis with +Y along the projected disk normal.
        normal = cam.basis[:2, 2]
        up = normal / max(1e-8, np.linalg.norm(normal))
        if np.linalg.norm(up) < .99:
            up = (0., 1.)
        values = dict(screen=screen, center=(xy[0], size[1]-xy[1]), radius=radius,
                      up=tuple(up), elevation=-cam.forward[2], focal=focal,
                      azimuth=cam.yaw, clock=time, sky=4, paths=5, noiseTex=1,
                      quiet=name.startswith(("Gaia BH","OGLE-")), blue=name=="GRS 1915+105")
        for key, value in values.items():
            self.program[key].value = value
        self.ctx.blend_func = gl.ONE, gl.ONE_MINUS_SRC_ALPHA
        self.quad.render(gl.TRIANGLE_STRIP, vertices=4)
        self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA

    def prepare_paths(self):
        if self.paths is None:
            data = light_paths()
            self.paths = self.ctx.texture(data.shape[::-1], 1, data.tobytes(), dtype='f4')
            self.paths.repeat_x = self.paths.repeat_y = False

    def capture_sky(self, screen):
        # Copy only the scene, before labels and jets. Never read back to CPU.
        source = self.ctx.fbo or self.ctx.screen
        if self.sky is None or self.sky.size != screen:
            if self.sky is not None:
                self.sky.color_attachments[0].release()
                self.sky.release()
            self.sky = self.ctx.framebuffer(self.ctx.texture(screen, 4))
        self.ctx.copy_framebuffer(self.sky, source)
        self.sky.color_attachments[0].use(4)

    def illustrate(self, cam, size, delta, model, clock, noise):
        """Draw a cutaway or an extended lens only while visiting that model."""
        xy, z = cam.project(cam.eye - delta, size)
        focal = cam.focal(size[1])
        if z <= 0 or z > 360:
            return
        radius = (.335 if model < 3 else .306) * focal / z
        screen = self.ctx.viewport[2:]
        if radius < .6 or np.any(xy < -4*radius) or np.any(xy > np.array(screen)+4*radius):
            return
        if self.theory is None:
            shader = Path(__file__).parent / "shaders" / "theory.frag"
            self.theory = self.ctx.program(vertex_shader=VERT, fragment_shader=shader.read_text())
            self.section = self.ctx.vertex_array(self.theory, [])
        if model >= 3:
            self.capture_sky(screen)
        if model == 5:
            self.prepare_paths()
            self.paths.use(5)
        noise.use(1)
        values = dict(screen=screen, center=(xy[0],size[1]-xy[1]), radius=radius,
                      focal=focal, model=model, time=clock, sky=4, paths=5, noiseTex=1)
        for key,value in values.items():
            self.theory[key].value=value
        self.theory["world"].write(cam.basis.astype("f4").tobytes())
        self.ctx.blend_func=gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.section.render(gl.TRIANGLE_STRIP,vertices=4)
