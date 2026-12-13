#version 430
#include "common.glsl"
uniform sampler2D photo,canopy,child;
void main(){
    vec2 s=screen();
    vec3 base=texture(photo,uv).rgb;
    vec4 img=texture(canopy,s);
    vec4 m=texture(child,uv);
    vec2 r=vec2(.76/1920.,.76/1080.);
    float wide=step(442.012,t);
    float inv=1.-wide;
    float rim=sat(m.a-texture(child,uv+r*vec2(2.51,4.76)).a);
    rim*=.584+.263*sin(t*2.161);
    vec3 col=base;
    float s0=(t-431.412);
    float travel=ramp(432.24,437.54,t);
    float easeout=ramp(438.27,441.51,t);
    vec2 sun=mix(vec2(.736-.047*travel+.04*easeout,-.034),vec2(.732,-.231),wide);
    vec2 q=asp*(s-sun);
    float h=length(q);
    float theta=atan(q.x,q.y);
    float branches=fb(vec2(theta*8.57+sin(s0+.1)+.17*s0,.25*s0));
    float blade=.54*branches+.2*noise(vec2(theta*87.+.146*s0,4.+.413*s0))+.26*noise(vec2(theta*54.-.193*s0,14.21+.547*s0));
    float warm=.671*exp(-3.56*h)*(.77+sin(1.171*s0)*.14);
    float dazzle=ramp(.498,.67,blade)*max(0.,1.26-h)*(.321+.078*sin(2.57*s0));
    float glimmer=exp(-.7*h)*(.025+.099*smoothstep(.04,.21,blade-.53));
    float shaft=warm+dazzle+glimmer;
    float fine=step(0.,m.a)*rim*.34;
    col=mix(col,vec3(1.),sat(fine+shaft*(.63-.48*m.a)));
    col=mix(col,vec3(img.r),img.a);
    col=mix(col,vec3(1.),sat(img.a*shaft*.61));
    // Visible suspended dust, not the winter flakes. Move with a light crosswind.
    for(int j=0;j<4;j++){
        float k=float(j);
        vec2 r=s*vec2(1.77778,1.);
        vec2 f=(r+vec2(-(.147+.051*k)*s0,.047*sin(.817*s0+1.4*k+.89*r.x)-.038*k*s0))*vec2(3.81,2.708)+31.7*k;
        vec2 id=floor(f);
        float v=hash(id);
        vec2 z=(fract(f)-.129-.732*vec2(hash(id+.45),hash(id+4.1)))/vec2(3.81,2.708);
        float sc=.00067+v*v*.00244;
        float dust=exp(-dot(z,z)/(sc*sc))*(.51+.48*sin(s0*3.11+v*6.28));
        col=mix(col,vec3(1.),dust*.87*(1.-m.a*.94));
    }
    // The sun on the river grows out of the pure white title card.
    float dawn=ramp(431.412,432.575,t+.19*(.5-s.y)+.16*(s.x-.5));
    float burn=ramp(431.412,431.76,t);
    float tone=sat((col.r-.49)*1.104+.49);
    tone=mix(1.,tone,dawn*burn);
    frag=vec4(mono(tone),1.);
}
