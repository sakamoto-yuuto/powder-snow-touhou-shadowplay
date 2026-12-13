#version 430
in vec3 position;
in vec3 normal;
in vec3 paint;
in float pressure;
in float ink;
in float region;
uniform mat4 lens;
uniform mat4 shadow;
uniform mat4 model;
uniform mat4 headInv;
out vec3 wp;
out vec3 pos;
out vec3 nrm;
out vec3 pigments;
out vec3 sc;
out float weight;
flat out int col;
flat out int zone;
void main(){
    wp=(model*vec4(position,1)).xyz;
    gl_Position=lens*vec4(wp,1);
    pos=(region==1.||region==2.)?(headInv*vec4(position,1)).xyz:position;
    nrm=mat3(model)*normal;
    pigments=paint;
    weight=pressure;
    col=int(round(ink));
    zone=int(round(region));
    sc=(shadow*vec4(wp,1)).xyz*.5+.5;
}
