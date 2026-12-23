#version 330
// SPDX-License-Identifier: GPL-3.0-only
in vec2 uv;
uniform vec3 center;
uniform float bound, focal, offsetX;
uniform vec2 screen;
out vec3 ray;
void main(){
    // Project the object's enclosing sphere, including perspective at close range.
    float span = bound * (1. + length(center.xy)/center.z)
                       / sqrt(max(.01, 1. - pow(bound/center.z, 2.)));
    ray = center + vec3((2.*uv-1.) * span, 0.);
    gl_Position = vec4(ray.xy*focal*2./screen,0.,center.z);
    gl_Position.x += offsetX*center.z;
}
