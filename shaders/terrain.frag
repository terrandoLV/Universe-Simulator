#version 330
// SPDX-License-Identifier: GPL-3.0-only
uniform sampler2D grain;
uniform vec3 center, axes, pigment, light, light2;
uniform vec2 weights;
uniform mat3 localFrame;
uniform float seed, relief, bound, radiusPx;
uniform int kind;
in vec3 ray;
out vec4 frag;

// Continuous in body coordinates, including across the poles and longitude seam.
float rock(vec3 p){
    vec2 a = p.xy + p.z*vec2(.57,-.31);
    vec2 b = p.yz + p.x*vec2(-.32,.68);
    vec2 c = p.zx + p.y*vec2(.59,.33);
    return .77*(textureLod(grain,a+seed,0.).r + textureLod(grain,b-seed,0.).r
              + textureLod(grain,c+seed*.7,0.).r - 1.5);
}

float oval(vec3 p,vec3 r){
    return (length(p/r)-1.)*min(r.x,min(r.y,r.z));
}

float shape(vec3 p){
    float d;
    if(kind==6 || kind==7){
        // Offset head and body of 67P, or two flattened contact lobes of Arrokoth.
        float a = kind==6 ? oval(p+vec3(.53,0,.17),vec3(1.02,.86,.78))
                          : oval(p+vec3(.76,0,0),vec3(1.,.95,.50));
        float b = kind==6 ? oval(p-vec3(.75,.05,.40),vec3(.70,.66,.64))
                          : oval(p-vec3(.88,0,.04),vec3(.72,.67,.46));
        float h = max(.28-abs(a-b),0.);
        d = min(a,b) - h*h*.893;
    }else{
        vec3 q = p/axes;
        if(kind==5){
            q.y += .19*q.x*q.x;
            q.z += .14*sin(3.5*q.x);
            q.yz *= 1.+.17*exp(-15.*q.x*q.x);
        }
        d = (length(q)-1.)*axes.z;
        if(kind==2) d = mix(d,pow(dot(q*q,q*q),.25)-1.,.55);
        if(kind==1) d += .21*max(0.,1.-dot(q-vec3(.15,-.97,.15),q-vec3(.15,-.97,.15))*5.);
        if(kind==3 && q.z<0.)
            d += .16*max(0.,1.-dot(q.xy,q.xy)*1.65)-.12*exp(-42.*dot(q.xy,q.xy));
    }
    // Low frequency folds change the limb. Finer scales are shaded separately.
    vec3 w = p*3.9 + seed*41.;
    return d + relief*(dot(sin(w),cos(w.zxy))*.39 + .27*rock(p*.47));
}

// Intersections of jittered spherical impact bowls with the local surface.
// Keep the rim inside its cell so a cell transition never cuts a crater in half.
vec2 bowl(vec3 p){
    vec3 id = fract(floor(p)*vec3(.1031,.11369,.13787));
    id += dot(id,id.yzx+19.19);
    vec3 j = fract((id.xxy+id.yzz)*id.zyx);
    float r = .15+.20*j.x;
    float t = length(fract(p)-.5+(j-.5)*.15)/r;
    float rim = max(0.,1.-abs(t-.91)*5.);
    float floorDepth = max(0.,1.-t*t);
    return vec2(.18*rim-floorDepth,.22*rim-.14*floorDepth);
}

vec4 terrain(vec3 p){
    vec3 q = p + vec3(17.,23.,31.)*seed;
    float region = rock(.21*p);
    float ridge = abs(rock(.87*p));
    float grit = rock(3.7*p);
    float dust = rock(15.*p);
    vec2 impacts = bowl(q*1.65) + .68*bowl(q*4.6) + .42*bowl(q*12.7);
    if(kind==6 || kind==5) impacts *= .22;
    if(kind==15) impacts *= .36;
    if(kind==7 || kind==8 || kind==9 || kind==11) impacts *= .1;
    float h = .013*region + .011*ridge + .0028*grit + .00075*dust + .033*impacts.x;
    vec3 c = pigment * (.90 + .50*region + .33*ridge + .30*grit + .18*dust + impacts.y);
    if(kind==1){
        float basin = length(normalize(p/axes)-vec3(.15,-.97,.15));
        c *= .72+.28*smoothstep(.29,.44,basin)+.19*exp(-900.*(basin-.425)*(basin-.425));
    }
    if(kind==1 || kind==3){
        float band = p.z + .09*p.y + .044*region + .008*ridge;
        float grooves = pow(.5+.5*cos(82.*band),7.)*exp(-19.*band*band);
        h -= .0016*grooves;
        c *= 1.-.18*grooves;
    }
    if(kind==4) c += vec3(.48,.53,.6)*smoothstep(.86,1.14,-impacts.x+.21*grit);
    if(kind==6 || kind==7){
        float neck = kind==6 ? p.x+.35*p.z-.18 : p.x-.22;
        c += vec3(.30,.26,.21)*exp(-72.*neck*neck)*(.8+grit);
    }
    if(kind==8 || kind==14) c *= mix(vec3(1.),vec3(.77,.46,.32),
        smoothstep(.64,.94,(kind==8 ? -p.y : p.z)+.15*region));
    if(kind==9){
        vec2 v = vec2(abs(p.x)-.22,p.z-.09);
        v.x -= .45*v.y;
        c = mix(c,vec3(.97,.89,.77),step(p.y,0.)*(1.-smoothstep(.30,.38,length(v)+.07*ridge)));
    }
    if(kind==10) c = mix(c,vec3(.23,.13,.08),smoothstep(.48,.68,-impacts.x));
    if(kind==11){
        float crack = 1.-smoothstep(.0,.025,abs(region+.035*grit));
        c *= 1.-vec3(.22,.36,.43)*crack;
        h = .25*h-.0015*crack;
    }
    if(kind==12) c *= .38+.62*smoothstep(-.2,.2,p.y+.27*region);
    if(kind==13) h -= .1*max(0.,1.-6.*dot(p-vec3(0,-1,0),p-vec3(0,-1,0)));
    return vec4(c,h);
}

void main(){
    vec3 rd = localFrame*normalize(ray);
    vec3 origin = -localFrame*center;
    vec3 closest = origin-rd*dot(origin,rd);
    float span2 = bound*bound-dot(closest,closest);
    if(span2<=0.) discard;
    float t = -sqrt(span2);
    vec3 p = closest + t*rd;
    vec3 n = p;
    if(relief>0.){
        float eps = clamp(.22/radiusPx,.00045,.009);
        float d = 1.;
        for(int i=0;i<56;i++){
            d = shape(p);
            if(d<eps) break;
            t += .86*d;
            if(t>sqrt(span2)) discard;
            p = closest+t*rd;
        }
        if(d>eps*2.) discard;
        vec2 e = vec2(.003,0.);
        n = normalize(vec3(shape(p+e.xyy)-shape(p-e.xyy),
                           shape(p+e.yxy)-shape(p-e.yxy),
                           shape(p+e.yyx)-shape(p-e.yyx)));
    }
    vec4 material = terrain(p);
    // Surface gradient bump mapping, independent of viewing direction.
    vec3 dx = dFdx(p), dy = dFdy(p);
    vec3 u = cross(dy,n), v = cross(n,dx);
    float det = dot(dx,u);
    vec3 grad = u*dFdx(material.a)+v*dFdy(material.a);
    float strength = smoothstep(12.,110.,radiusPx);
    vec3 normal = normalize(n-strength*sign(det)*grad/max(abs(det),1e-10));
    vec3 sun = light;
    vec2 diffuse = max(vec2(0.),vec2(dot(normal,sun),dot(normal,light2)));
    diffuse *= smoothstep(vec2(-.12),vec2(.18),vec2(dot(n,sun),dot(n,light2)));
    if(kind==6 || kind==7){
        float s = .035;
        for(int i=0;i<10;i++){
            diffuse.x = min(diffuse.x, .12+.88*smoothstep(-.025,.005,shape(p+sun*s)));
            s *= 1.57;
        }
    }
    float lighting = .092+1.13*dot(weights,pow(diffuse,vec2(.72)));
    frag = vec4(material.rgb*lighting,smoothstep(1.,3.,radiusPx));
}
