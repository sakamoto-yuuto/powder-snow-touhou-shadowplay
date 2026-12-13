#version 430
uniform sampler2D source;
uniform vec2 axis;
uniform float cut;
uniform vec2 size;
out vec4 end;
vec3 light(vec2 p){
    vec3 x=texture(source,p).xyz;
    float lum=dot(x,vec3(.237,.643,.12));
    return x*mix(1.,smoothstep(.24,.888,lum),cut);
}
void main(){
    vec2 p=gl_FragCoord.xy/size;
    vec3 a=.227027*light(p);
    const vec2 s=vec2(1.384615,3.230769);
    a+=.316216*(light(p+s.x*axis)+light(p-s.x*axis));
    a+=.070270*(light(p+s.y*axis)+light(p-s.y*axis));
    end=vec4(a,1.);
}
