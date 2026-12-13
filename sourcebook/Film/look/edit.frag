#version 430
#include "common.glsl"
uniform sampler2D before,after,subject;
uniform float w,direction;
uniform int code;
uniform vec2 origin;
void main(){
    vec2 s=screen(),q=(s-origin)*asp;
    float cut=0.,band=0.,x=0.,r=length(q);
    float g=w*w*(3.-2.*w);
    float a=sin(w*PI);
    float y0=.002;
    float axis=mix(1.-s.x,s.x,direction);
    vec2 p=uv,z=uv;
    if(code==0){cut=g;}
    if(code==1){
        float f=axis-s.y*.64+.24;
        x=f+1.13-2.91*g;
        cut=soft(x,.002);
        band=.53*bell(.0,.12,x)+.16*bell(.0,.65,x);
        p+=(uv-.5)*(.031*a);
        z-=(uv-.5)*(.11*a);
    }
    if(code==2){
        x=axis-1.11*g+.069;
        cut=soft(x,.013);
        band=.69*bell(.003,.018,x-.046);
        p.x+=a*.088;z.x-=a*.139;
    }
    if(code==3){
        float k=axis+.27*q.y;
        float n=floor(k*11.);
        float v=fract(k*11.);
        x=v-ramp(n*.043-.10,.62+n*.035,g)*1.1+.05;
        cut=soft(x,.018);
        band=.59*bell(.0,.052,x);
        p.y+=.058*a*sin(n*2.);
        z.y-=.067*a*cos(n*1.79);
    }
    if(code==4){
        x=(1.-s.y)+q.x*(direction-.5)*.43+.23-1.5*g;
        cut=soft(x,.002);p.y-=.122*a;z.y+=.118*a;
        band=.68*bell(.0,.011,x-.026);
    }
    if(code==5){
        x=axis+.63*q.y-1.91*g+.45;
        float front=x+.05*sin(3.8*s.y);
        cut=soft(front,y0);
        band=line(front+.022,.0019)+.61*bell(.0,.024,front-.088);
        z+=(uv-.5)*.107*a;
    }
    if(code==6){
        x=2.*abs(s.x-.5)+.12*sin(.62+s.y*2.9)-1.36*g+.082;
        cut=soft(x,.006);
        band=.84*bell(.001,.008,x-.053);
        p.x+=sign(q.x)*.26*g;
    }
    if(code==7){
        x=.57*r+.4*fb(s*vec2(5,3))+.13*fb(s*vec2(47,28))-.07-1.23*g;
        cut=soft(x,.006);
        band=.78*bell(0.,.021,x);
    }
    if(code==8){
        x=axis+.15*q.y-1.49*g+.26;
        cut=soft(x,.002);
        float ratio=1.-.88*a;
        p.x=.5+(p.x-.5)/ratio;z.x=.5+(z.x-.5)/ratio;
        band=.7*bell(.01,.18,x);
    }
    if(code==9){
        float angle=atan(q.y,q.x);
        x=.71*r+.27*(hash(vec2(floor(angle*19.),5.1))-.5)+.21-1.46*g;
        cut=soft(x,.002);
        band=bell(.002,.021,x);
        p+=q*.064*a;z-=q*.072*a;
    }
    if(code==10){
        float angle=atan(q.y,q.x);
        x=.75*r+.17*cos(angle*6.)*r+.14*abs(sin(angle*3.))+.02-1.31*g;
        cut=soft(x,.003);
        band=.35*line(x-.034,.003)+.81*line(x+.01,.003);
        float h=flake(q,1.49*g+.01,1.2*g);
        band+=h*(1.-cut);
        p+=q*.035*a;z-=q*.073*a;
    }
    if(code==11){
        float x0=abs(axis-.67*g-.15+.27*q.y);
        x=x0-.87*g+.046;
        cut=soft(x,.001);
        p.x+=.036*a;z.x-=.04*a;
        band=line(x+.013,.002)+.38*bell(.001,.048,x);
    }
    if(code==12){
        x=1.84*g-.54-abs(q.x-.5*q.y);
        cut=1.-soft(x,.006);
        if(.5<g)cut=max(cut,smoothstep(.73,.99,g));
        band=.8*bell(.0,.013,x);
    }
    if(code==13){
        x=r-1.44*g+.018;
        cut=soft(x,.008);
        band=.7*bell(.001,.012,x-.031);
        p-=.20*a*q/asp;
    }
    if(code==14){
        // Piano key lengths carry the cadence through the shop window and back to the stage.
        float road=step(125.,t);
        vec2 h=turn(mix(-.55,.226,road))*(s-.5)*asp;
        float tx=h.x/(.154-.056*road);
        float key=floor(tx);
        float octave=mod(key+3.,7.);
        float ivory=fract(tx);
        float black=1.-max(1.-step(.01,abs(octave-2.)),1.-step(.01,abs(octave-6.)));
        float f=.5+h.y+(.17-.52*road)*h.x+.056*sin(key*1.08);
        float h0=1.1+f-3.22*g;
        float h1=h0-.405;
        float lp=(.246-abs(ivory-.85));
        float bkey=black*(1.-smoothstep(-.012,.012,-lp));
        float stem=mix(h0,h1,bkey);
        cut=soft(stem,.0031);
        float web=soft(abs(stem)-.058,.003);
        band=web*(.87-.24*bkey)+.87*line(stem-.083,.0014);
        band+=.72*line((ivory-.5)*.15,.0011)*bell(.0,.47,h0);
    }
    if(code==15){
        // Begin at the crystal on the hand, not at the centre of the frame.
        vec2 h=turn((t<200.?1.1:2.42)*t)*q;
        float f=mod(atan(h.y,h.x)+PI/6.,PI/3.)-PI/6.;
        vec2 v=r*vec2(cos(f),abs(sin(f)));
        float extent=1.783*g+.059;
        float trunk=segment(v,vec2(0.),vec2(extent,0.));
        float branch=segment(v,vec2(.434*extent,0.),vec2(.77,.308)*extent);
        float secondary=segment(v,vec2(.72*extent,0.),vec2(.926,.157)*extent);
        float stem=min(trunk,min(branch,secondary));
        float spread=.010+.108*g+.961*g*g;
        float dist=min(stem-spread,r+.021*cos(f*6.)*g-.92*g*g);
        cut=soft(dist,.0018);
        band=line(dist-.014,.0018)+.52*line(dist-.028,.0013)+.35*bell(0.,.02,dist);
        band+=.38*line(r-1.215*g,.0016)*smoothstep(.045,.23,g);
    }
    if(code==16){
        // The last ripple rises from the drop and contracts into the white opening between their lips.
        float g1=ramp(.0,1.,w);
        vec2 h=q*vec2(.65+.35*g1,1.-.48*g1);
        float x=length(h)-1.38*g1+.01;
        cut=soft(x,.002);
        band=.97*line(x-.018,.0024)+.72*line(x-.028,.0009)+.496*line(x+.04,.001);
        band+=.72*line(abs(q.x)-.028-.64*(1.-g),.0016)*cut;
    }
    if(code==17){
        // Hold out the actual foreground profile, then let the negative shapes in it answer.
        float m=texture(subject,uv).a;
        float inside=soft(1.-s.y+.098*q.x+.04-2.46*g,.01);
        float outside=soft(r-.02-max(0.,g-.34)*2.10,.004)*smoothstep(.265,.436,g);
        cut=mix(outside,max(outside,inside),m);
        float k=length(q)-max(.0,g-.34)*2.10;
        float edge=abs(m-texture(subject,uv+vec2(.006,.004)).a);
        band=sat(.72*edge*inside*(1.-outside)+line(k-.018,.0019)*smoothstep(.37,.5,g));
    }
    vec3 first=texture(before,p).rgb,second=texture(after,z).rgb;
    cut=mix(cut,0.,1.-smoothstep(0.,.114,w));
    cut=mix(cut,1.,smoothstep(.865,1.,w));
    vec3 c=mix(first,second,sat(cut));
    if(code==1)c=mix(c,vec3(1.),a*sat(band));
    else c=mix(c,1.-c,a*sat(band));
    frag=vec4(c,1.);
}
