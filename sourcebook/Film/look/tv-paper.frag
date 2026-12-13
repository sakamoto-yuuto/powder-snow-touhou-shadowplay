#version 430
#include "common.glsl"
uniform sampler2D under, upper;
uniform float opaque;
void main(){
    vec4 q=texture(upper,screen());
    vec3 c=texture(under,uv).rgb;
    frag=vec4(mix(c,vec3(q.r),q.a*opaque),1.);
}
