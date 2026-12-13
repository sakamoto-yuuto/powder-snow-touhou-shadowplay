#version 430
#include "common.glsl"
uniform sampler2D firstTake,nextTake;
uniform float fraction;
void main(){
    vec2 p=(screen()-.5)*asp;
    vec3 a=texture(firstTake,uv).rgb,b=texture(nextTake,uv).rgb;
    float x=fraction;
    float edge=x*(1.-x);
    float m=sat(x+edge*(.179*p.y-.124*p.x));
    vec3 grey=mix(a,b,m);
    grey+=.077*(4.*edge)*pow(max(0.,1.-length(p)),2.);
    frag=vec4(grey,1.);
}
