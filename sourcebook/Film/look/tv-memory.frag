#version 430
#include "common.glsl"
uniform sampler2D subject,printFace;
uniform vec2 gaze;
float linen(vec2 p) {
    return .41*sin(37.*p.x+7.*p.y+.64*sin(27.*p.x-3.*p.y))+.34*cos(94.*p.x+13.*p.y)+.25*sin(141.*p.x+29.*p.y);
}
float rimAt(vec2 d){
    return texture(subject,uv+d).a;
}
void main(){
    vec2 s=screen();
    vec2 v=(s-gaze)*asp;
    vec4 raw=texture(subject,uv);
    float q=raw.r/max(raw.a,.003);
    float painted=texture(printFace,uv).r;
    float mask=raw.a;
    float s1=ramp(394.52,396.42,t),s2=ramp(397.35,399.62,t),s3=ramp(398.98,402.14,t);
    float reach=ramp(394.491,397.493,t);
    float sheet=ramp(397.51,401.72,t);
    float reveal=ramp(393.913,394.37,t);
    vec2 d=px*1.23;
    float inside=min(min(rimAt(vec2(d.x,0.)),rimAt(vec2(-d.x,0.))),min(rimAt(vec2(0,d.y)),rimAt(vec2(0,-d.y))));
    float ext=max(max(rimAt(vec2(d.x,0.)),rimAt(vec2(-d.x,0.))),max(rimAt(vec2(0,d.y)),rimAt(vec2(0,-d.y))));
    float contour=sat(ext-inside);
    float paper=fb(45.*s+vec2(.002*t,0.));
    float grain=hash(gl_FragCoord.xy)-.5;
    vec2 origin=vec2(-.084+.073*s1,-.107+.063*s1);
    vec2 ray=(s-origin)*asp;
    float a=atan(ray.y,ray.x);
    float angle=.0;
    float streak=.0;
    for(int i=0;i<11;++i){
        float fi=float(i);
        float h=hash(vec2(fi,5.3));
        float c=.272+.049*fi-.24*reach+.097*(h-.5);
        float w=.003+.015*h*h;
        float u=sin(fi*1.58+t*1.49);
        streak+=bell(0.,w,a-c-.007*u)*(.55+.33*h)+.155*bell(0.,w*4.3,a-c);
    }
    float shaft=ramp(.09,.33,a)*ramp(.87,.57,a)*exp(-length(ray)*.87);
    float flash=s1*(1.-ramp(397.13,400.41,t));
    float pencil=(v.x+.417*v.y)+1.86-3.493*sheet;
    float edge=soft(pencil,.19);
    float upper=s.x+.078*s.y;
    float side=soft(upper-.261-s2*.186,.0012);
    float drape=(.087+.065*linen(s))*side+line(upper-.262-s2*.186,.00187)*.72;
    float panel=soft(abs(s.x-.5)-.384,.001);
    float window=.061+.33*s1+.41*s2+.096*noise(s*4.);
    float bg=mix(drape,.024+window*panel,1.-side);
    bg=mix(bg,1.,ramp(396.71,400.55,t));
    bg+=.73*flash*shaft;
    bg+=.64*flash*streak*shaft;
    float h=clamp(painted-(1.-mask),0.,1.);
    float hatch=soft(fract(6.3*gl_FragCoord.x*.061+s.y*153.+.31*paper)-.135,.1);
    float fill=.012+.021*paper+.028*s1;
    float darkink=max(q*.883,h*.71);
    float silhouette=mix(fill,.74+.23*reveal,darkink);
    silhouette=mix(silhouette,1.-darkink*.963,edge);
    silhouette+=shaft*(.071+.314*streak)*flash;
    silhouette-=hatch*.117*(1.-s3)*edge;
    float value=mix(bg,silhouette,mask);
    value=mix(value,mix(.803,.036,sheet),contour*(.86-.24*s2));
    float over=(1.-ramp(397.7,401.82,t))*flash;
    value+=sat((.143*streak+.05)*over*pow(max(0.,1.7-length(ray)),1.18));
    value+=grain*.039+.028*(paper-.5);
    value=mix(value,1.,.119*s3);
    value=mix(value,1.,ramp(402.18,404.59,t));
    frag=vec4(mono(sat(value)),1.);
}
