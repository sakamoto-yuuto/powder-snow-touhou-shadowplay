#version 430
#include "common.glsl"
uniform sampler2D city, house, feed;
uniform mat3 panel;
uniform float paper,reversal,scale,pan,alpha,rot,curtain,gel,veil;
uniform vec2 focus;
uniform vec4 args,trim;
uniform int code;
float tube(vec2 st){
    vec2 e=abs(st-.5)*2.;
    vec2 xy=(st-.5)*vec2(1.20,1.)+.5;
    vec2 d=(xy-.5);
    vec4 tv=texture(feed,flip(xy+.12*d*d*d));
    float v=.07+.87*sat(tv.r+1.-tv.a);
    v*=1.-.09*smoothstep(.24,.92,dot(e,e));
    float core=1.-smoothstep(.89,.936,pow(e.x,5.)+pow(e.y,5.));
    return v*core;
}
float wall(vec2 d){
    vec2 q=d*vec2(3.,2.);
    vec2 s=fract(q);
    vec2 k=vec2(s.x*1.33,s.y);
    vec2 center=k-vec2(.573,.50);
    float frame=box(k-vec2(.664,.504),vec2(.625,.451))-.018;
    float glass=box(center,vec2(.477,.376))-.028;
    float v=.012+line(frame,.010)*.82+line(glass,.011)*.78;
    if(glass<0.) v+=tube(center/vec2(1.,.815)+.5);
    float handle=length(k-vec2(1.198,.239));
    v+=line(handle-.07,.009)+line(handle-.05,.005);
    v+=step(1.13,k.x)*step(k.x,1.27)*step(.37,k.y)*step(k.y,.71)*(.12+.47*step(.54,fract(k.y*19.)));
    v+=smoothstep(.015,0.021,.043-length(k-vec2(1.192,.818)));
    return sat(v);
}
float lamp(vec2 p,vec2 from,vec2 dest,float r){
    float v=(p.y-from.y)/(dest.y-from.y);
    vec2 q=mix(from,dest,v);
    float w=.0007+max(.0,v)*r;
    return soft(abs(p.x-q.x)-w,px.x*1.15)*ramp(1.04,.999,v)*step(0.,v);
}

void main(){
    vec2 s=screen();
    vec2 q=turn(rot)*(s-focus)*asp/scale;
    vec2 p=q/asp+focus;
    float v=paper, aa=px.y/scale;
    if(code==1){
        // Vector scenery from the art department, drawn top down.
        v=texture(city,s).r;
        if(args.x>0.){
            vec3 st=panel*vec3(s,1.);
            vec2 r=st.xy/st.z;
            if(r.x>0.&&r.x<1.&&r.y>0.&&r.y<1.)v=wall(r);
        }
        if(args.y!=0.){
            float a=(s.x-.4)*1.7+.21*(s.y-.5)+pan*.7;
            v=mix(v,1.,args.y*(.24*bell(.04,.068,a)+.15*bell(.005,.016,a-.08)));
        }
    }
    if(code==2){
        float r=length(q);
        float z=args.x;
        v=soft(r-z,aa);
        if(args.y>0.)v=max(v,args.y*line(r-z-.016,.0011));
        if(args.z>0.)v=max(v,args.z*line(r-z-.031,.0007));
        if(args.w>0.)v=max(v,args.w*flash(q+z*vec2(sin(phase*.07),cos(phase*.07)),.135));
    }
    if(code==3){
        // A vertical aperture. Sidelights are actually split, making a stair on the floor.
        float h=abs(q.x-args.w*q.y);
        float r=args.x+q.y*args.y;
        v=soft(h-r,aa);
        v+=args.z*(line(h-r-.022,.001)+.73*line(h-r-.031,.0016));
    }
    if(code==4){
        // A soundstage with a fan of sharply bounded shafts, their vanishing point below the floor.
        float y=focus.y;
        vec2 d=vec2(q.x,q.y-.07);
        float r=length(d),disk=soft(r-args.x,aa);
        float rays=fan(d,args.y,args.z,pan+sin(phase*.065)*.83);
        v=mix(rays,disk,max(disk,1.-step(.0001,args.y)));
        if(y>0.){
            v*=1.-step(.0,q.y);
            float floorV=1.-smoothstep(.0,.44,q.y);
            float shine=sat(.6+.5*sin(420.*q.y+4.*t+sin(30.*q.x)));
            v=mix(v,sat(.6*args.w*floorV*(.17+shine*.7)*rays+.13*gel*floorV),step(0.,q.y));
            v+=line(q.y,.0018);
        }
    }
    if(code==5){
        // A followspot, repeated in alternating rhythm when a duet enters.
        float y=focus.y,h=args.x;
        v=lamp(p,vec2(focus.x+args.y,-.1-pan),focus,h);
        if(args.w>0.)v=max(v,lamp(p,vec2(args.z-args.y,-.12-pan),vec2(args.z,y),args.w)*gel);
        vec2 f=vec2(q.x/(h*asp.x),q.y/max(.013,h*.23));
        float r=length(f);
        v=max(v,soft(r-1.,.026));
        v+=.65*line((r-1.09)*min(h,.12),.0013);
        if(args.w>0.)v=max(v,soft(length(vec2((p.x-args.z)/args.w,q.y/(args.w*.22)))-1.,.03)*gel);
        v+=.55*line(q.y,.0007);
    }
    if(code==6){
        float edge=length(q)-args.x;
        float y=s.y-.5;
        v=soft(edge,aa*1.4)*args.y;
        v+=line(edge-.014,.0013)*.87;
        v+=step(.5,args.z)*line(edge-.039,.001)*.69;
        v+=max(0.,args.w)*fan(q,21.,.14,phase*.04)*smoothstep(args.x,args.x+.16,length(q));
    }
    if(code==7){
        // Window grille, moving reflection and the blade of winter light.
        float y=q.y;
        float a=(q.x+.17*y+pan);
        float l=abs(fract(a*1.43)-.5);
        v=soft(.021-l,aa);
        v*=1.-soft(abs(y-.17)-.012,aa);
        if(args.x>0.)v=mix(v,1.,smoothstep(.24,.89,abs(q.x)));
        if(args.y>0.)v=mix(v,.98,args.y);
    }
    if(code==8){
        // Piano keys in perspective, infinite moving roadway.
        float w=.107*scale*(1.+.9*(s.y-.5));
        float x=(s.x-focus.x)/w+pan,y=s.y;
        float n=mod(floor(x),7.),f=fract(x);
        float outEdge=abs(q.x);
        float k=soft(abs(f-.5)-.31,aa/.12);
        if(n==2.||n==6.)k=0.;
        float z=.41+.18*cos(.86*floor(x)+pan)+.08*energy;
        v=1.-k*soft(y-z,aa);
        v*=1.-.8*line((fract(x+.5)-.5)*w,.0012)*step(.24,y);
        v=mix(1.,v,smoothstep(.09,.42,outEdge));
    }
    if(code==9){
        vec2 h=q;
        float l=abs(h.x-pan+h.y*args.x);
        v=soft(l-args.y,aa);
        v+=line(l-args.y-.014,.002);
        v+=line(l-args.y-.021,.0008);
        v+=line(l-args.y-.052,.0014);
    }
    if(code==10){
        // Winter street, an abstract continuation of the long axis of the keyboard.
        vec2 v0=vec2(focus.x,focus.y);
        float dist=length(q);
        float ripple=sin(66.*dist-t*5.+sin(atan(q.y,q.x)*10.));
        v=sat(soft(dist-args.x,aa)+.75*line(dist-args.x-.016,.001)+.81*line(dist-args.x-.056-args.y*ripple,.0012));
        v+=args.z*step(.125,dist)*step(dist,.85)*fan(q,56.,.04,pan);
    }
    if(code==11){
        float k=q.x+args.x*q.y-pan;
        v=soft(k,aa);
        v+=step(.0001,args.y)*line(k-args.y,.0017);
    }
    if(code==12){
        // Concentric tracks on the floor seen from the rigging.
        float rad=length(q);
        v=soft(rad-args.x,aa);
        v+=line(rad-args.x-.028,.001)+line(rad-args.x-.086,.001)+line(rad-args.x-.093,.002);
        v+=step(.5,args.z)*soft(abs(q.y+args.y*q.x)-args.w,aa);
    }
    if(code==13){
        // Motor-driven louvres rising in sections along the back wall.
        float base=focus.y;
        float i=floor(q.x*13.2+.5);
        float depth=abs(fract(q.x*13.2+.5)-.5);
        float amt=ramp(.0,.7,u+args.z-.046*abs(i));
        float start=(.32+.35*abs(q.x)+.16*cos(.52*i))*(.09+.91*amt);
        v=soft(q.y,aa)*soft(-q.y-start,aa)*soft(depth-.411,.015);
        v+=line(q.y,.001);
    }
    if(code==14){
        // Elliptic pool, used at the lip of the stage.
        float r=length(vec2(q.x,q.y*args.y));
        v=soft(r-args.x,aa*args.y);
        v+=args.z*line((r-args.x-.021)/args.y,.0012)+args.w*line((r-args.x-.072)/args.y,.0008);
    }
    if(code==15){
        vec2 h=s-.5+vec2(pan*.36,0.);
        float sd=box(h,vec2(.456,.424))-.007;
        float panels=fract(h.x*14.9+.14);
        v=mix(.16+.22*step(.04,panels),1.,soft(sd,aa));
        v+=.54*line(sd-.011,.0015);
        v-=.22*line(sd+.012,.0022);
        v-=.08*line(sd+.018,.0006);
        v-=.24*line(h.y+.378,.0018);
        v-=.12*line(h.y+.364,.0011);
        v-=.14*line(h.x-.008,.0018);
        v-=.11*line(h.x-.011,.00058);
    }
    v=sat(v);
    if(curtain>0.){
        float edge=abs(q.x)-(1.06-.74*curtain-.36*pow(max(0.,-q.y),1.45)*curtain);
        float c=soft(edge,aa);
        float silk=line(edge-.05,.002)+.81*line(edge-.075,.0013)+.36*line(edge-.24,.0013);
        v=mix(silk,v,c);
    }
    vec4 arch=texture(house,uv);
    if(arch.a>.0){
        float d=clamp(.22*gel,0.,1.);
        float lights=arch.r*(.8+min(1.,d+.15*energy));
        v=mix(v,sat(v*(1.-arch.a)+lights),alpha);
    }
    if(veil>0.)v=mix(v,paper,veil);
    if(trim.w>0.)v=mix(v,trim.z,trim.w*soft(s.x*trim.x+trim.y,aa*5.));
    frag=vec4(mono(mix(v,1.-v,reversal)),1.);
}
