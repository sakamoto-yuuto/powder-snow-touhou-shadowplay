#version 430
uniform mat4 view;
in vec3 point;
in vec3 normal;
in vec3 lacquer;
in vec3 trim;
out vec3 world;
out vec3 n;
out vec3 base;
out float shine;
out float radiance;
flat out int family;
void main(){
    world=point;
    gl_Position=view*vec4(world,1.);
    n=normal;
    base=lacquer;
    shine=trim.x;
    radiance=trim.y;
    family=int(trim.z+.5);
}
