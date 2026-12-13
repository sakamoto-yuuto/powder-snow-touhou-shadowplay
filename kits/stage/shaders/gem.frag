#version 430
layout(location=0) out vec4 rgb;
layout(location=1) out vec4 pen;
layout(location=2) out vec4 geo;
uniform vec3 aim;
uniform vec3 eye;
uniform vec3 observer;
uniform float lift;
uniform float temperature;
uniform float clock;
in vec3 world;
in vec3 point;
flat in vec3 face;
flat in float tone;
void main(){
    vec3 v=normalize(observer-world);
    vec3 n=normalize(face);
    float d=dot(v,n);
    n=d<0.?-n:n;
    float rim=pow(1.-abs(d),2.4);
    vec3 ray=reflect(-v,n);
    vec3 high=vec3(.92,.97,1.);
    vec3 cool=mix(vec3(.095,.504,.86),vec3(.36,.267,.708),temperature);
    float value=clamp(.326+.36*ray.z+.32*tone+.235*rim,0.,1.);
    vec3 c=mix(cool,high,value);
    float reach=length(point.xy);
    float pulse=exp(-pow(abs(reach-.5-.43*sin(clock*5.7))/.115,2.));
    float sparkle=pow(max(.0,dot(ray,normalize(vec3(.467,-.42,.86)))),15.);
    c+=vec3(1.,.917,.82)*(.69*sparkle+.081*pulse+.103*lift);
    c+=.077*temperature*vec3(1.,.741,.413);
    c*=.89+.108*min(1.,reach*1.4);
    rgb=vec4(c,1.);
    pen=vec4(.145,.397,.706,.0);
    geo=vec4(abs(d),17.,18.,dot(world-aim,eye));
}
