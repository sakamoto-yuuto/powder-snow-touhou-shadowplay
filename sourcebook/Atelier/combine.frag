#version 430
layout(location=0)out vec4 final;
uniform sampler2D art;
uniform sampler2D set;
uniform sampler2D info;
uniform float height;
uniform float focus;
uniform float seconds;
uniform float brightness;
uniform float fade;
uniform float dawn;
uniform float shut;
uniform float burst;
uniform float pair;
uniform float solo;
uniform float warmth;
uniform float chorus;
uniform vec2 target;
uniform vec3 viewer;
uniform vec3 forward;
uniform vec3 right;
uniform vec3 up;
uniform int rate;
float sat(float x){return clamp(x,0.,1.);}
vec3 tolin(vec3 s){return mix(s/12.92,pow(max((s+.055)/1.055,vec3(.0)),vec3(2.4)),step(.04045,s));}
float bell(float x){return exp(-x*x);}
// A bilinear hardware resolve spans exactly two samples per axis. For 3x
// and 4x supersampling combine four bilinear footprints without gaps.
vec4 readArt(vec2 uv){
    if(rate<3)return texture(art,uv);
    vec2 step1=(rate==3?.66666667:1.)/vec2(textureSize(art,0));
    vec2 step2=step1*vec2(-1.,1.);
    return .25*(texture(art,uv+step1)+texture(art,uv-step1)+texture(art,uv+step2)+texture(art,uv-step2));
}
void main(){
    vec2 here=gl_FragCoord.xy;
    vec2 uv=here/target;
    vec4 bg=texture(set,uv);
    vec4 box=readArt(uv);
    vec4 sub=texture(info,uv);
    vec3 behind=bg.rgb;
    vec3 dye=tolin(box.rgb/max(.00071,box.a));
    float alpha=box.a;
    float z0=focus-sub.w;
    if(bg.a+1.13<z0&&alpha>.01)alpha=0.;
    // White footlights dim the distant shoulder, never the singing mouth.
    float dof=abs(sub.w)*94./max(31.,height);
    float macro=1.-smoothstep(27.,30.2,height);
    float blur=smoothstep(19.,81.,dof)*(1.-smoothstep(42.,79.,height));
    blur=mix(blur,smoothstep(5.,19.,abs(sub.w)),macro);
    if(blur>.001&&alpha>.01){
        vec4 avg=box;
        vec2 kernel=vec2(1.,0.)*((.0036+.01145*macro)*blur+.00049);
        int taps=macro>.5?32:12;
        for(int i=0;i<taps;i++){
            avg+=texture(art,uv+kernel*vec2(.5625,1.)*sqrt(float(i+1)/float(taps)));
            kernel=vec2(-.7373688*kernel.x-.67549029*kernel.y,.67549029*kernel.x-.7373688*kernel.y);
        }
        vec3 rgb=avg.rgb/max(.0001,avg.a);
        dye=mix(dye,tolin(rgb),min(.937,blur));
        dye=mix(dye,behind,blur*(.165+macro*.254));
        dye*=1.-macro*blur*.34;
        alpha=mix(alpha,avg.a/float(1+taps),blur*.84);
    }
    if(alpha>.01){
        float rim=smoothstep(0.,.6,dye.r)*.018;
        dye=mix(dye,vec3(.71,.833,1.),rim);
    }
    vec2 plane=(uv-.5)*vec2(1.77777778,1.)*height/focus;
    vec3 ray=-forward+right*plane.x+up*plane.y;
    // Soft reflection of the actors across the piano-black stage. It is confined to lacquer.
    if(ray.z<-.036&&viewer.z>0.&&alpha<1.){
        float floorZ=-viewer.z/ray.z;
        vec3 at=ray*floorZ+viewer;
        if(abs(bg.a-floorZ)<max(1.4,.005*floorZ)&&floorZ>0.&&abs(at.x)<195.&&at.y<20.){
            float dz=(1.14-viewer.y)/ray.y;
            if(dz>floorZ){
                vec3 target3=viewer+dz*ray;
                target3.z=-target3.z;
                vec3 pt=target3-viewer;
                vec2 echo=.5+vec2(dot(pt,right)*.5625,dot(pt,up))*focus/max(.01,-dot(pt,forward))/height;
                if(all(greaterThan(echo,vec2(0.)))&&all(lessThan(echo,vec2(1.)))){
                    vec2 spread=(1.+.027*target3.z)*vec2(.0011,.0045);
                    vec4 ghost=texture(art,echo)*.34;
                    ghost+=.19*(texture(art,echo+spread)+texture(art,echo-spread));
                    ghost+=.14*(texture(art,echo+2.*spread)+texture(art,echo-2.*spread));
                    behind+=ghost.rgb*ghost.a*.182*bell(target3.z/47.)*vec3(.814,.854,1.);
                }
            }
        }
    }
    vec3 color=mix(behind,dye,alpha);
    // Top light sweeps down from the initial paper silhouette as the first vowel sounds.
    float paper=(1.-smoothstep(.17,.497,dawn+.382*(uv.y-.61)+.091*uv.x));
    if(paper>.0){
        vec3 grey=mix(vec3(.77,.858,.924),vec3(.96,.981,1.),uv.y);
        color=mix(color,mix(grey,vec3(.001,.002,.007),alpha),paper);
    }
    // The last drum in the recorded cue extinguishes the two front fills as one.
    if(shut>.0){
        float shaft=bell((uv.x-.5)/(.207+.068*uv.y));
        vec3 hush=vec3(.077,.16,.312)*shaft*(.557+.613*uv.y)+vec3(.007,.016,.043);
        color=mix(color,mix(hush,vec3(.003,.007,.02),alpha),shut);
    }
    vec2 p=(uv-.5)*vec2(1.41,1.);
    float vignette=smoothstep(.37,1.,length(p));
    // A small amount of veiling glare from the ceiling, starting beyond eye level.
    float t=clamp(.14+uv.y*.42,.0,1.);
    color*=1.-vignette*.307;
    color+=vec3(.0008,.0013,.0033)*(.63+t);
    final=vec4(color,max(.0,alpha>.49?z0:bg.a));
}
