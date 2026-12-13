#version 430
uniform float t;
uniform sampler2D field, sculpt;
uniform int ss;
uniform float weight;
uniform vec2 resolution;
out vec4 rgb;

float hash(vec2 q){
    vec3 p=fract(q.xyx*vec3(.1031,.103,.0973));
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}

vec3 paper(vec2 uv){
    vec2 a=(uv-vec2(.491,.54))*vec2(1.18,1.);
    float f=.014-.034*dot(a,a);
    float grain=hash(floor(gl_FragCoord.xy))-.5;
    return vec3(245.,241.,232.)/255.+f+.012*grain;
}

vec3 expose(ivec2 j,vec2 uv,vec3 sheet){
    vec4 a=texelFetch(field,j,0);
    vec4 b=texelFetch(sculpt,j,0);
    vec3 raw=mix(sheet,a.rgb,a.a);

    // A single diagonal front sweeps up across the sculpt, tracing its topology.
    float cut=1.44*smoothstep(2.21,3.94,t)-.20-uv.y+.43*(uv.x-.58);
    float mask=smoothstep(-.016,.016,cut);
    vec3 paint=b.rgb;
    vec3 carmine=vec3(164.,56.,44.)/255.;
    float pin=(1.-smoothstep(.0008,.0024,abs(cut)));
    float band=(1.-smoothstep(.003,.036,abs(cut)));
    paint=mix(paint,carmine,.67*band);
    paint=mix(paint,sheet,pin*.73);

    return mix(raw,mix(sheet,paint,step(.48,b.a)),mask);
}
void main(){
    vec2 uv=gl_FragCoord.xy/resolution;
    vec3 sheet=paper(uv);
    vec3 color=vec3(0.);
    ivec2 j=ivec2(gl_FragCoord.xy)*ss;
    for(int x=0;x<ss;x++)for(int y=0;y<ss;y++){
        ivec2 i=j+ivec2(x,y);
        color+=expose(i,(vec2(i)+.5)/resolution/float(ss),sheet);
    }
    rgb=weight*vec4(color/float(ss*ss),1.);
}
