#version 430
flat in vec2 code;
in vec3 local;
in float aspectSide;
out vec4 frag;
uniform vec3 mouth;
uniform float lip;
uniform float trim;
void main(){
    if(code.x<-.5)discard;
    float q=code.y==1.?1.:0.;
    if(code.y==2.) q=trim;
    if(code.y==3.) q=.95;
    if(code.x==13. && code.y==3.){
        float a=local.z+.117*local.x+.056*local.y;
        float b=local.z-.162*local.x+.145*local.y;
        float f=1.-smoothstep(.024,.101,abs(a-136.34));
        float g=(1.-smoothstep(.027,.132,abs(b-138.63)))*smoothstep(-3.,1.,local.x+local.y);
        q-=.71*f+.53*g;
    }
    if(code.x==1 && lip>0 && local.y < -5.45 && (mouth.x>.006 || mouth.z>.008)){
        float a=clamp(mouth.x,0.,1.);
        float oval=mouth.y;
        float smile=mouth.z;
        float away=smoothstep(.77,.98,aspectSide);
        float plane=lip>150.?9.49:(lip>143.2?8.41:8.22);
        float depth=(local.y+plane)/max(.08,(.651+.87*a-.32*oval+.42*smile));
        float direction=clamp(depth,0.,1.);
        float back=clamp(abs(local.x)/(1.67-.69*oval+.35*smile),0.,2.);
        float falloff=mix(back,direction,away);
        float ax=(.033+.644*a+.126*smile)*(1.-.108*oval);
        float aperture=(local.z-lip+.47*a-.006+smile*.062-(.136*a+.469*smile)*falloff);
        float taper=mix(1.-back*back,sqrt(max(0.,1.-direction*direction))*(1.-.56*direction),away);
        float d=abs(aperture)/ax-max(0.,taper);
        if(d<0. && max(direction,back*(1.-away))<1. && a>.021){
            if(away>.44)discard;
        }
    }
    // A single line of reflected light on the cheek. The eyelid closes only when the gesture is returned.
    if(code.x==1 && lip>140. && lip<150. && local.y<-.84 && mouth.z>.035){
        float s=mouth.z;
        float x=clamp((local.y+7.67)/3.43,0.,1.);
        float arc=sqrt(max(0.,4.*x*(1.-x)));
        float eye=local.z-lip-(5.28+.394*arc+.24*x+.37*s);
        float lid=(1.-smoothstep(.019,.081,abs(eye)-.073*arc))*smoothstep(.02,.16,x)*smoothstep(.0,.07,1.-x);
        float lash=1.-smoothstep(.01,.067,abs(eye+.104-.74*(x-.78)));
        lid=max(lid,lash*smoothstep(.794,.942,x)*smoothstep(.0,.025,1.-x));
        if(abs(local.x)>1.37)q=max(q,lid*s*.87);
        float u=clamp((local.y+8.32)/1.81,0.,1.);
        float gap=local.z-lip-(-.077+.38*u*u*s-.043*4.*u*(1.-u));
        float smile=(1.-smoothstep(.015,.071,abs(gap)-.044*4.*u*(1.-u)))*smoothstep(0.,.18,u)*smoothstep(0.,.19,1.-u);
        q=max(q,smile*s*.91*(1.-smoothstep(.028,.131,mouth.x)));
    }
    frag=vec4(q,code.x/32.,0.,1.);
}
