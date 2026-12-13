#version 430
in vec2 uv;
out vec4 frag;
uniform sampler2D ink;
void main(){
    vec4 c=texture(ink,uv);
    frag=vec4(vec3(1.-c.a+c.r),1.);
}
