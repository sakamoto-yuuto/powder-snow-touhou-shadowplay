in vec2 uv;
out vec4 frag;
uniform float t,u,energy,kick,phase;
uniform vec2 px;
const float PI=3.14159265359;
const float TAU=6.28318530718;
const vec2 asp=vec2(1.77777778,1.);
vec2 screen(){ return vec2(uv.x,1.-uv.y); }
vec2 flip(vec2 q){ return vec2(q.x,1.-q.y); }
float sat(float v){ return clamp(v,0.,1.); }
float ramp(float a,float b,float t){float u=sat((t-a)/(b-a));return u*u*(3.-2.*u);}
float bell(float a,float b,float v){return 1.-smoothstep(a,b,abs(v));}
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float noise(vec2 p){
    vec2 i=floor(p), f=fract(p);f*=f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
float fb(vec2 p){return .52*noise(p)+.25*noise(p*2.03)+.16*noise(p*4.07)+.07*noise(p*8.13);}
mat2 turn(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float segment(vec2 p,vec2 a,vec2 b){
    vec2 line=b-a;
    return length(p-a-line*clamp(dot(p-a,line)/max(.00000001,dot(line,line)),0.,1.));
}
float box(vec2 p,vec2 b){vec2 h=abs(p)-b;return length(max(h,0.))+min(max(h.x,h.y),0.);}
float soft(float x,float r){return 1.-smoothstep(-r,r,x);}
float line(float x, float r){return 1.-smoothstep(max(0.,r-.57*px.y),r+.57*px.y,abs(x));}
float flash(vec2 p,float r){
    float d=length(p);
    vec2 b=abs(p/r);
    return max(.33*exp(-d/r*6.),sat(1.18-pow(b.x,.51)-pow(b.y,.51)));
}
float flake(vec2 p,float r,float ang){
    p=turn(ang)*p/r;
    float theta=mod(atan(p.y,p.x)+PI/6.,PI/3.)-PI/6.;
    vec2 v=length(p)*vec2(cos(theta),abs(sin(theta)));
    float h=segment(v,vec2(.02,0.),vec2(1.,0.));
    h=min(h,segment(v,vec2(.475,.0),vec2(.705,.213)));
    h=min(h,segment(v,vec2(.706,.0),vec2(.879,.143)));
    h=min(h,segment(v,vec2(.325,0.),vec2(.207,.14)));
    return soft(h-.035,.69*px.y/r);
}
float drift(vec2 coord, float size, float radius, float speed, float wind, float stamp){
    vec2 pos=coord*asp*size;
    pos.y-=stamp*speed;
    pos.x+=wind*stamp*speed+.39*sin(.49*pos.y+.61*stamp+.44*pos.x);
    vec2 id=floor(pos),a=vec2(hash(id),hash(id+7.52)),g=fract(pos)-.11-a*.78;
    g.y*=.85;
    float h=hash(id+14.);
    float v=1.-smoothstep(.2*radius,radius+.76*px.y*size,length(g));
    return v*(.37+.63*h)*(.75+.25*sin(stamp*2.7+g.x*3.+id.x*id.y));
}
float snow(vec2 p,float u0,float w,float vel){
    p.x-=.27*u0;
    return sat(drift(p,19.,.028,1.14*vel,w,t)+drift(p,10.,.026,1.38*vel,w,t)+drift(p,4.4,.024,.95*vel,w,t)+.47*drift(p,1.9,.021,.74*vel,w,t));
}
vec3 mono(float z){return vec3(sat(z));}
float ink(vec4 x){return sat(x.a-x.r);}
vec3 over(vec3 bg,vec4 p,float inv){
    return bg*(1.-p.a)+mix(p.rgb,vec3(p.a)-p.rgb,inv);
}
float luma(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
float fan(vec2 v,float n,float width,float t0){
    float r=atan(v.x,-v.y);
    float k=r*n/TAU+t0;
    return soft(abs(fract(k)-.5)-width*.5,clamp(.7*fwidth(k),.0002,.46));
}
