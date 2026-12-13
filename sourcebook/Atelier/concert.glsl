    // An on-axis cool softbox, two strip kickers and a warm key. Skin carries its own
    // low-frequency shadow so an eye never vanishes beneath a hard stage light.
    vec3 rear=normalize(vec3(.69,.81,.58));
    vec3 wing=normalize(vec3(-.74,.5,.45));
    float blue=max(0.,dot(N,rear));
    float rose=max(0.,dot(N,wing));
    float ridge=pow(1.-abs(dot(N,V)),2.4);
    float wrap1=smoothstep(.10,.83,blue)*(.075+.657*ridge);
    float wrap2=smoothstep(.21,.96,rose)*(.061+.54*ridge);
    float hair=kind==HAIR?1.:0.;
    float keep=(kind==IRIS||kind==INK)?0.:1.;
    float keyAmount=.508+.304*level+.026*cue;
    vec3 glass=mix(vec3(1.025,.968,.965),vec3(.917,.961,1.055),.536+.241*soprano-.171*warmth);
    color*=glass*keyAmount;
    color*=mix(vec3(.912,.966,1.055),vec3(1.05,.969,.919),.51+.45*solo);
    color*=1.-.143*max(.0,(2.*soprano-1.)*solo);
    vec3 band=mix(vec3(.57,.821,1.),vec3(1.,.752,.64),warmth);
    color+=band*(.013+.057*pair+.026*burst)*keep*(.326+.674*ridge);
    color*=1.-.74*shut;
    vec3 hem=vec3(.282,.541,.95)*wrap1+vec3(1.,.513,.446)*wrap2;
    float body=keep*(.36+.24*hair+.06*(1.-float(skin)));
    color+=hem*body*(.82+.58*level+.5*cue);
    if(kind==HAIR){
        vec3 chi=mix(vec3(.354,.292,.576),vec3(.355,.366,.517),soprano);
        color+=chi*(.067+.21*ridge)*(.31+.69*blue)*max(.037,nd);
        color=mix(color,color*vec3(1.06,.985,.969),.25*warmth);
    }
    if(mask&&skin)color*=1.-.161*smoothstep(.1,.97,burst);
    if(kind==IRIS)color*=.85+.096*level;
    if(kind==INK&&zone!=1&&zone!=2)color*=.93+.048*level;
    if(macro>.01) {
        float closeup=1.-smoothstep(11.,30.,abs(dot(eye,wp-aim)));
        vec3 tint=kind==SKIN?vec3(.576,.599,.712):vec3(.586,.67,.877);
        color*=mix(vec3(1.),tint,macro*(.86+.14*closeup));
        vec3 d=wp-opal.xyz;
        float shadow=exp(-dot(d.xy,d.xy)/1.15)*smoothstep(-.21,.17,-d.z)*(1.-smoothstep(.35,1.54,-d.z));
        color*=1.-.34*shadow*opal.w;
        color+=vec3(.025,.059,.127)*opal.w*exp(-dot(d,d)/4.9);
    }
    if(kind==GEM||kind==ANTIQUE){
        float pin=pow(max(dot(N,normalize(V+rear)),.0),65.);
        color+=pin*vec3(1.,.917,.866)*1.21;
    }
