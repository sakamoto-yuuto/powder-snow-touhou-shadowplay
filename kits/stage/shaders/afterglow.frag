#version 430
// Light diffracted at a single crystal. Tap the real foreground and depth.
layout(location=0)out vec4 ghost;
uniform vec2 screen;
uniform sampler2D plate;
uniform sampler2D info;
uniform float focus;
uniform vec3 origin;
uniform float radius;
uniform float cm;
uniform float intensity;
uniform float clock;
uniform float melt;
uniform float tint;
uniform float aperture;
float gaussian(float x){return exp(-x*x);}
float hash(float n){return fract(sin(n*13.54+.75)*673.42);}
vec2 rotate(vec2 p,float a){return p.x*vec2(cos(a),sin(a))+p.y*vec2(-sin(a),cos(a));}
float crosslight(vec2 q,float f,float w){
    vec2 p=abs(q);
    float a=gaussian(p.x/(.011+w))*gaussian(p.y/f);
    float b=gaussian(p.y/(.013+w))*gaussian(p.x/(1.34*f));
    return min(1.,a+b);
}
void main(){
    vec2 uv=gl_FragCoord.xy/screen;
    vec2 at=(uv-origin.xy)*vec2(screen.x/screen.y,1.)*cm;
    float r=length(at);
    if(r>8.2)discard;
    vec4 geo=texture(info,uv);
    float front=focus-geo.w;
    float occ=texture(plate,uv).a;
    float visible=1.-occ*smoothstep(.22,.8,origin.z-front);
    if(geo.z>17.8)visible=1.;
    vec3 ice=mix(vec3(.331,.792,1.13),vec3(1.,.738,.43),tint);
    float k=radius*(.082+.438*intensity);
    vec3 emission=ice*k*(.344*gaussian(r/.83)+.237*gaussian(r/1.94)+.052*gaussian(r/4.07));
    float soft=1./screen.y*cm*.535;
    float glint=crosslight(rotate(at,.315+.27*sin(clock*2.)),.446+1.47*intensity,soft);
    float opal=crosslight(rotate(at,1.127),.441+.878*intensity,soft*.865);
    emission+=mix(ice,vec3(1.),.38)*(k*(glint*1.77+opal*.424+1.415*gaussian(r/.125)));
    float diff=abs(front-origin.z);
    float reflected=occ*gaussian(diff/3.1)*gaussian(r/1.48);
    emission+=ice*reflected*k*.212;
    float part=sin(3.14159265*melt);
    if(part>.02&&r<7.7){
        float f=0.;
        for(int j=0;j<25;j++){
            float id=float(j)+7.;
            float at0=clamp((melt-hash(id)*.26)*1.37,0.,1.);
            float theta=id*2.4145+clock*.22+at0*hash(id+413.)*.97;
            float shift=.1+at0*(.31+3.34*hash(id+78.));
            vec2 pos=vec2(cos(theta),sin(theta)*.529)*shift;
            pos.y+=at0*at0*(.63+3.62*hash(id+19.));
            vec2 v=at-pos;
            float dotSize=.021+.034*hash(id+89.)+soft;
            float lum=gaussian(length(v)/dotSize);
            if(j%4==1)lum+=.387*crosslight(v,.183,soft*.94);
            f+=lum*4.*at0*(1.-at0);
        }
        emission+=mix(ice,vec3(1.),.671)*f*part*.881;
    }
    ghost=vec4(visible*emission*aperture,0.);
}
