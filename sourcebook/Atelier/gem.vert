#version 430
uniform mat4 view;
uniform mat3 pose;
uniform vec3 centre;
uniform float radius;
in vec3 p;
in vec3 n;
in float tint;
out vec3 world;
out vec3 point;
flat out vec3 face;
flat out float tone;
void main(){
    point=p;
    world=pose*p*radius+centre;
    face=pose*n;
    tone=tint;
    gl_Position=view*vec4(world,1.);
}
