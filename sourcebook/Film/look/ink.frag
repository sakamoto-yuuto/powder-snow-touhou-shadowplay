#version 430
#include "common.glsl"
uniform sampler2D under, mask, inside;
uniform float light,edge,opacity,detail,glint,overlay,sub,drop,outline,tint,streak,shade;
uniform vec2 offset;
uniform vec4 crop,eff;
uniform int mode;
vec4 raw(vec2 p){
    if(min(min(p.x,p.y),min(1.-p.x,1.-p.y))<0.)return vec4(0.);
    return texture(mask,p);
}
float opacityAt(vec2 p){
    vec2 q=(p-.5)*asp;
    float a=1.;
    if(crop.z>0.) a*=ramp(crop.x-crop.z,crop.x+crop.z,p.x);
    if(crop.z<0.) a*=ramp(crop.x-crop.z,crop.x+crop.z,p.x);
    if(crop.w!=0.) a*=ramp(crop.y-crop.w,crop.y+crop.w,p.y);
    if(eff.x!=0.)a*=ramp(eff.z-.5*eff.w,eff.z+.5*eff.w,eff.x*q.x+eff.y*q.y);
    return a;
}
void main(){
    vec2 s=screen()-offset, v=flip(s);
    vec3 b=texture(under,uv).rgb;
    vec4 m=raw(v);
    float a=m.a,part=m.g*32.;
    float w=opacity*opacityAt(s);
    if(a==0.&&edge<.001&&outline<.001){frag=vec4(b,1.);return;}
    float x=(a>0.)?min(1.,m.r/a):0.;
    vec2 r=vec2(1./1920.,1./1080.)*max(1.,1080.*px.y*.76);
    float hem=0.,seam=0.,rim=0.;
    if(edge>0.||detail>0.||outline>0.){
        vec2 dx=vec2(r.x,0.)*max(1.,edge),dy=vec2(0.,r.y)*max(1.,edge);
        vec4 n=raw(v+dy),e=raw(v+dx),d=raw(v-dy),l=raw(v-dx);
        float near=max(max(e.a,l.a),max(n.a,d.a));
        hem=sat(near-a);
        float inner=min(min(e.a,l.a),min(n.a,d.a));
        float reflect=sat(a-inner);
        rim=sat(a-raw(v+dx*.77+dy*1.35).a);
        if(detail>0.&&a>.99){
            float g=0.;
            if(n.a>.99)g=max(g,abs(n.g-m.g));
            if(e.a>.99)g=max(g,abs(e.g-m.g));
            if(l.a>.99&&d.a>.99)g=max(g,.71*abs(d.g-m.g));
            // Protect fingers, earring wires, forelock and the throat from colour collisions.
            seam=step(.024,g)*smoothstep(.46,.97,inner)*(1.-x);
            if(part>=10.&&part<11.5)seam*=.13;
            if(part>12.01&&part<15.91)seam*=.08;
            if(part>15.91)seam*=1.46;
            if(part>17.85)seam*=.86;
            if(part>1.5&&part<2.5)seam*=.47;
            if(part>=.5&&part<6.)seam*=.62;
            if(part>4.65&&part<5.35)seam*=2.06;
            if(part>1.65&&part<2.35)seam*=1.34;
            if(part>11.5&&part<12.5)seam*=.73;
        }
        if(x>.13&&outline>0.)x*=1.-outline*reflect;
    }
    if(edge>0.){
        float help=smoothstep(.21,.91,abs(luma(b)-(1.-light)));
        b=mix(b,mono(1.-light),sat(hem*w)*help);
    }
    if(mode==2)x=0.;
    x=sat(x+detail*seam+glint*rim);
    float lit=light;
    vec3 c=mono(mix(x,1.-x,lit));
    if(mode==1){
        vec3 f=texture(inside,uv).rgb;
        c=mix(c,mix(f,1.-f,sub),overlay*(1.-x));
    }
    if(mode==3)c=mix(c,mono(1.-luma(b)),overlay);
    if(mode==4)c=mix(c,mono(1.-luma(b)),overlay*(1.-x));
    if(mode==5){
        float disc=soft(length((s-vec2(.5,.45))*asp)-.35,.001);
        c=mix(c,texture(inside,uv).rgb,disc);
    }
    if(tint>0.&&m.b>.1){
        vec3 hot=m.b>.77?vec3(1.,.092,.045):vec3(.71,.096,.09);
        if(m.b>.77)hot*=.78+.32*x;
        c=mix(c,hot,tint);
    }
    if(shade>0.)c=mix(c,b*mono(1.-shade),shade);
    if(streak>0.)c=mix(c,mono(1.-lit),streak*line((s.x+.35*s.y)-1.86*u+.26,.0067));
    vec3 finalColor=mix(b,c,w*a);
    frag=vec4(finalColor,1.);
}
