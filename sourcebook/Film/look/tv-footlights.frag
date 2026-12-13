#version 430
#include "common.glsl"
uniform sampler2D base;
void main(){
    vec2 xy=screen();
    float w=ramp(.551,.792,xy.y);
    vec3 image=texture(base,uv).rgb;
    image*=1.-w;
    image+=mono(.271*line(xy.y-.683,.0011)+.171*line(xy.y-.694,.0006));
    frag=vec4(image,1.);
}
