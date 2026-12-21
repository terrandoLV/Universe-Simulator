#version 330
// SPDX-License-Identifier: GPL-3.0-only
uniform sampler2D surface,clouds;
uniform float clock,rotation,radiusPx,haze;
uniform int layer,style;
uniform vec3 light,center,tint;
uniform mat3 basis;
in vec2 st;
in vec3 normal,offset;
out vec4 frag;
void main(){
 float d=length(offset.xy);
 if(layer==1){
 float a=exp(-.13*d*d*radiusPx*radiusPx)*(1.-smoothstep(1.,7.,radiusPx));
 vec3 glow=tint;
 if(style==1){
 float arc=atan(offset.y,offset.x);
 float flare=pow(.5+.5*sin(arc*37.+sin(arc*17.+clock)),6.);
 a+=.62*exp(-2.6*abs(d-1.))+.27*flare*exp(-16.*abs(d-1.1));
 }else{
 glow=style==2?vec3(.23,.61,1.):style==7?vec3(1.,.55,.22):tint;
 a+=haze*exp(-14.*abs(d-1.));
 if(style==6)a+=.42*exp(-abs(offset.y)*3.-abs(offset.x)*.7)*smoothstep(0.,1.,offset.x);
 }
 frag=vec4(glow,a);return;
 }
 if(layer==2){
 float r=length(normal);
 float v=.68+.16*sin(r*40.)+.11*sin(r*130.)*exp(-90.*fwidth(r))+.07*sin(r*315.)*exp(-155.*fwidth(r));
 if(r>1.94&&r<2.03)v*=.09;
 if(r<1.46)v*=.35;
 if(style==4)v*=.45*step(.69,sin(r*67.));
 vec3 ray=normalize(center+offset);
 if(dot(offset,ray)>0. && length(cross(offset,ray))<1.)discard;
 frag=vec4(style==4?vec3(.5,.81,.88):mix(vec3(.57,.46,.35),vec3(.98,.91,.78),v),v*smoothstep(1.,10.,radiusPx));return;
 }
 float mu=dot(normalize(offset),-normalize(center+offset));
 if(mu<0.)discard;
 vec2 tc=st+vec2(.5-rotation/6.283185,0.);
 vec3 albedo=texture(surface,tc).rgb*tint;
 if(style==1){
 float flicker=texture(surface,tc*3.+clock*.004).g;
 frag=vec4(tint*(.47+.56*albedo.g+.31*flicker+.27*mu),1.);return;}
 if(style==2)albedo=mix(albedo,vec3(.98),texture(clouds,tc+vec2(.02,0)).r*.9);
 if(style==7)albedo=mix(albedo,vec3(.98,.59,.18),.78);
 float lit=dot(normalize(normal),light);
 vec3 result=albedo*(.069+1.13*pow(max(lit,0.),.65));
 result+=haze*pow(1.-mu,2.6)*smoothstep(-.38,.5,lit)*(style==2?vec3(.21,.6,1.):tint);
 if(style==3)result+=vec3(1.,.21,.02)*(.32+max(0.,lit)*.6)*smoothstep(.1,.6,albedo.r);
 frag=vec4(result,smoothstep(1.,3.,radiusPx));
}
