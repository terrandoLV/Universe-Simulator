#version 330
// SPDX-License-Identifier: GPL-3.0-only
in vec2 uv;
uniform vec3 center,light;
uniform mat3 basis;
uniform float stretch;
uniform float focal,tilt,radiusPx,offsetX;
uniform vec2 screen;
uniform int layer,style;
out vec3 normal,offset;
out vec2 st;
void main(){
 st=uv;
 float a=6.283185*uv.x,b=3.141593*(uv.y-.5);
 vec3 p=vec3(cos(b)*cos(a),cos(b)*sin(a),sin(b));
 if(layer==2)p=vec3(cos(a),sin(a),0.)*mix(1.13,2.33,uv.y);
 if(style==1)p*=stretch;
 if(style==6)p+=light*dot(p,light)*.19;
 if(style==5)p.x*=1.43;
 normal=mat3(cos(tilt),0,-sin(tilt),0,1,0,sin(tilt),0,cos(tilt))*p;
 offset=basis*normal;
 if(layer==1)offset=vec3((uv*2.-1.)*max(3.,(style==1?26.:12.)/radiusPx),0.);
 vec3 v=center+offset;
 gl_Position=vec4(v.xy*focal*2./screen,0.,v.z);
 gl_Position.x+=offsetX*v.z;
}
