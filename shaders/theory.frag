#version 330
// SPDX-License-Identifier: GPL-3.0-only
in vec2 offset;
out vec4 frag;
uniform int model;
uniform mat3 world;
uniform float radius, focal, time;
uniform vec2 screen;
uniform sampler2D sky, noiseTex, paths;
const float PI=3.141592654;

float gauss(float x){return exp(-x*x);}
float grain(vec3 p){
    return .55*textureLod(noiseTex,p.xy+.41*p.z,0.).r+
           .45*textureLod(noiseTex,p.zy-.32*p.x,0.).r;
}

// The three stellar models show their complete exterior.
vec3 exterior(vec2 q,float b){
    vec3 p=world*vec3(q,-sqrt(max(0.,1.-b*b)));
    float n=grain(.83*p);
    float veins=grain(3.8*p+vec3(.15*n));
    float fine=grain(p*13.);
    float shade=.37+.63*sqrt(max(0.,1.-b*b));
    float limb=pow(b,10.);
    vec3 c;
    if(model==0){
        // Hybrid star exterior.
        c=mix(vec3(.055,.12,.27),vec3(.38,.77,.98),n*.7+veins*.3);
        float mag=dot(p,normalize(vec3(.51*cos(.26*time),.51*sin(.26*time),1.)));
        c+=vec3(.65,.7,.7)*pow(abs(mag),32.);
        c+=.12*veins;
        c+=vec3(.33,.68,1.)*limb;
    }else if(model==1){
        // Self-bound matter nearly to the surface, enlarged electron layer.
        c=mix(vec3(.41,.055,.14),vec3(1.,.51,.22),.39+.39*n+.15*veins);
        c+=vec3(.34,.68,1.)*(.24*pow(b,7.)+.41*limb);
        c=mix(c,vec3(.18,.47,.84),.34+.22*veins);
    }else{
        // Gravastar shell.
        c=vec3(.013,.019,.045);
        c+=vec3(.17,.12,.14)*n*n+vec3(.98,.57,.18)*limb;
    }
    return c*shade*(.92+.16*fine);
}

float hash(vec2 p){
    vec3 a=fract(p.xyx*vec3(.1031,.103,.0973));
    a+=dot(a,a.yzx+33.33);
    return fract((a.x+a.y)*a.z);
}
float stars(vec2 uv){
    vec2 id=floor(uv);
    float h=hash(id);
    vec2 d=fract(uv)-.18-.64*vec2(hash(id+8.),hash(id-21.));
    float v=dot(d,d);
    return smoothstep(.75,1.,h)*(exp(-v*520.)+.09*exp(-v*36.));
}
// Two synthetic distant skies give the lens resolved structure to deform.
vec3 field(vec3 dir,bool other){
    vec3 axis=other?normalize(vec3(-.62,.59,.38)):normalize(vec3(.29,.81,.55));
    float d=dot(dir,axis);
    float n=grain(dir*.9);
    float gas=grain(dir*2.1+n*.18);
    float band=gauss((d+.097*(n-.5))*(other?5.:8.));
    float lane=gauss((d+.07*(gas-.5))*42.);
    vec3 tint=other?vec3(1.,.37,.13):vec3(.26,.48,1.);
    vec3 c=vec3(.007,.011,.026)+tint*.031*n;
    c+=mix(tint,vec3(1.,.85,.83),gas*gas)*band*(.12+1.55*n*gas)*(1.-.8*lane);
    vec2 uv=vec2(atan(dir.y,dir.x),asin(clamp(dir.z,-1.,1.)));
    float s=stars(uv*32.)+.53*stars(uv*86.);
    return c+s*mix(vec3(.61,.82,1.),vec3(1.,.84,.64),gas);
}

// Complete elliptic integral of the first kind, modulus k, via AGM.
float K(float k){
    float a=1., g=sqrt(max(1.e-6,1.-k*k));
    for(int i=0;i<5;i++){
        float v=.5*(a+g);
        g=sqrt(a*g);
        a=v;
    }
    return .5*PI/a;
}

void main(){
    float b=length(offset);
    float px=1./radius;
    vec2 dir=offset/max(b,.000001);
    if(model<=2){
        if(b>1.25)discard;
        if(b>1.){
            vec3 tint=model==2?vec3(1.,.46,.14):vec3(.24,.6,1.);
            float halo=(model==1?.68:.38)*exp(-(b-1.)*(model==1?37.:22.));
            frag=vec4(tint,halo);
        }else frag=vec4(exterior(offset,b),1.);
        return;
    }
    if(b>3.6)discard;
    float alpha=1.-smoothstep(1.55,3.6,b);
    float angle=atan(b*radius/focal);
    bool through=model==4 && b<1.;
    float bend;
    if(model==3){
        // Softened projected mass profile. Deflection vanishes on axis.
        bend=.48*b/(.74+b*b);
    }else if(model==4){
        // Ellis, observer and sources far from the throat.
        bend=through?2.*b*K(b):2.*K(1./b)-PI;
    }else{
        if(b<1.){frag=vec4(0.,0.,0.,1.);return;}
        float x=(512.5+512.*sqrt((b-1.)/6.))/1025.;
        bend=textureLod(paths,vec2(x,513.5/514.),0.).r;
    }
    float phi=through?bend:angle-bend;
    vec3 source=world*vec3(dir*sin(phi),cos(phi));
    vec3 c=field(source,through);
    vec2 uv=(gl_FragCoord.xy-dir*radius*2.*tanh(.5*bend*focal/radius))/screen;
    vec2 edge=min(uv,1.-uv);
    float valid=smoothstep(0.,.035,min(edge.x,edge.y));
    if(!through)c+=texture(sky,clamp(uv,0.,1.)).rgb*valid*.76;
    if(model==3){
        // Physical interpretation in the article: projected field density.
        c+=vec3(.084,.31,.51)*exp(-2.6*b*b)*(.79+.21*grain(source*3.));
    }else{
        // Finite pixel width blends unresolved images at the critical curve.
        c=mix(c,vec3(.47,.52,.61),.62*gauss((b-1.)/max(.005,px)));
    }
    frag=vec4(c,alpha);
}
