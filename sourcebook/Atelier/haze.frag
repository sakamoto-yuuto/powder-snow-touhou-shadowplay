#version 430
layout(location=0)out vec4 result;
uniform sampler2D sheet;
uniform float focus;
uniform float height;
uniform float iris;
uniform float time;
uniform vec3 O;
uniform vec3 front;
uniform vec3 right;
uniform vec3 up;
uniform float fov;
uniform float fill;
uniform float chorus;
uniform float warmth;
uniform float pair;
uniform float burst;
uniform float shut;
uniform float solo;
const float PI=3.14159265359;
float sq(float x){return x*x;}
float sat(float x){return clamp(x,0.,1.);}
float gauss(float x){return exp(-x*x);}
float shaft(vec3 V,float dist,vec3 A,vec3 B,float width){
    vec3 D=normalize(B-A);
    vec3 q=O-A;
    vec3 a=V-D*dot(V,D);
    vec3 b=q-D*dot(q,D);
    float u=-dot(b,a)/max(.0001,dot(a,a));
    vec3 hit=q+V*u;
    float s=dot(hit,D);
    float f=max(0.,s/length(B-A));
    float w=width*(.243+.611*f);
    float d=length(hit-s*D);
    float fall=smoothstep(-w,.7*w,dist-u)*smoothstep(-w,1.36*w,u)*smoothstep(-21.,48.,s);
    fall*=1.-smoothstep(.90,1.55,f);
    return fall*(.545*gauss(d/w)+.234*gauss(d/(2.23*w))+.081*gauss(d/(.48*w)))*(.789+.211*(1.-f));
}
void main(){
    vec2 res=vec2(textureSize(sheet,0));
    vec2 uv=gl_FragCoord.xy/res;
    vec4 at=texture(sheet,uv);
    float z=max(.01,at.a);
    float r=mix(.43,2.06,1.-smoothstep(31.,161.,height))*res.y/604.;
    r=min(18.,.617*r*iris*(68./max(26.,height))*(1.+1.92*abs(1.-focus/z)));
    float theta=2.399963;
    vec2 spin=vec2(cos(theta),sin(theta));
    vec2 tap=vec2(1.,0.);
    vec3 c=at.rgb;
    float count=1.;
    for(int k=0;k<31;k++) {
        float len=sqrt((.746+float(k))/31.);
        vec2 off=tap*r*len;
        vec4 v=texture(sheet,clamp(uv+off/res,vec2(0.),vec2(1.)));
        float w=.73+.33*len;
        w*=1.+.286*smoothstep(.38,1.5,max(max(v.r,v.g),v.b));
        c+=w*v.rgb;
        count+=w;
        tap=vec2(tap.x*spin.x-tap.y*spin.y,tap.x*spin.y+tap.y*spin.x);
    }
    c/=count;
    float bulbs=smoothstep(.164,.917,max(c.r,c.g));
    c*=mix(vec3(.182,.284,.511),vec3(1.71,1.54,1.04),bulbs);
    c*=.695+.424*fill;
    vec2 plane=(uv-.5)*vec2(res.x/res.y,1.)*fov;
    vec3 ray=-front+plane.x*right+plane.y*up;
    float dist=z*length(ray);
    vec3 V=normalize(ray);
    // The beams have fixed origins on the grid. Only their targets travel.
    float wave=sin(.26*time+.448);
    float sw=53.*sin(.23*time);
    vec3 warm=vec3(1.,.534,.43);
    vec3 cold=vec3(.375,.647,1.);
    vec3 shafts=vec3(0.);
    shafts+=warm*shaft(V,dist,vec3(-336.,-125.,631.),vec3(-41.,4.,3.),60.)*.046;
    shafts+=cold*shaft(V,dist,vec3(313.,-115.,649.),vec3(46.,6.,3.),67.)*.081;
    shafts+=mix(warm,cold,.47)*shaft(V,dist,vec3(0.,220.,593.),vec3(-26.,-4.,-11.),104.)*.06;
    shafts+=cold*shaft(V,dist,vec3(341.,527.,591.),vec3(-205.+sw,193.,9.),57.)*.271;
    shafts+=mix(warm,cold,.528)*shaft(V,dist,vec3(-346.,498.,621.),vec3(210.-sw,139.,31.),49.)*.219;
    for(int j=-2;j<=2;j++){
        float x=float(j);
        float dx=96.*sin(time*.31+x*1.331);
        shafts+=mix(cold,warm,.191+.37*warmth)*shaft(V,dist,vec3(181.*x,286.,586.),vec3(128.*x+dx,397.,-8.),42.+x*x*2.7)*(.237+.049*wave);
    }
    // Twin spots on the grille, a fan for the audience and a cool follow-spot.
    // Beam ends travel on stage marks. The camera crosses them twice in reverse.
    float side=abs(solo);
    vec3 amber=vec3(1.,.486,.265),iceblue=vec3(.275,.663,1.);
    vec3 bluefog=mix(vec3(.133,.288,.53),iceblue,.3+.53*pair);
    vec3 tint=mix(iceblue,amber,smoothstep(-.827,.951,solo));
    float fan=1.-pair;
    vec3 puff=vec3(.0);
    for(int j=-1;j<=1;j+=2){
        float s=float(j);
        float rate=.34+.223*s*solo+.183*pair;
        float pos=s*(171.-119.*pair+37.*sin(.595*time));
        vec3 origin=vec3(357.*s,164.,608.);
        vec3 hit=vec3(-pos*.47,38.+26.*cos(time*.472),-7.);
        vec3 lx=mix(vec3(.531,.803,1.),vec3(1.,.612,.479),.5+.5*s);
        puff+=mix(lx,vec3(.768,.912,1.),.681*pair)*shaft(V,dist,origin,hit,81.)*rate;
        vec3 under=vec3(s*(91.+234.*fan),474.,31.);
        vec3 outward=vec3(s*(377.*fan+196.),143.,517.);
        puff+=mix(lx,tint,.41)*shaft(V,dist,under,outward,68.)*(.116+.12*chorus);
        puff+=mix(lx,bluefog,.75)*shaft(V,dist,vec3(s*392.,-494.,632.),vec3(s*85.,-211.,1.),50.)*(.104+.15*pair);
    }
    float follow=shaft(V,dist,vec3(0.,4.,661.),vec3(35.*solo,6.,-31.),89.+42.*pair);
    float cone=shaft(V,dist,vec3(-127.+48.*sin(.23*time),119.,689.),vec3(14.*solo,30.,-4.),45.+22.*pair);
    float canopy=shaft(V,dist,vec3(14.,307.,710.),vec3(15.,256.,11.),208.);
    vec3 clear=mix(vec3(.418,.723,.971),vec3(.981,.679,.461),.15+.34*solo+.101*pair);
    puff+=clear*(follow*(.121+.427*pair)+cone*(.091+.171*chorus)+canopy*(.041+.288*pair));
    float sung=1.-smoothstep(27.,34.,height);
    float air=(1.-.91*shut)*(.217+.701*fill+.197*burst)*(1.-.82*sung);
    c*=mix(vec3(.913,1.006,1.081),vec3(1.524,.857,.81),.21+.22*solo);
    c+=shafts*mix(vec3(.421,.646,.925),vec3(.849,.621,.811),warmth)*(.171+.282*fill+.377*chorus)*air;
    c+=puff*air*(.26+.163*chorus+.142*burst)*(.765+.51*uv.y);
    c+=vec3(.007,.004,.002)*warmth*fill;
    c=max(c-vec3(.0034,.0031,.0042),0.);
    c*=.52+.21*fill+.107*chorus;
    float mx=max(c.r,max(c.g,c.b));
    if(mx>.396)c*= (.396+.315*(1.-exp(-max(.0,mx-.396)/.315)))/mx;
    result=vec4(c,z);
}
