#version 430
#include "common.glsl"
uniform sampler2D film;
uniform vec4 prop,mist,lamp,frame;
uniform float sw,wind,velocity,reverse,shimmer,mute,powder,frost,fade,vignette;
uniform int style;
const vec3 pearl=vec3(1.,.86,.61);
vec3 shine(vec2 q,float mag){
    float r=length(q);
    float d=mag*sat(.86*flash(q,.153)+.26*flash(turn(.785)*q,.08)+.31*exp(-r*19.)+.43*exp(-abs(q.y)*260.-abs(q.x)*6.));
    return d*pearl;
}
void main(){
    vec2 s=screen();
    vec2 q=(s-prop.xy)*asp;
    vec2 v=(s-lamp.xy)*asp;
    vec2 tex=uv;
    if(style==9)tex.y+=.0018*frame.x*sin(105.*s.y+phase*.6);
    vec3 c=texture(film,tex).rgb;
    float m=luma(c);
    if(sw>.0001){
        float v=snow(s,u,wind,velocity);
        float fl=sat(v*sw)*sat(1.-.84*mute*(1.-abs(m-.5)*2.));
        c=mix(c,vec3(step(m,.5)),fl);
    }
    if(powder>0.){
        vec2 p=(s-.5)*asp;
        vec2 e=turn(.28*powder*u)*p;
        float amp=length(p);
        float k=atan(e.y,e.x);
        float d=sin(k*70.1+3.*t);
        float k0=abs(fract(amp*5.1-phase*.052+hash(floor(vec2(k*75.,7.61))))-.5);
        float st=bell(.0,.074,k0)*bell(.0,.59,d)*smoothstep(.14,.54,amp);
        c=mix(c,1.-c,sat(powder*.79*st));
    }
    if(mist.z>0.){
        vec2 a=(s-mist.xy)*asp;
        float r=length(a);
        float pulse=soft(abs(r-mist.z)-.0012,px.y);
        c=mix(c,1.-c,sat(mist.w*pulse));
    }
    if(frost>0.){
        float gl=fb(s*vec2(44.,22.)+vec2(12,.024*t));
        float crust=pow(sat((abs(s.x-.5)*1.4+abs(s.y-.5)*.74)-.22),1.71);
        c=mix(c,vec3(.97),sat((.3+gl)*crust*frost));
    }
    if(style==1){
        vec2 p=turn(prop.w)*q;
        float fl=flake(p,prop.z,0.);
        float inner=flake(p,prop.z*.505,PI/6.);
        vec3 snowInk=(m>.5)?vec3(.014,.045,.071):vec3(1.);
        c=mix(c,snowInk,sat(fl+.78*inner));
        c+=.59*shine(q,.81*frame.x);
    }
    if(style==2){
        float a=bell(0.,max(px.y,prop.z),q.y);
        float b=exp(-4.5*abs(q.x));
        c+=vec3(sat(a*b*prop.w)+flash(q,.135)*frame.x);
    }
    if(style==3){
        // One light expands into a fan of splinters on the first sound of her voice.
        float r=length(q),a=atan(q.y,q.x);
        float i=floor(a*12.);
        float x=fract(a*12.);
        float speed=.62+hash(vec2(i,6.07))*.63;
        float k=r-prop.z*speed;
        float sp=soft(abs(x-.5)-.23*sat(1.-abs(k)*12.),px.y*5.)*bell(.02,.126,k);
        float f=fan(q,47.,.04,.211)*ramp(prop.z+.15,prop.z,r)*ramp(.108,.256,r);
        float a0=bell(.0,.003,r-prop.z*.71);
        c=mix(c,1.-c,sat((f+sp+a0)*prop.w*ramp(.08,.129,r)));
    }
    if(style==4){
        // A sliver of glass. The highlights move while the hands stay on either side.
        float e=q.x+q.y*frame.x;
        float strips=line(e,.0011)+.72*line(e-.011,.0007);
        float e2=e+.84-.93*u;
        float gl=bell(.01,.10,e2)+bell(.01,.013,e2-.102);
        c=mix(c,1.-c,sat(strips*frame.y+.087*gl));
        c+=shine(q,prop.w)*.9;
    }
    if(style==5){
        float ratio=1.+1.21*frame.x;
        float r=length(q*vec2(1.,1./ratio));
        float cut=soft(r-prop.z,px.y);
        float d=line(r-prop.z*.76,.00085);
        c=mix(c,1.-c,cut);
        c=mix(c,vec3(1.),.6*d);
    }
    if(style==6){
        float r=length(q*vec2(.93,1.));
        float x=r-prop.z;
        float beam=bell(.0,.0015,x)*.72+bell(.0,.015,x)*.23;
        c+=mono(beam*prop.w);
        c=mix(c,vec3(0.),smoothstep(.0,.016,x));
    }
    if(style==7){
        vec2 h=turn(frame.x)*q;
        float r=length(h);
        float angle=atan(h.y,h.x);
        float k=prop.z*mix(.76,1.,.5+.5*cos(angle*10.+.6*phase));
        float v=bell(.0,.002,r-k);
        c=mix(c,1.-c,v*prop.w);
    }
    if(style==8){
        // Snow kicked from the pavement at contact, each grain follows a ballistic arc.
        float dust=0.;
        if(abs(q.x)<.84&&abs(q.y)<.61){
            float k=prop.z;
            for(int j=0;j<51;j++){
                float a=hash(vec2(float(j),12.)),b=hash(vec2(float(j),81.4));
                vec2 w=vec2((a-.42)*.3,k*k*1.4)+vec2((a-.5)*1.85,-b*1.25)*k;
                dust+=soft(length(q-w)-(.0015+.005*abs(a-b)),px.y);
            }
        }
        c=mix(c,1.-c,sat(dust*prop.w));
    }
    if(style==9){
        vec2 r=q;
        float g=bell(.0001,.0014,r.y);
        c+=.4*g*exp(-4.6*abs(r.x));
    }
    if(style==10){
        // The last pin of light falls back into the CRT scan line.
        c*=soft(abs(q.y)-prop.z,px.y);
        c+=mono(line(q.y,.0007)*prop.w*exp(-abs(q.x)*4.7)+flash(q,.12)*frame.x);
    }
    if(lamp.z>0.){
        vec3 fl=shine(v,lamp.z);
        vec3 alt=mix(c,vec3(1.)-c,sat(fl.x));
        c=mix(c+fl,alt,lamp.w);
    }
    if(shimmer>.0){
        float r=length(q)*4.;
        c+=.34*shimmer*exp(-r*1.7)*pearl;
        c+=shimmer*vec3(flash(q,.084));
    }
    if(vignette>0.)c=mix(c,vec3(0.),vignette*smoothstep(.41,1.09,length((s-.5)*asp)));
    c=mix(c,1.-c,reverse);
    frag=vec4(mix(c,mono(step(0.,fade)),abs(fade)),1.);
}
