#version 430
#include "common.glsl"
uniform sampler2D distant,forest,shadow,other;
uniform mat3 inversePlane;
uniform float wide;
void main(){
    vec2 s=screen();
    vec3 h=inversePlane*vec3(s,1.);
    vec2 w=h.xy/max(.00001,h.z);
    float trail=w.x-.131*sin(w.y*2.31)-.016*(w.y+10.);
    float across=abs(trail);
    float noise1=noise(4.27*w);
    float noise2=fb(15.8*w);
    float noise3=noise(88.*w);
    float roll=-7.664+.11*noise2+.103*noise1+.15*cos(w.x*2.3)-.11*pow(min(6.,abs(w.x)),1.4);
    float land=(1.-ramp(roll-.011,roll+.006,w.y))*step(0.,h.z);
    float verge=noise1*.059+.176*noise2+.053*noise3;
    float edge=ramp(1.663,1.674,across+verge);
    float edge2=ramp(1.133,1.791,across+verge)*.268;
    vec3 base=texture(distant,uv).rgb;
    vec4 cover=texture(shadow,uv);
    vec4 leaf=texture(forest,uv);
    float kid=texture(other,uv).a;
    float bath=fb(w*vec2(1.497,.8)+vec2(.063*t,.13));
    float street=smoothstep(.83,.84,.43*bath+.38*noise2+.38*noise1+.08*noise3);
    float shade=sat(.11+.78*cover.a+.058*bath+.085*street);
    float diffuse=(.024+.055*(noise2-.5)+.013*(noise3-.5)+.15*edge2+.16*street);
    float dry=1.-max(.007,diffuse);
    float sun=mix(dry,.41+.22*noise2+.23*noise1,.056+.088*edge2);
    float road=mix(sun,.226+noise2*.278+noise1*.177,edge);
    float cloud=smoothstep(.473,.491,noise2*.427+bath*.473+noise1*.1);
    float q=mix(road,(.126+.24*cloud+.075*noise3)*(1.-edge*.78),sat(.897*shade+.11*edge2));
    vec2 center=(w-vec2(.355,-10.084))*vec2(.814,.723);
    float opening=(1.-smoothstep(.078,1.43,length(center)))*wide;
    float speckle=fb(w*3.45+vec2(.048*t,.24));
    opening*=.87+.13*smoothstep(.42,.52,speckle);
    q=mix(q,sat(.989-.137*noise2),.76*opening);
    q=mix(q,road,cover.a*(.11+.29*cloud));
    q=mix(q,.033,kid*.762);
    vec3 c=mix(base,mono(q),land);
    vec2 r=vec2(1./1920.,1./1080.);
    float sunedge=max(.0,leaf.a-texture(forest,uv-vec2(-1.6,1.23)*r).a);
    c=mix(c,mono(sat(leaf.r/max(.001,leaf.a)+sunedge*.438)),leaf.a);
    frag=vec4(c,1.);
}
