#version 430
in vec3 wp;
in vec3 pos;
in vec3 nrm;
in vec3 pigments;
in vec3 sc;
in float weight;
flat in int col;
flat in int zone;
layout(location=0) out vec4 rgb;
layout(location=1) out vec4 edge;
layout(location=2) out vec4 g;
uniform sampler2D palette;
uniform sampler2D shadowmap;
uniform vec3 sun;
uniform vec3 eye;
uniform float bias;
uniform float fall;
uniform float unit;
uniform vec3 aim;
uniform mat4 model;
uniform mat4 headInv;
uniform int mode;
uniform float air;
uniform float shade;
uniform float soprano;
const int SKIN=1,HAIR=2,INK=3,ANTIQUE=4,GEM=5,SILK=6,CLOTH=7,BOOTS=8,ROUGE=9,IRIS=10,CLOUD=11;
float sat(float x){return clamp(x,0.,1.);}
float tone(float x,float center,float fuzz){return smoothstep(center-fuzz,center+fuzz,x);}
float cloud(float x,float width){return exp(-x*x/(width*width));}
float halo(float q){return exp(-q*q);}
float blocker(float offset){
    if(min(sc.z,min(sc.x,sc.y))<0.||max(sc.z,max(sc.x,sc.y))>=1.)return 0.;
    float blocked=0.;
    const ivec2 points[9]=ivec2[9](
        ivec2(0,0),ivec2(1,0),ivec2(-1,0),ivec2(0,1),ivec2(0,-1),
        ivec2(1,1),ivec2(-1,1),ivec2(1,-1),ivec2(-1,-1));
    for(int i=0;i<9;i++){
        vec2 pp=sc.xy+vec2(points[i])*unit;
        float d=texture(shadowmap,pp).r;
        blocked+=smoothstep(bias*.06,bias*.81, sc.z-d-offset);
    }
    return blocked/9.;
}
void main(){
    vec4 m0=texelFetch(palette,ivec2(0,col),0);
    vec4 m1=texelFetch(palette,ivec2(1,col),0);
    vec4 m2=texelFetch(palette,ivec2(2,col),0);
    vec4 m3=texelFetch(palette,ivec2(3,col),0);
    int kind=int(round(m0.w));
    vec3 base=m0.xyz, low=m1.xyz, high=m2.xyz, stroke=m3.xyz;
    float width=weight*m3.w;
    vec3 N=normalize(nrm);
    vec3 V=normalize(eye);
    vec3 H=normalize(sun+V);
    vec3 L=normalize(transpose(mat3(model))*sun);
    vec3 T=normalize(transpose(mat3(model))*V);
    float nd=dot(N,sun), nv=max(.0,dot(N,V)),spec=max(.0,dot(N,H));
    float edgeFactor=1.-abs(dot(N,V));
    float sh=blocker(bias*(1.17+1.82*(1.-abs(nd))))*shade;
    float halfTone=smoothstep(-.53,1.,nd);
    float gloss=0.,glow=0.;
    float lit=tone(nd,.000,.072);
    float light=mix(lit,halfTone,.161)*(1.-.737*sh);
    float fadeRim=.0;
    vec3 glaze=vec3(0.);
    bool mask=(zone==1||zone==2);
    bool skin=(kind==SKIN);
    if(skin && mask) {
        // Turn the frontal cheek slowly. The orbit has real depth but is lit as part of a single plane.
        L=normalize(mat3(headInv)*L);
        T=normalize(mat3(headInv)*T);
        float x=pos.x;
        float z=pos.z;
        float a=abs(x);
        float n=pos.y;
        float p=max(.0,1.-abs(L.y));
        float side=sign(-L.x)*x;
        float cut=6.28+.32*cloud(z-149.,3.)-1.41*cloud(z-141.,1.62)-2.47*p+1.14*(-L.y-.71);
        float shadowline=smoothstep(cut-.22,cut+.28,side);
        float wrap=smoothstep(-4.,-2.0,n);
        float sideShade=1.-max(shadowline,wrap*.83);
        light=.982-.116*(a/8.)*(a/8.)-.586*(1.-sideShade);
        light=mix(light,.12,1.-smoothstep(-.31,.02,-L.y));
        float efix=cloud((a-3.7)/2.8,1.)*cloud((z-148.5)/1.74,1.);
        sh*=1.-.942*efix;
        float hairline=tone(z,150.092,.517);
        float noshadow=1.-smoothstep(149.9,150.74,z);
        // A separate graphic brow accent stays with the face while the cast
        // of each lock is confined to the forehead and side plane.
        float bridge=(1.-smoothstep(1.21,3.,a))*(1.-smoothstep(149.,150.,z));
        float chisel=.69*smoothstep(149.89,151.,z)+.35*smoothstep(4.91,7.11,a);
        light*=1.-min(.74,sh*chisel*(1.-bridge));
        float archWidth=mix(1.978,2.12,soprano);
        float q=sat((a-1.52)/archWidth);
        float archZ=mix(150.15,149.886,soprano)+.166*sin(q*3.14159)+.15*q;
        archZ+=mix(.113*(1.-q),-.052,soprano);
        float contour=mix(.201,.157,soprano)*pow(max(0.,sin(q*3.14159)),.54)*(1.48-q);
        contour+=.062*cloud(q-.25,.14);
        float crease=(1.-smoothstep(.0,.073,abs(z-archZ)-contour))*smoothstep(1.42,1.67,a)*(1.-smoothstep(3.02,3.81,a));
        crease*=1.-smoothstep(-7.1,-5.4,n);
        vec3 arch=mix(vec3(.555,.373,.318),vec3(.627,.462,.376),soprano);
        base=mix(base,arch,.268*crease);
        low=mix(low,arch,.379*crease);
        float under=(1.-smoothstep(142.14,143.86,z))*(1.-smoothstep(-6.2,-3.32,n));
        light+=.052*under;
        // A compact cast on the underside of the nose. Preserve the profile highlight.
        if(zone==1){
            float markSide=L.x<0.?1.:-1.;
            float d=(z-145.33)/.337;
            float aN=(x*markSide-.044+.052*d);
            float shape=max(abs(aN)-.122*(1.-.71*abs(d)),abs(d)-.89);
            float nose=(1.-smoothstep(-.03,.065,shape))*(1.-smoothstep(-9.76,-9.32,n));
            float tip=smoothstep(.42,.96,nd);
            light-=.868*nose*(1.-.697*tip);
            base=mix(base,vec3(.68,.407,.332),.55*nose);
            low=mix(low,vec3(.436,.253,.243),.575*nose);
            glow+=.17*cloud((z-145.5)/.22,1.)*cloud(x+.145,.083)*smoothstep(.86,.99,-T.y);
            float valley=cloud(z-142.337,.079)*cloud(x,.432);
            light-=.27*valley;
        }
        fadeRim=.088;
    }else if(kind==INK||kind==IRIS){
        light=1.;width=0.;
    }else if(kind==ROUGE){
        light=.916-.084*sh;width=0.;
    }else if(kind==SKIN){
        float edge=pow(1.-nv,3.5);
        light=mix(.245+.75*tone(nd,-.14,.086),.51+.49*halfTone,.243);
        // Back light lifts the edges of the scapulae and the fold at the elbow.
        light+=.168*max(0.,dot(N,normalize(vec3(.32,.58,.74))))*smoothstep(-.24,.48,N.y);
        // The grille softens before it reaches the skin at the upper sternum.
        float fill=zone==0 ? smoothstep(115.,122.,pos.z)*(1.-smoothstep(129.,134.,pos.z))*(1.-smoothstep(7.8,12.,abs(pos.x))) : 0.;
        // A high round grille sits far above the key-lit surface. Diffuse that distant
        // cast with a small spiral disk. Nearby collar folds keep their graphic edge.
        if(fill>0.&&mode==0){
            float weights=0.,occlusion=0.;
            for(int pick=0;pick<29;pick++){
                float u=(float(pick)+.5)/29.;
                float theta=float(pick)*2.399963;
                vec2 offset=vec2(cos(theta),sin(theta))*sqrt(u)*.0089;
                float delta=sc.z-texture(shadowmap,sc.xy+offset).r;
                float w=1.-.77*u;
                occlusion+=w*smoothstep(.0033,.0144,delta);
                weights+=w;
            }
            sh=mix(sh,.30*sh+.70*shade*occlusion/weights,fill);
        }
        light*=1.-(.734-.334*fill)*sh;
        // Placed occlusion under the jaw and around the nape.
        if(zone==0 && pos.z>131.5 && abs(pos.x)<5.45) {
            // A narrow, off-centre wedge under the jaw. Treat the broad neck
            // as a soft continuous plane, not as a screen-space drop shadow.
            float h=pos.z;
            float x=pos.x+L.x*1.722;
            float apex=137.08+.54*sqrt(x*x+.125)-1.59*smoothstep(-2.8,3.47,pos.y);
            float neck=1.-.757*tone(h,apex,.104);
            neck*=.824+.176*tone(-pos.y,1.23,1.94);
            light=mix(light,neck,tone(h,133.4,1.172));
        }else if(zone==4) {
            light=max(.41,light*.847+.082);
        }
        fadeRim=.084;
    }else if(kind==HAIR){
        // Flow and painted highlights live on the locks. Lighting broadens them at the crown.
        light=mix(tone(nd,.087,.12),halfTone,.352);
        light=(light*.841+.112)*(1.-.584*sh);
        float lobe=pow(spec,36.)*pow(1.-abs(H.z)*.34,2.);
        gloss=lobe*.117;
        float edge=smoothstep(.58,1.,edgeFactor)*tone(nd,-.23,.16);
        fadeRim=.15+.105*edge;
        glow+=.048*tone(nd,.65,.18);
    }else if(kind==GEM||kind==ANTIQUE){
        float jewel=kind==GEM?.85:1.;
        light=mix(.43+.5*nd,tone(nd,.22,.22),.485)*(1.-.31*sh);
        light+=.125*(1.-tone(nd,-.61,.1));
        float cut=(pow(spec,47.)+.59*pow(spec,133.))*.864;
        float floorGlint=(1.-tone(N.z,-.404,.138))*.435;
        gloss=(cut+floorGlint+.55*pow(1.-nv,2.6))*jewel;
        glow+=.185*pow(spec,117.);
        fadeRim=.113;
    }else if(kind==SILK||kind==BOOTS){
        light=mix(tone(nd,.093,.093),halfTone,.265)*(1.-.729*sh);
        light+=.214*pow(max(.0,dot(N,normalize(vec3(.57,.67,.48)))),3.)*smoothstep(-.25,.36,N.y);
        gloss=(.18*pow(spec,19.)+.17*tone(spec,.918,.021))*(1.-.89*sh);
        fadeRim=.16;
    }else{
        light=mix(tone(nd,.038,.069),halfTone,.205)*(1.-.788*sh);
        light+=.19*pow(max(.0,dot(N,normalize(vec3(.57,.67,.48)))),3.)*smoothstep(-.25,.36,N.y);
        gloss=.087*pow(spec,27.)*(1.-.76*sh);
        fadeRim=.114;
    }
    vec3 dye=mix(low,base,sat(light))*max(vec3(0.),pigments);
    float rim=fadeRim*pow(sat(edgeFactor),3.8)*tone(nd,-.32,.254);
    vec3 color=mix(dye,high,sat(gloss+glow+rim));
    if(mode==1) {
        float l=dot(N,normalize(vec3(-.61,-.51,.62)));
        color=vec3(.742,.718,.731)*(.18+.77*max(.0,.61*l+.39));
        color*=1.-.31*sh;
        color+=.108*pow(spec,27.)+pow(edgeFactor,4.)*.031;
        width=0.;
    }
    if(mode==2){color=vec3(.0004);width=0.;}
    rgb=vec4(color,1.);
    edge=vec4(stroke,width);
    g=vec4(nv,float(zone),float(kind),dot(wp-aim,eye));
}
