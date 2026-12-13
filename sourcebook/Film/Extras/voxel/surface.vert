#version 430
in vec3 position, normal, bary, loops;
flat out vec3 group;
in float ao;
in vec3 tags;
in vec4 idx, weights;
uniform mat4 mvp;
uniform mat3 view;
uniform mat4 skin[58];
out vec3 n;
out float visibility;
flat out vec3 kind;
noperspective out vec3 boundary;
void main(){
    ivec4 i=ivec4(idx);
    mat4 m=skin[i.x]*weights.x+skin[i.y]*weights.y+skin[i.z]*weights.z+skin[i.w]*weights.w;
    gl_Position=mvp*m*vec4(position,1.);
    n=view*mat3(m)*normal;
    visibility=ao;
    boundary=bary;
    kind=tags;
    group=loops;
}
