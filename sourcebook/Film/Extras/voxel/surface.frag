#version 430
in vec3 n;
in float visibility;
flat in vec3 kind;
flat in vec3 group;
noperspective in vec3 boundary;
uniform float t;
uniform float height;
out vec4 color;

vec3 clay(vec3 N){
    int part=int(kind.x+.5), item=int(kind.z+.5);
    vec3 key=normalize(vec3(-.75,.73,.55));
    vec3 kicker=normalize(vec3(.76,.51,-.57));
    float sh=clamp((dot(N,key)+.26)/1.26,0.,1.);
    float fill=clamp(.52+.48*N.y,0.,1.);
    float rim=smoothstep(.21,.85,dot(N,kicker));
    float shine=pow(max(0.,dot(N,normalize(key+vec3(0.,0.,1.)))),19.);
    float fres=pow(1.-clamp(N.z,0.,1.),3.);
    vec3 albedo=vec3(.826,.801,.746);
    vec3 umbra=vec3(.294,.312,.30);
    if(part==1 || part==5){
        albedo=vec3(.974,.902,.78);
        umbra=vec3(.437,.339,.278);
    }
    if(part==3 || part==6){
        albedo=vec3(.253,.271,.268);
        umbra=vec3(.056,.067,.072);
        shine*=.60;
    }
    if(item==1){
        albedo=vec3(.196,.183,.153);
        umbra=vec3(.092,.069,.049);
    }
    if(item==2){
        albedo=vec3(1.,.995,.936);
        umbra=vec3(.48,.448,.396);
    }
    if(item==3){
        albedo=vec3(.557,.687,.686);
        umbra=vec3(.083,.142,.17);
    }
    if(item==4){
        albedo=vec3(.489,.474,.409);
        umbra=vec3(.144,.122,.097);
    }
    float bounce=.50+.50*smoothstep(.0,.94,visibility);
    float occl=mix(.55,1.,visibility);
    vec3 col=mix(umbra,albedo,clamp((.13+.16*fill+.78*sh)*bounce,0.,1.))*occl;
    col+=vec3(.09,.074,.04)*shine+vec3(.227,.214,.16)*rim*bounce+.068*fres*bounce;
    return col;
}
void main(){
    vec3 N=normalize(n);
    vec3 c=clay(N);
    vec3 d=boundary/max(fwidth(boundary),vec3(.000001));
    float dist=min(d.x,min(d.y,d.z))*1080./height;
    float amount=1.-smoothstep(3.98,5.15,t);
    float grid=1.-smoothstep(.13,.79,dist);
    float hair=1.-step(.5,abs(kind.x-3.));
    float dark=max(hair,1.-step(.5,abs(kind.z-1.)));
    vec3 chalk=vec3(.829,.838,.751);
    vec3 ink=vec3(.076,.115,.124);
    vec3 line=mix(ink,chalk,dark);
    float density=smoothstep(.73,3.83,1./max(.001,max(fwidth(boundary.x),max(fwidth(boundary.y),fwidth(boundary.z))))*1080./height);
    float op=mix(.72,.58,dark)*mix(.14,1.,density);
    c=mix(c,c*.82+vec3(.129,.137,.124),amount);
    c=mix(c,line,amount*op*grid);
    // Follow selected edge groups from the original Blender file.
    float selected=0.;
    for(int j=0;j<3;j++){
        float lineid=group[j];
        if(lineid>.5){
            float phase=2.73+min(7.,lineid)*.106;
            float glow=smoothstep(phase,phase+.14,t)*(1.-smoothstep(4.12,4.67,t));
            selected=max(selected,glow*(1.-smoothstep(.58,1.36,d[j])));
        }
    }
    c=mix(c,mix(vec3(.65,.18,.12),vec3(.84,.367,.242),dark),selected*.98);
    // The 3D light falls away as if the silhouette were being exposed.
    // Recessed surfaces fill first and the rim of the face disappears last.
    float light=dot(c,vec3(.27,.64,.09));
    float edge=pow(1.-clamp(N.z,0.,1.),2.);
    float key=clamp(dot(N,normalize(vec3(-.79,.49,.32))),0.,1.);
    float hold=.56*light+.14*key+.09*visibility+.081*edge;
    hold+=(1.-step(.5,abs(kind.x-1.)))*.10;
    if(kind.z==5.)hold-=.17;
    float travel=clamp((t-5.56)/1.50,0.,1.);
    float stop=1.29*mix(travel,smoothstep(0.,1.,travel),.4)-.19;
    float shade=smoothstep(-.157,.13,stop-hold);
    vec3 soot=vec3(25.,29.,32.)/255.;
    float front=1.-smoothstep(.0,.115,abs(stop-hold+.054));
    c=mix(c,vec3(.79,.699,.56),front*edge*.42);
    color=vec4(mix(c,soot,shade),1.);
}
