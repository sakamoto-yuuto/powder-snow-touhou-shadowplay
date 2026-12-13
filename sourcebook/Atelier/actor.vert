#version 430
layout(std140,binding=0) uniform Objects { mat4 joint[192]; };
in float objectid;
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
    mat4 bone=joint[int(objectid+.5)];
    vec4 actor=bone*vec4(position,1.);
    wp=(model*actor).xyz;
    gl_Position=lens*vec4(wp,1.);
    pos=actor.xyz;
    nrm=normalize(mat3(model)*mat3(bone)*normal);
    pigments=paint;
    weight=pressure;
    col=int(round(ink));zone=int(round(region));
    if(zone==1||zone==2)pos=(headInv*actor).xyz;
    if(zone==0&&pos.z>131.){
        vec3 pivot=(headInv*actor).xyz;
        pos=mix(pos,pivot,smoothstep(131.3,136.9,pos.z));
    }
    sc=(shadow*vec4(wp,1.)).xyz*.5+.5;
}
