# SPDX-License-Identifier: GPL-3.0-only
"""Illustrative disk geometry, emissive particles and a spherical silhouette."""

import moderngl as gl
import numpy as np

VERT = """#version 330
uniform mat3 basis;
uniform vec3 eye;
uniform vec2 screen;
uniform float focal, time, offsetX;
uniform int layer;
in vec2 coord;
out vec2 uv;
out float depth;
void main() {
    vec3 p= -basis*eye;
    uv=coord;
    if(layer==0){
        p.xy+=coord*.32;
    } else {
        float radius=coord.y;
        float a=coord.x+(layer==2 ? time*.19/pow(radius*3.,1.5):0.);
        p+=basis*vec3(cos(a)*radius,sin(a)*radius,layer==2?.002:0.);
    }
    depth=p.z;
    gl_Position=vec4(p.xy*2.*focal/screen,0.,p.z);
    gl_Position.x+=offsetX*p.z;
    gl_PointSize=clamp(focal*.004/max(p.z,.01),1.,4.);
}"""
FRAG = """#version 330
in vec2 uv;
in float depth;
uniform vec2 screen, center;
uniform float radius, time, front;
uniform int layer;
out vec4 frag;
void main(){
    if(layer==0){
        float r=length(uv)*.32/.118;
        vec3 c=vec3(1.,.32,.045);
        float g=exp(-3.7*abs(r-1.));
        float rim=exp(-65.*abs(r-1.));
        frag=vec4(c*(.48*g+rim)+vec3(.9,.78,.44)*rim,r<1.?1.:min(1.,g+rim));
        if(r<.98)frag=vec4(0.,0.,.002,1.);
    }else{
        if(depth>front && length(gl_FragCoord.xy-center)<radius)discard;
        float a=uv.x, r=uv.y;
        float wave=sin(a*4.-time*1.3+58.*r);
        float strand=sin(280.*r+wave*1.4+sin(a*3.-time));
        float k=(r-.134)/.52;
        float alpha=(1.-smoothstep(.0,1.,k))*(.52+.18*strand+.11*wave);
        vec3 color=mix(vec3(1.,.58,.15),vec3(.95,.13,.015),smoothstep(.0,.53,k));
        color+=vec3(1.,.85,.51)*exp(-55.*abs(k-.07));
        frag=layer==1 ? vec4(color,alpha) : vec4(1.,.78,.42,.85*(1.-k));
    }
}"""


class BlackHole:
    def __init__(self, ctx):
        self.ctx = ctx
        self.program = ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.parts = []
        rng = np.random.default_rng(7)
        angles = np.repeat(np.linspace(0, 2 * np.pi, 241), 2)
        for data in (
            [[-1, -1], [1, -1], [-1, 1], [1, 1]],
            np.column_stack((angles, np.tile([0.134, 0.654], 241))),
            rng.uniform([0, 0.14], [2 * np.pi, 0.6], (1150, 2)),
        ):
            buf = ctx.buffer(np.array(data, "f4").tobytes())
            self.parts.append(ctx.simple_vertex_array(self.program, buf, "coord"))

    def render(self, cam, size, time):
        xy, z = cam.project(np.zeros(3), size)
        if z < 0.15 or z > 130:
            return
        p = self.program
        p["basis"].write(cam.basis.T.astype("f4").tobytes())
        p["eye"].value = tuple(cam.eye)
        screen = self.ctx.viewport[2:]
        p["screen"].value = screen
        p["offsetX"].value = size[0] / screen[0] - 1.0
        p["focal"].value = cam.focal(size[1])
        p["time"].value = time
        p["center"].value = (xy[0], size[1] - xy[1])
        p["front"].value = z
        p["radius"].value = 0.118 * cam.focal(size[1]) / z
        for i, part in enumerate(self.parts):
            p["layer"].value = i
            self.ctx.blend_func = gl.SRC_ALPHA, gl.ONE if i else gl.ONE_MINUS_SRC_ALPHA
            part.render(gl.POINTS if i == 2 else gl.TRIANGLE_STRIP)
