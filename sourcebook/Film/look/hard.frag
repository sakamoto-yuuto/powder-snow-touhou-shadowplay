#version 430
uniform int treatment;
uniform sampler2D television;
uniform float inv;
uniform float tick;
flat in vec2 code;
in vec2 st;
out vec4 frag;
void main(){
    float x=code.x,t=0.;
    if(treatment==1 && code.y==1.){
        vec2 uv=st;
        uv.y=1.-uv.y;
        vec4 feed=texture(television,uv);
        x=mix(1.,feed.r,feed.a);
        x=mix(.09,.94,x)*(.96+.04*sin(st.y*551.+tick*15.));
    }
    if(treatment==2 && code.y==1.)t=.5;
    if(treatment==3 && code.y==1.)t=1.;
    frag=vec4(mix(x,1.-x,inv),(10.+min(code.y,7.))/32.,t,1.);
}
