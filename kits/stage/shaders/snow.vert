#version 430
uniform mat4 view;
uniform vec2 resolution;
uniform float frameTime;
uniform float distanceToEye;
uniform float height;
uniform float cue;
uniform float force;
uniform float wind;
uniform float density;
uniform vec3 eye;
uniform vec3 normal;
out vec2 uv;
flat out float radius;
flat out float defocus;
flat out vec4 color;
flat out float z;
flat out float spin;
flat out float starlight;
const vec2 board[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(1,1),vec2(-1,-1),vec2(1,1),vec2(-1,1));
uint scramble(uint x){
    x+=2654435769u;
    x=(x^(x>>16))*2246822519u;
    x=(x^(x>>13))*3266489917u;
    return x^(x>>16);
}
float rnd(uint x){return float(scramble(x))/4294967295.;}
float sq(float x){return x*x;}
void main(){
    uint n=uint(gl_VertexID/6);
    vec2 corner=board[gl_VertexID%6];
    float t=frameTime+21.418;
    uint seed=n*17u;
    float a=rnd(seed+1u);
    float b=rnd(seed+2u);
    float c=rnd(seed+3u);
    float s=rnd(seed+4u);
    float size=rnd(seed+5u);
    float life=rnd(seed+6u);
    float phase=life*6.283185;
    float extra=rnd(seed+7u);
    float k=rnd(seed+8u);
    // Two spatial bands. The flakes have terminal speeds proportional to the square root of area.
    float slow=.63+.38*k;
    float speed=20.+32.*size+11.*s;
    vec3 p=vec3((a-.5)*1380.,(b-.52)*1260.,mod(c*624.-speed*t,624.)-20.);
    float gust=8.4*sin(t*.61+.004*p.y+6.1*s)+6.8*sin(t*.97+phase*2.);
    p.x+=gust+27.5*sin(t*.208+1.31*wind)+6.7*sin(t*2.3*slow+phase);
    p.y+=7.8*cos(t*1.89*slow+phase)+19.1*sin(t*.342+p.z*.005);
    if(n<820u){
        p.x=.32*p.x-14.*sin(t*.27);
        p.y=.43*p.y;
    }
    z=dot(eye-p,normal);
    vec4 clip=view*vec4(p,1.);
    if(z<18.||z>1390.||p.z<.3||extra>density||abs(clip.x)>clip.w*1.27||abs(clip.y)>clip.w*1.28){
        gl_Position=vec4(2.,2.,2.,1.);return;
    }
    float px=resolution.y/max(8.,height)*distanceToEye/max(1.,z);
    float rad=mix(.039,.272,size*size)*(.69+.28*s);
    radius=max(.62,rad*px);
    float focus=abs(1.-distanceToEye/max(z,18.));
    float aperture=resolution.y*(.0023+.0097*(1.-smoothstep(22.,117.,height)));
    defocus=clamp(focus*aperture,0.,resolution.y*.038);
    float angle=phase+t*(1.313+.68*s);
    float flash=pow(max(.0,cos(angle+.51*wind)),9.);
    float alpha=(.189+.632*s)*(.364+.469*force+.117*cue);
    alpha*=smoothstep(.33,15.,p.z)*(1.-smoothstep(688.,1310.,z));
    alpha*=.67+.39*flash;
    float diff=radius/(radius+defocus+.01);
    alpha*=.173+.885*pow(diff,.673);
    alpha*=smoothstep(23.,78.,z);
    alpha*=1.-smoothstep(23.,58.,defocus+radius);
    starlight=step(.975,rnd(seed+10u))*flash;
    float w=min(radius*1.19+defocus*1.26,resolution.y*.057);
    w*=1.+starlight*1.78;
    vec2 extent=corner*w;
    extent.y*=1.0+.179*diff;
    gl_Position=clip+vec4((2.*extent/resolution)*clip.w,0.,0.);
    uv=corner*(1.+starlight*1.78);
    spin=angle;
    vec3 tone=mix(vec3(.721,.884,1.15),vec3(1.16,.938,.834),smoothstep(.66,1.,life));
    color=vec4(tone*(1.+cue*.32+flash*.17),alpha);
}
