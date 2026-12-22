#version 330
// SPDX-License-Identifier: GPL-3.0-only
in vec2 offset;
out vec4 frag;
uniform sampler2D sky, paths, noiseTex;
uniform vec2 screen, up;
uniform float radius, elevation, focal, azimuth, clock;
uniform bool quiet, blue;
const float PI=3.14159265;

float bell(float x){return exp(-x*x);}

// Color and opacity at one equatorial crossing, in Schwarzschild radii.
vec4 disk(float u, float angle, float side, float width){
    float r=1./max(.001,u);
    float gas=smoothstep(2.8,3.45,r)*(1.-smoothstep(7.,15.,r));
    if(gas<.001)return vec4(0.);
    float speed=pow(3./r,1.5);
    // Two overlapping orbital phases avoid indefinitely winding up the noise.
    float cycle=clock*.12;
    float a=angle+azimuth;
    float radial=log(r);
    vec2 uv=vec2(a/(2.*PI),radial*1.7);
    vec2 drift=vec2(speed*.88,0.);
    float n=mix(textureLod(noiseTex,uv-fract(cycle)*drift,0.).r,
                textureLod(noiseTex,uv-fract(cycle+.5)*drift,0.).r,
                abs(2.*fract(cycle)-1.));
    float band=radial*3.5+.081*sin(3.*a+radial*6.-clock*.22)+.15*n;
    float filaments=textureLod(noiseTex,vec2(uv.x*3.-clock*.08,band),width*.63).r;
    float streaks=textureLod(noiseTex,vec2(uv.x-clock*.06,band*3.7),width+1.).r;
    float density=.22+1.14*filaments*filaments+.94*n*n+.67*streaks;
    float boost=1./(1.+.43*side*sqrt(3./r));
    float heat=pow(3.1/r,.86)*sqrt(boost);
    vec3 color=mix(vec3(1.,.12,.018),vec3(1.,.69,.26),smoothstep(.23,1.,heat));
    color+=vec3(.17,.28,.52)*smoothstep(.69,1.22,heat);
    float power=gas*density*pow(heat,1.65)*boost*1.95;
    return vec4(color*power,gas*min(.96,density*.76));
}

// The second plane crossing images the underside behind the shadow.
vec4 crossings(float x,vec2 e,float inc,float height,float lod){
    float phi=atan(abs(height),-sign(height)*e.y*inc);
    float angle=atan(e.x*sin(phi),cos(phi)*inc-e.y*sin(phi)*height);
    float u=textureLod(paths,vec2(x,(.5+phi*256./PI)/514.),0.).r;
    float u2=textureLod(paths,vec2(x,(256.5+phi*256./PI)/514.),0.).r;
    vec4 front=disk(u,angle,e.x*inc,lod);
    vec4 back=disk(u2,angle+PI,e.x*inc,lod+1.);
    return front+(1.-front.a)*back*.78;
}

void main(){
    float b=length(offset);
    if(b>=7.)discard;
    float pixel=1./radius;
    vec2 dir=offset/max(.00001,b);
    vec2 e=vec2(dot(dir,vec2(up.y,-up.x)),dot(dir,up));
    float inc=sqrt(max(0.,1.-elevation*elevation));
    float q=sign(b-1.)*sqrt(abs(b-1.)/(b<1.?1.:6.));
    float x=(512.5+512.*q)/1025.;
    float bend=texture(paths,vec2(x,513.5/514.)).r;
    float border=1.-smoothstep(4.,7.,b);
    // The star field covers only the current screen. Bound the angular
    // displacement and fade samples that leave the available field of view.
    float shift=border*3.6*radius*tanh(bend*focal/(3.6*radius));
    vec2 samplePx=gl_FragCoord.xy-dir*shift;
    vec2 margin=min(samplePx,screen-samplePx);
    float visible=smoothstep(0.,12.,min(margin.x,margin.y));
    vec3 background=texture(sky,samplePx/screen).rgb*visible;
    float escape=smoothstep(1.-.65*pixel,1.+.65*pixel,b);
    vec3 color=background*escape;
    float rim=abs(b-1.);
    float ring=bell(rim/max(.014,pixel)) * min(1.,.029*radius);
    vec3 glow=vec3(1.,.36,.086);
    if(quiet){
        color+=vec3(.32,.48,.75)*(.53*ring+.085*exp(-rim*10.));
    }else{
        float h=abs(elevation);
        float lod=clamp(log2(max(.01,105.*pixel/(.45+.55*h))),0.,5.);
        vec4 gas;
        if(h<.016){
            // Blend both surfaces across the finite thickness of the disk.
            gas=mix(crossings(x,e,inc,-.016,lod),crossings(x,e,inc,.016,lod),
                    smoothstep(-.016,.016,elevation));
        }else{
            gas=crossings(x,e,inc,elevation,lod);
        }
        float asym=1.-.54*e.x*inc*min(1.,b);
        vec3 light=gas.rgb;
        light+=glow*asym*(1.48*ring+.41*exp(-rim*14.)+.20*exp(-rim*3.8));
        float belt=dot(offset,up)/(.19+.60*h*b);
        light+=glow*.28*asym*bell(belt)*exp(-.36*b)*smoothstep(.77,1.4,b);
        light+=glow*.22*asym*bell((b-1.55)/.47);
        // A thin glowing lane remains visible when the two disk faces overlap.
        float edgeOn=1.-smoothstep(.0,.060,h);
        float midplane=dot(offset,up)/max(pixel,.043+.018*b);
        light+=vec3(1.,.64,.34)*edgeOn*bell(midplane)*asym*1.9*exp(-.5*b);
        if(blue)light=light.bgr*vec3(.76,1.15,1.3);
        color*=1.-gas.a;
        color+=1.-exp(-light);
    }
    float opacity=(1.-smoothstep(6.,7.,b))*smoothstep(.7,2.5,radius);
    frag=vec4(color*opacity,opacity);
}
