#version 430
#include "common.glsl"
uniform sampler2D garden,man;
uniform vec4 seed;
uniform int style;
uniform float drift0,delay;
float leaf(vec2 q,float size,float theta,float curl){
    vec2 v=(turn(theta)*q)/max(size,.00001);
    v.y/=max(.09,abs(curl));
    float r=abs(v.x);
    float a=px.y/max(size,.00001)*.73;
    v.y+=.142*(v.x*v.x-.13);
    float shape=soft(r-1.,a)*soft(abs(v.y)-.47*(1.-r*r),a);
    float rib=soft(abs(v.y)-.013,a*.66)*step(r,.84);
    float stem=soft(segment(v,vec2(-.95,0.),vec2(-1.49,.207))-.027,a);
    return sat(shape-.79*rib+stem);
}
void main(){
    vec2 s=screen();
    vec2 p=(s-.5)*asp;
    vec2 q=(s-seed.xy)*asp;
    float leaf0=leaf(q,seed.z,seed.w,.58+.36*cos(t*3.2));
    vec3 c=texture(garden,uv).rgb;
    if(style==0){
        float a=ink(texture(man,uv));
        float pulse=ramp(.11,.82,u);
        float r=.372+.77*pulse;
        float shadow=1.-c.r;
        // Reveal the trees in the outline of the man first; the round light becomes the clearing.
        float noise0=fb((p+vec2(-.08,.11))*5.3+.132*u);
        float clock=ramp(.28,.792,u);
        float slant=abs(p.x+.23*p.y);
        float shape=length(p);
        float black=soft(shape-r,px.y)* (1.-a);
        float rim=abs(shape-r);
        float inside=soft(p.y+.52+noise0*.175-.036-1.18*clock,.005);
        float shoot=soft(1.14-shape-.37*noise0-1.15*ramp(.218,.779,u),.003);
        float split=soft(1.-slant-1.32*clock-.27*noise0-.21*shadow,.003);
        float open=max(a*inside,max(shoot*shadow,split));
        float val=mix(black,c.r,sat(open));
        val=mix(val,c.r,ramp(.728,.814,u));
        val=mix(val,1.-val,snow(s,u,.26,1.)*(1.-ramp(.13,.47,u))*.77);
        if(u<.625){
            float fl=flake(q,max(.001,seed.z*.33),seed.w+.91);
            leaf0=mix(fl,leaf0,ramp(.079,.227,u));
        }
        val=mix(val,1.-val,leaf0*ramp(.017,.16,u)*ramp(.71,.57,u));
        c=mono(val);
    }
    if(style!=0||u>.58){
        float g=(style==0)?ramp(.58,.992,u):1.;
        // Close leaves pass the lens. Their velocity is independent of the distant branches.
        for(int j=0;j<7;j++){
            float k=float(j);
            float o=hash(vec2(6.9,k)),z=.6+hash(vec2(14.2,k));
            float sec=fract((t-401.7)*.125*z+o*3.77);
            vec2 xy=vec2(fract(o+.092*sin(7.47*t*.25+2.*k)+sec*.246),sec*1.35-.14);
            float h=leaf((s-xy)*asp,(.014+.015*o)*drift0,2.5*sec+cos(.83*t+11.51*k),sin(k*3.8+t*2.18));
            c=mix(c,mono(step(luma(c),.5)),sat(.95*h*g)*mix(.076,1.,smoothstep(.1,.43,luma(c))));
        }
        if(style==1)c=mix(c,1.-c,leaf0*delay);
    }
    frag=vec4(c,1.);
}
