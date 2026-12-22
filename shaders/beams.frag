#version 330
// SPDX-License-Identifier: GPL-3.0-only
in vec2 offset;
uniform vec2 screen;
uniform vec2 axis;
uniform float tilt, radius, span, clock, opacity, diskScale;
uniform int mode;
uniform sampler2D noiseTex;
out vec4 frag;

float bell(float x){return exp(-x*x);}

void main(){
    bool star = mode>=1 && mode<=3;
    bool hot = mode==2;
    bool radio = mode==4;
    vec3 hue = hot ? vec3(1.,.32,.065) : vec3(.19,.49,1.);
    vec3 white = hot ? vec3(1.,.84,.48) : vec3(.75,.95,1.);
    float d = length(offset);
    float along = dot(offset,axis);
    float side = dot(offset,vec2(axis.y,-axis.x));
    float view = sqrt(max(0.,1.-tilt*tilt));
    float edge = star ? radius*.76 : radius;
    float t = (abs(along)-edge)/max(1.,span-edge);
    float w = max(1.35,span*(radio ? .004 : .011));
    float width = w + max(0.,t)*span*(star ? .093 : radio ? .009 : .045);
    float u = side/width;
    float dist = d/max(1.,radius);
    if((t>1. || abs(u)>5.) && (!star || dist>5.6) && !(mode==5 && d<screen.y*.21*diskScale))discard;
    float flow = t-clock*(star ? .32 : .20);
    vec2 uv = vec2(u*.16,flow*2.1+sign(along)*.21);
    float haze = texture(noiseTex,uv).r;
    float fine = texture(noiseTex,uv*3.9).r;
    float knots = pow(.5+.5*cos(flow*31.+haze*2.),4.);
    float wobble = (haze-.5)*.32 + .09*sin(flow*19.);
    float v = u - wobble;
    float envelope = (1.-smoothstep(.60,1.,t))*smoothstep(-.03,.03,t);
    if(radio)envelope = (1.-smoothstep(.92,1.,t))*smoothstep(-.01,.02,t);
    float pulse = star ? .76+.24*cos(flow*13.) : .73+.27*knots;
    float boost = star ? 1. : 1.-.48*tilt*sign(along);
    vec3 light = hue*(.31*bell(u*.40)+.66*bell(v)*(.3+haze+fine*.5));
    light += white*(.86*bell(v*3.)+.44*bell(v*1.5)*knots);
    light *= envelope*pulse*boost*smoothstep(.02,.18,view);
    if(mode==5){
        // Unresolved active nuclei have a compact, foreshortened disk.
        vec2 q=vec2(side,along/max(.12,abs(tilt)))/(screen.y*.085*diskScale);
        float r=length(q);
        float streak=sin(72.*r+2.*atan(q.y,q.x)-clock*2.);
        light+=vec3(1.,.44,.13)*bell(r)*(.72+.18*streak);
        light+=vec3(.9,.84,.78)*bell(r*2.4);
    }
    float alpha = 0.;
    if(star){
        // Unresolved magnetic features fade independently of the star.
        float detail = smoothstep(2.5,7.,radius);
        if(mode!=3)light*=detail;
        // Dipole meridians satisfy r = L sin^2(theta). Fade unresolved lines.
        float L = d*d*d / (max(1.,radius)*max(1.,side*side));
        float spacing = L*2.7;
        float aa = max(.015,fwidth(spacing));
        float line = bell((fract(spacing+.5)-.5)/aa);
        light += mix(hue,white,.35)*.26*line*detail*(1.-smoothstep(.13,.55,aa))
                 *(1.-smoothstep(3.6,5.5,L))*view*smoothstep(.96,1.1,dist);
        light += hue*(.42*exp(-2.1*abs(dist-1.))+.13*bell(dist*.5));
        if(mode!=3 && d<radius+1.){
            vec2 q=offset/radius;
            float z=sqrt(max(0.,1.-dot(q,q)));
            vec2 tex=q*.36+vec2(clock*.038,z*.22);
            float clouds=texture(noiseTex,tex).r*.7+texture(noiseTex,tex*4.).r*.3;
            float pole=pow(abs(clamp(along/radius*view-z*tilt,-1.,1.)),12.);
            vec3 surface=mix(hue,white,.20+.54*clouds+.23*z);
            surface+=white*(.45*pole+.45*exp(-5.*z));
            alpha=1.-smoothstep(radius-1.,radius+1.,d);
            light=mix(light,surface,alpha);
        }
    }else if(radius>0.){
        light*=smoothstep(radius,radius+2.,d);
    }else{
        light+=hue*.48*bell(d/(w*5.))+white*bell(d/(w*1.6));
    }
    frag=vec4(light,alpha)*opacity;
}
