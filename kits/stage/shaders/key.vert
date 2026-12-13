#version 430
in vec3 position;
in float region;
in float ink;
uniform mat4 shadow;
uniform mat4 model;
uniform sampler2D palette;
flat out int skip;
void main(){
    gl_Position=shadow*model*vec4(position,1.);
    int k=int(round(texelFetch(palette,ivec2(0,int(round(ink))),0).w));
    skip=(int(region)==2||k==3)?1:0;
}
