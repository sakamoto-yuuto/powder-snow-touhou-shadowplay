#version 430
uniform sampler2D m1,m2,memo;
uniform float t,u;
uniform int way;
in vec2 uv;
out vec4 frag;
const float PI=3.14159265359;
float sat(float x){return clamp(x,0.,1.);}
float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float drops(vec2 p,float freq,float scale,float speed){
    vec2 x=p*vec2(1.7777778,1.)*freq;
    x+=vec2(-.24*t,.77*t)*speed;
    x.x+=.29*sin(x.y*.3+.65*t);
    vec2 id=floor(x);
    vec2 pt=fract(x)-.12-.76*vec2(hash(id),hash(id+5.5));
    pt.y*=.85;
    float r=(.35+.65*hash(id+9.71))*scale;
    return (1.-smoothstep(r*.55,r+.001*freq,length(pt)))*(.8+.2*sin(id.x+id.y+t));
}
float stage(vec2 p){
    float a=smoothstep(.29,.94,u);
    vec4 b=texture(m2,p);
    float sky=sat(b.a-b.r*.965);
    float h=.502-.326*(.39+.61*smoothstep(0.,1.,smoothstep(.29,1.,u)));
    vec2 m=vec2(p.x,2.*h-p.y);m.x+=.003*sin(m.y*283.+t*3.);
    vec4 echo=texture(m2,m);
    float ref=.31*sat(echo.a-echo.r)*step(.01,h-p.y)*sat(1.-(h-p.y)*7.);
    return max(sky,ref);
}
void main(){
    vec2 p=uv;
    vec4 a=texture(m1,p);
    float f=sat(a.a-a.r);
    float grain=drops(p,9.,.022,1.)+.6*drops(p,16.,.012,1.2)+.8*drops(p,3.,.009,.6);
    float result;
    if(way==0){
        float body=stage(p);
        float front=1.-f;
        float snow=sat(grain*.9)*(1.-smoothstep(.31,.65,u));
        result=mix(front,1.-front,snow);
        result=mix(result,body,(.997+.003*smoothstep(.01,.22,u))*f);
        float line=p.y-.5;
        float z=.035+.041*sin(p.x*PI);
        float beam=(1.-smoothstep(0.,.015,abs(line)))*exp(-abs(p.x-.53)*4.)*(1.-smoothstep(.0,.20,u));
        result=max(result,beam*.0);
    }else{
        float k=smoothstep(.0,.97,u);
        vec2 q=p-.5;
        q.x*=1.7777778;
        float r=.305+.832*k;
        float v=length(q);
        float white=1.-smoothstep(r-.004,r+.006,v);
        vec3 mem=texture(memo,vec2(p.x,1.-p.y)).rgb;
        float garden=clamp(mem.r,0.,1.);
        float tear=step(.5,hash(floor(vec2(q.x*83.+u*6.,q.y*95.))));
        float cut=smoothstep(.12,.77,u+(.42-v)*.39);
        float flash=smoothstep(.29,.57,u)*(1.-smoothstep(.52,.93,u));
        result=white*mix(1.-f,garden,cut);
        result+=.055*flash;
        result=mix(result,1.-result,sat(grain)*.92*(1.-smoothstep(.08,.40,u)));
    }
    frag=vec4(vec3(clamp(result,0.,1.)),1.);
}
