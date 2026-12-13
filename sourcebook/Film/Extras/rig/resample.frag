#version 430
in vec2 uv;
uniform sampler2D plate;
out vec4 frag;
void main(){
    vec2 px=1./vec2(textureSize(plate,0));
    vec2 p=px*.42;
    vec3 c=texture(plate,uv+p).rgb+texture(plate,uv-p).rgb+
           texture(plate,uv+p*vec2(1,-1)).rgb+texture(plate,uv+p*vec2(-1,1)).rgb;
    frag=vec4(.25*c,1.);
}
