#version 430
uniform mat4 mvp;
uniform mat4 special[5];
uniform float keys[88];
uniform vec3 hinge[88];
uniform int iskeys;
uniform float pedal;
uniform int hide;
in vec3 pos;
in vec2 tag;
in vec2 uv;
flat out vec2 code;
out vec2 st;
void main(){
    int n=int(tag.y);vec4 p=vec4(pos,1.);
    if(n<16 && ((hide>>n)&1)!=0){gl_Position=vec4(0.,0.,2.,1.);return;}
    if(iskeys!=0){
        p.yz+=pedal*uv;
        if(n>=21){int i=n-21;
            float a=keys[i];vec2 y=p.yz-hinge[i].yz;
            p.yz=mat2(cos(a),sin(a),-sin(a),cos(a))*y+hinge[i].yz;
        }else if(n<=4)p=special[n]*p;
    }
    gl_Position=mvp*p;
    code=tag;st=uv;
}
