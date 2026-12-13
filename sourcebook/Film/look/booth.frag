#version 430
#include "common.glsl"
uniform sampler2D take;
void main(){
    vec2 s=screen();
    vec3 c=texture(take,uv).rgb;
    float k=s.x-.35*s.y+.31-.91*u;
    c=mix(c,vec3(1.),.12*soft(abs(k)-.063,.003)+.099*soft(abs(k+.09)-.013,.002)+.5*line(k+.109,.001));
    float x=s.x-.053*u;
    float y=s.y+.019*(s.x-.5);
    float strip=soft(.917-y,.002);
    float axle=fract(x*31.);
    float lane=floor(x*31.);
    float level=.06*(.46+.54*cos(lane*3.77))+.08*kick*hash(vec2(lane,11.));
    float v=.075*soft(.27-abs(axle-.5),.01);
    v+=.72*line(y-.925,.00081);
    v+=.94*step(.15,axle)*step(axle,.85)*step(.5,fract(y*130.))*step(.954+level*.53,y);
    v+=.69*step(.24,axle)*step(axle,.76)*step(.939,y)*step(y,.951);
    c=mix(c,mono(v),strip);
    c=mix(c,mono(1.),.86*(1.-abs(2.*u-1.))*line(y-.91,.0011));
    frag=vec4(c,1.);
}
