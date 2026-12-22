#version 330
// SPDX-License-Identifier: GPL-3.0-only
in vec4 tint;
in vec2 cloudUV;
out vec4 frag;
uniform int kind;
uniform float quality;
uniform sampler2D noiseTex;
void main(){
    bool gas=kind==1 || kind==7 || kind==10;
    vec2 uv=(gas ? cloudUV : gl_PointCoord)*2.-1.;
    float d=dot(uv,uv);
    if(d>1.)discard;
    float g=exp(-5.*d);
    if(gas)g*=1.-smoothstep(.65,1.,d);
    float shape=kind==1 ? g : exp(-15.*d)+(.12+.087*quality)*g;
    if(kind==7){
        float n=quality<.5 ? .5 : texture(noiseTex,cloudUV).r;
        shape=g*(.23+3.35*n*n);
    }
    if(kind==10){
        float n=texture(noiseTex,cloudUV).r;
        shape=g*(.4+1.95*n*n);
    }
    if(kind==11){
        vec2 q=abs(uv);
        float rays=exp(-min(q.x,q.y)*75.)*exp(-3.8*sqrt(d));
        shape=(.46*rays+.28*exp(-25.*d)+exp(-310.*d))*(1.-smoothstep(.65,1.,d));
    }
    if(kind==2) shape=.22*g+exp(-29.*d)+.65*(1.-smoothstep(.025,.036,d));
    if(kind==4){
        float r=sqrt(d);
        shape=.62*exp(-6.*(r-.31))*(1.-smoothstep(.68,1.,r));
        if(r<.31){
            float rim=sqrt(max(0.,1.-d/.0961));
            frag=vec4(tint.rgb*(.57+.57*rim)+vec3(.07*rim),tint.a);
            return;
        }
    }
    frag=vec4(tint.rgb,shape*tint.a);
}
