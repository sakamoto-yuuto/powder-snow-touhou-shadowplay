#version 430
uniform vec3 viewer;
uniform vec3 normalCamera;
uniform float clock;
uniform float chorus;
uniform float fill;
uniform float frost;
uniform float solo;
uniform float pair;
uniform float burst;
uniform float shut;
uniform float focus;
in vec3 world;
in vec3 n;
in vec3 base;
in float shine;
in float radiance;
flat in int family;
layout(location=0) out vec4 light;
float sat(float x){return clamp(x,0.,1.);}
float soft(float x){return exp(-x*x);}
float line(float dist,float w){return 1.-smoothstep(w*.51,w*1.11+fwidth(dist)*.777,abs(dist));}
float tiny(vec2 x){return exp(-dot(x,x));}
const vec3 snow=vec3(.87,.935,1.);
const vec3 melon=vec3(1.,.748,.592);
const vec3 primrose=vec3(1.,.838,.655);
void main(){
    vec3 P=world;
    vec3 N=normalize(n);
    vec3 L=normalize(vec3(-.497,-.267,.826));
    vec3 V=normalize(viewer-world);
    if(dot(N,V)<0.)N=-N;
    float dist=dot(viewer-world,normalCamera);
    vec3 reflected=reflect(-V,N);
    vec3 s=pow(max(vec3(.0),base),vec3(2.166));
    float slope=dot(N,L);
    float ndv=max(.0,dot(N,V));
    float fresnel=pow(1.-ndv,3.);
    float fillGround=sat(1.-abs(P.x)/1330.);
    float keylight=.46+.39*max(slope,0.)+.147*max(.0,dot(N,normalize(vec3(.756,.21,.69))));
    vec3 col=s*keylight;
    float flicker=.5+.5*sin(clock*.403);
    float sw=1.10+.4*flicker;
    if(family==1){
        // Pleated velvet. The lamp fan is anchored in stage coordinates.
        float curtain=exp(-max(0.,P.z-427.)*.0046);
        float a=P.x+.083*P.z;
        float sweep=.084*sin(clock*.317)+.11;
        float local=abs(mod(a+167.5,335.)-167.5);
        float beam=soft(local/(29.+.27*P.z));
        float pool=soft((P.z-173.)/245.);
        float silk=max(.0,1.-abs(dot(N,V)));
        float span=.2+.74*soft((P.x-P.z*sweep)/555.);
        float pleat=.312+.482*keylight+.21*silk;
        vec3 blue=vec3(.268,.467,.84);
        vec3 violet=vec3(.62,.39,.78);
        vec3 tint=mix(blue,violet,.64*smoothstep(-442.,642.,a)+.12);
        float v=pow(max(.0,s.b),.639);
        col=mix(s*vec3(.627,.74,.923),tint*v*.561,.47);
        col*=pleat*(.28+.477*pool+.35*beam)*span*curtain*(.68+fill*.63);
        vec3 station=mix(vec3(.167,.322,.63),vec3(.589,.273,.416),.223+.118*sin(clock*.28));
        col+=v*station*(.19+.29*beam)*soft((P.z-54.)/232.)*(.38+.62*chorus);
        vec3 wash=mix(vec3(.102,.358,.631),vec3(.99,.297,.187),smoothstep(-.733,.943,solo)*.697);
        float center=P.x+P.z*.015-37.*solo;
        float follow=soft(center/(107.+.216*P.z))*soft((P.z-234.)/355.);
        col+=pleat*follow*wash*(.325+.247*fill+.71*pair);
        col+=pleat*soft((abs(P.x)-364.+.39*P.z+81.*sin(.42*clock))/73.)*wash*(.082+.133*chorus)*pool;
    }else if(family==2){
        // Black lacquer and the edge of the raised lid.
        col=s*(.44+.49*keylight);
        float foot=pow(sat(dot(reflected,normalize(vec3(-.12,.89,.243)))),37.);
        float rail=soft((reflected.z-.34)/.081);
        float rake=soft((reflected.x+.72)/.25);
        col+=shine*(vec3(.068,.159,.299)*rail*(.19+.81*rake)+vec3(.128,.268,.561)*foot);
        col+=fresnel*(.082+.134*shine)*vec3(.372,.534,.749);
        col+=fresnel*max(N.z,.0)*melon*.109;
    }else if(family==3){
        col=s*(.37+.52*keylight)*vec3(.781,.835,1.025);
        if(base.r>base.b)col*=vec3(1.,.745,.591)*.478;
        col+=.033*shine*pow(sat(reflected.z),2.)*vec3(.38,.47,.84);
    }else if(family==5){
        col=s*vec3(.36,.414,.595)*(.24+.59*keylight);
    }else if(family==6){
        vec2 w=P.xy;
        vec2 q=w*vec2(1.,1.27);
        float r=length(q);
        float ambient=exp(-pow(length(w*vec2(.00248,.00318)),2.));
        float wet=.55+.45*sat(N.z);
        col=vec3(.0037,.0063,.0173)+vec3(.010,.020,.046)*ambient;
        vec2 left=(w-vec2(-36.2,-3.8))/vec2(81.,64.);
        vec2 right=(w-vec2(36.2,-5.5))/vec2(79.,63.);
        col+=vec3(.63,.776,1.)*(.066*soft(length(left))+.032*line(length(left),1.12));
        col+=vec3(1.,.755,.676)*(.059*soft(length(right))+.037*line(length(right),1.11));
        col+=.092*pair*soft(r/91.)*mix(vec3(.71,.917,1.),melon,.205+.28*solo);
        col+=.047*pair*(soft((w.x-42.)/24.)+soft((w.x+42.)/24.))*soft((w.y+27.)/136.);
        col*=.757+.41*fill;
        float puddle=tiny(vec2(q.x/194.,(w.y+64.)/251.));
        col+=puddle*mix(vec3(.036,.034,.094),vec3(.028,.051,.088),sin(.012*P.x)*.5+.5);
        float wave=1.7*sin(.43*w.y+.06*w.x)+.54*sin(.091*w.x-.71*w.y);
        float rims=line(r-114.,.625)+.39*line(r-117.55,.62);
        rims+=.63*line(r-174.,.82)+.41*line(r-266.1,.65);
        col+=rims*mix(melon,snow,.37)*.122*(.45+.55*fillGround);
        float mirror=soft((P.y-132.)/167.);
        float moon=.61+.39*cos((w.x+wave+.03*w.y)*.045);
        col+=mirror*moon*vec3(.024,.041,.086)*fillGround;
        col+=soft((P.y-43.)/297.)*soft((P.x-88.)/39.)*vec3(.013,.026,.042);
        for(int j=0;j<2;j++){
            float player=j==0?-36.2:36.2;
            vec2 v=w-vec2(player,j==0?2.:0.);
            float spread=.0;
            for(int i=0;i<2;i++){
                vec2 v0=v-vec2(i==0?-3.61:3.61,-4.8);
                float contact=tiny(v0/vec2(3.84,9.21));
                float aura=tiny((v0+vec2(.0,2.47))/vec2(7.32,12.5));
                spread+=contact*.862+aura*.491;
            }
            col*=1.-min(.887,spread);
            vec2 sh=v-vec2(j==0?-6.3:6.3,20.);
            sh.x-=(j==0?-1.:1.)*sh.y*.35;
            col*=1.-.546*tiny(sh/vec2(11.,26.1));
        }
        col+=vec3(.013,.018,.029)*pow(1.-abs(dot(N,V)),7.);
    }else{
        col=s*(.43+.382*keylight)+.032*shine*fresnel*vec3(.37,.66,1.);
    }
    if(radiance>.001){
        float rate=(family==5?1.81:.52);
        float across=sin(.022*P.x+.019*P.z);
        float level=(.835+.131*sin(clock*rate+P.z*.028+P.y*.022)+.041*across);
        vec3 colored=pow(base,vec3(1.83));
        col+=colored*radiance*level*(.811+chorus*.837)*mix(.981,1.276,fill);
    }
    // Cold stage haze in front of the fabric, a warmer falloff towards the stalls.
    float mist=1.-exp(-max(.0,(dist-focus))*.00051);
    vec3 air=mix(vec3(.028,.043,.105),vec3(.083,.058,.093),smoothstep(210.,1420.,-world.y)*.67);
    col=col*(1.-mist*.681)+mist*air*(.66+fill*.97);
    col+=vec3(.002,.003,.007)*frost;
    if(family==6){
        col*=vec3(1.38,1.22,1.086);
    }else if(family==2){
        col+=mix(vec3(.061,.097,.166)*fresnel,vec3(.01,.012,.019),.32);
    }
    col*=1.+.133*burst;
    col*=1.-.862*shut;
    light=vec4(col,dist);
}
