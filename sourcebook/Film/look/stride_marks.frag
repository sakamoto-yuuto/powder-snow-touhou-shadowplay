#version 430
#include "common.glsl"
uniform sampler2D backdrop;
uniform mat3 ground;
uniform mat4 trail0,trail1;
uniform float intensity;
uniform int keyboard;

// The T shoe has a flared forefoot and a narrow heel. Amount along s follows
// compression of the rubber from the rear contact to the toe, all in cm.
float printAt(vec2 p, vec4 shoe, vec4 meta, float aa) {
    if (meta.x<=0.) return 0.;
    vec2 q=p-shoe.xy;
    float s=dot(q,shoe.zw), x=dot(q,vec2(shoe.w,-shoe.z))*meta.z;
    if(abs(x)>7.+aa||abs(s)>14.+aa) return 0.;
    float d=length(vec2(x-.46,(s+6.4)*.80))-4.0;
    float toe=length(vec2(x+.055*s,(s-4.2)*.57))-4.72;
    float mid=box(vec2(x-.85,s+1.7),vec2(2.58,4.1))-.45;
    float edge=min(min(d,toe),mid);
    float grains=noise(p*1.11);
    float fade=soft(s-mix(-9.,14.,meta.y),aa+2.);
    float shape=soft(edge+.83*(grains-.5),aa);
    float rim=soft(abs(edge-.24)-.6,aa);
    float tread=soft(abs(fract(.39*s+.1*abs(x))-.5)-.106,.16);
    return sat(shape*(.69+.32*grains-.17*tread)+.13*rim)*fade*meta.x;
}
float keys(vec2 p,float aa) {
    // The road is a piano viewed from above. Black keys come in two and three.
    float k=p.x/41.;
    float n=mod(floor(k+.5),7.);
    float dx=abs(fract(k+.5)-.5)*41.;
    float seam=soft(dx-.39,aa);
    float black=soft(dx-11.92,aa);
    if(n==0. || n==3.) black=0.;
    float z=mod(p.y+92.,352.);
    float span=184.+16.*cos(floor(k+.5)*.89);
    black*=soft(z-span,aa)*soft(1.-z,aa);
    float v=(1.-.56*seam)*(1.-black);
    float fade=smoothstep(.18,.47,screen().x);
    return mix(1.,v,fade);
}
void main(){
    vec3 v=ground*vec3(uv*2.-1.,1.);
    vec2 p=v.xy/max(v.z,1.e-7);
    float aa=clamp(length(fwidth(p))*.36,.11,1.72);
    float base=texture(backdrop,uv).r;
    if (keyboard==1) base=keys(p,aa);
    float inkAmount=0.;
    if(v.z>0.&&abs(p.x)<40.) {
        inkAmount=max(inkAmount,printAt(p,trail0[0],trail0[1],aa));
        inkAmount=max(inkAmount,printAt(p,trail0[2],trail0[3],aa));
        inkAmount=max(inkAmount,printAt(p,trail1[0],trail1[1],aa));
        inkAmount=max(inkAmount,printAt(p,trail1[2],trail1[3],aa));
    }
    frag=vec4(mono(base*(1.-intensity*inkAmount)),1.);
}
