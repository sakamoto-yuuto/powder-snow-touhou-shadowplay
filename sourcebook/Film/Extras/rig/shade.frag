#version 430
in vec2 uv;
uniform sampler2D geo;
uniform float focal;
out vec4 frag;
float sat(float v){return clamp(v,0.,1.);}
float hash(vec2 q){return fract(52.982*fract(dot(q,vec2(.06711056,.00583715))));}
vec2 turn(vec2 v){return mat2(-.7373689,.6754903,-.6754903,-.7373689)*v;}
void main(){
    vec2 px=1./textureSize(geo,0);
    vec4 d=texture(geo,uv);
    float tag=d.z;
    vec2 frame=(uv-.5)*vec2(1.48,1.);
    float vignette=dot(frame,frame);
    float noise=(hash(gl_FragCoord.xy)-.5)/255.;
    vec3 bg=vec3(17.,19.,23.)/255.+.021*exp(-6.*dot(frame-vec2(0,.16),frame-vec2(0,.16)))-vignette*.016;
    if(d.w<=0.){
        frag=vec4(bg+noise,1.);
        return;
    }
    vec3 n=vec3(d.xy,sqrt(max(0.,1.-dot(d.xy,d.xy))));
    vec2 slope=(uv-.5)/px/focal;
    float occlusion=0.;
    float edge=0.;
    float radius=clamp(focal*.87/d.w,24.,94.);
    float a=6.283185*hash(gl_FragCoord.yx);
    vec2 ray=vec2(cos(a),sin(a));
    for(int k=0;k<30;k++){
        float t=(float(k)+.5)/30.;
        float r=2.+radius*t*t;
        float z=texture(geo,uv+ray*r*px).w;
        if(z>0.){
            float dz=(d.w-z)*focal/d.w;
            vec3 delta=vec3(ray*r-slope*dz,dz);
            float dist=length(delta);
            float occ=max(0.,dot(n,delta)/max(1.,dist)-.09);
            occlusion+=occ*(1.-smoothstep(.72*radius,2.7*radius,dist));
        }
        ray=turn(ray);
    }
    for(int k=0;k<4;k++){
        vec2 dir=vec2(k==0?1.:(k==1?-1.:0.),k==2?1.:(k==3?-1.:0.));
        float z=texture(geo,uv+dir*px*1.62).w;
        edge=max(edge,z<.01?1.:smoothstep(4.,24.,(z-d.w)*focal/d.w));
    }
    float shadow=exp(-3.1*occlusion/30.);
    float l=dot(n,normalize(vec3(-.52,.75,.57)));
    float key=smoothstep(-.54,1.21,l);
    float spec=pow(sat(dot(n,normalize(vec3(-.32,.53,.84)))),26.);
    float rim=pow(1.-sat(n.z),3.)*.7;
    float kicker=pow(sat(dot(n,normalize(vec3(.9,.38,.13)))),6.);
    vec3 diffuse=mix(vec3(.228,.249,.278),vec3(.884,.878,.854),key);
    vec3 accent=vec3(.70,.84,.93)*(.43*rim+.38*kicker)+vec3(.99,.96,.93)*.08*spec;
    vec3 color;
    if(tag>10.5 && d.w<300.)tag=tag>11.5?.82:.97;
    if(tag>11.5){
        color=vec3(.095,.085,.083);
    }else if(tag>10.5){
        color=.68*diffuse+.6*accent+vec3(.23,.233,.24);
        shadow=mix(shadow,1.,.48);
    }else if(tag>8.8){
        color=diffuse*(.29+.73*(tag-9.))+.83*accent+.2*spec;
    }else if(tag>7.9){
        color=vec3(.068,.079,.105);
    }else if(tag>6.99 && abs(tag-7.24)>.015){
        color=mix(vec3(.14,.16,.19),vec3(.91,.91,.89),sat((tag-7.)/.75))*(.93+.065*key);
    }else if(tag>5.5){
        color=vec3(.92,.98,1.)*(tag-6.)*(.91+.14*key)+.06*accent;
    }else if(tag<1.8){
        color=diffuse*tag+accent;
    }else if(tag<2.99){
        float value=sat((tag-2.)/.75);
        color=mix(vec3(.17,.18,.19),vec3(.93,.851,.722),value)*(.82+.21*key)+.5*accent;
    }else if(tag<3.8){
        color=vec3(.40,.18,.14)*(.78+.21*key);
    }else if(tag<4.99){
        color=diffuse*(.32+.75*(tag-4.))+accent+.26*spec;
    }else{
        color=vec3(.94,.48,.33)*(.43+.59*key)+accent;
    }
    color=color*shadow+edge*vec3(.08,.095,.105);
    frag=vec4(color+noise,1.);
}
