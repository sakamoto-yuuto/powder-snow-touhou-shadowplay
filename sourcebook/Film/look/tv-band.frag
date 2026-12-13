#version 430
#include "common.glsl"
// The rear risers are beyond the pool of light. Keep a narrow key around
// each silhouette, with ink on white, reflected light in the blackout.
uniform sampler2D under,upper;
uniform float exposure,aperture;
void main(){
    vec2 xy=screen();vec2 dx=px*aperture;
    vec3 base=texture(under,uv).rgb;
    vec4 x=texture(upper,xy);
    vec4 sig=x*.414;
    sig+=.11*(texture(upper,xy+dx)+texture(upper,xy-dx)+texture(upper,xy+dx*vec2(1.,-1.))+texture(upper,xy+dx*vec2(-1.,1.)));
    sig+=.073*(texture(upper,xy+dx*vec2(.0,1.78))+texture(upper,xy-dx*vec2(.0,1.78)));
    float white=smoothstep(.347,.628,base.g);
    float ink=sig.r/max(.042,sig.a);
    float density=exposure*sig.a*(1.-.47*white);
    vec3 bandImage=mono(mix(.02+.873*ink,.97-.914*ink,white));
    frag=vec4(mix(base,bandImage,density),1.);
}
