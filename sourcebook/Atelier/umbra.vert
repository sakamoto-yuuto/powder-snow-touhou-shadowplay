#version 430
layout(std140,binding=0) uniform Objects { mat4 joint[192]; };
in vec3 position;
in float objectid;
in float region;
in float ink;
uniform mat4 shadow;
uniform mat4 model;
uniform sampler2D palette;
flat out int skip;
void main(){
    gl_Position=shadow*model*joint[int(objectid+.5)]*vec4(position,1.);
    int k=int(round(texelFetch(palette,ivec2(0,int(round(ink))),0).w));
    skip=(int(region)==2||k==3)?1:0;
}
