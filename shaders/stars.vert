#version 330
// SPDX-License-Identifier: GPL-3.0-only
in vec3 pos, color;
in float diameter, power;
uniform mat3 basis;
uniform vec3 eye;
uniform vec2 resolution;
uniform float focal, quality, opacity, shift, offsetX, localView;
uniform int kind;
uniform float dispersion;
out vec4 tint;
out vec2 cloudUV;
void main(){
    // Catalog stars and their focused sprite share camera-relative vertices.
    vec3 p=basis*((kind==2 || kind==4 || kind==6) ? pos : pos-eye);
    if(kind>=8 && dispersion>0.) p+=basis*(dispersion*(fract(vec3(.618,.324,.713)*float(gl_VertexID))-.5));
    float z=max(.00001,p.z);
    vec2 ndc=p.xy*focal*2./resolution/z;
    ndc+=vec2(offsetX,shift);
    gl_Position=vec4(ndc,0.,p.z>0.00001?1.:-1.);
    float s=diameter, a=power*opacity;
    cloudUV=vec2(0.);
    if(kind==0){
        s*=clamp(pow(85000./z,.39),.65,3.8)*clamp(resolution.y/850.,.84,1.5);
        a*=clamp(pow(z/80000.,.38),.24,1.);
    }
    if(kind<2)a*=1.-localView*.945*smoothstep(65000.,115000.,z);
    if(kind==1 || kind==7 || kind==10){
        s=diameter*focal/z;
        a*=smoothstep(0.,1.,s)*smoothstep(.18,1.6,z/diameter);
        s=min(s,quality*155.+145.);
        if(diameter<1800.) a*=1.-smoothstep(23000.,40000.,z);
        cloudUV=vec2(gl_VertexID & 1,gl_VertexID >> 1);
        gl_Position.xy+=(cloudUV*2.-1.)*max(1.,s)/resolution;
        cloudUV.y=1.-cloudUV.y;
    }
    if(kind==5){s*=1.37; a*=1.44;}
    if(kind==4){
        s=clamp(.23*focal/z,10.,415.);
        a*=1.-smoothstep(6.,50.,z);
    }
    if(kind==2){s*=clamp(pow(4./z,.22),.36,4.);a*=1.-smoothstep(5000.,13500.,z);}
    if(kind==3){a*=1.-smoothstep(12000.,28000.,z);}
    if(kind==3) s*=clamp(pow(4500./z,.46),.35,2.);
    tint=vec4(color,a);
    if(kind==9)tint.rgb=mix(color,vec3(1.,.29,.08),smoothstep(.12,1.,length(pos)));
    gl_PointSize=max(1.,s);
}
