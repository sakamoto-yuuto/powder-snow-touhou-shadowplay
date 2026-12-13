#version 430
#include "common.glsl"
// Native 8-bit straight RGBA. Never emit opaque scenery.
// The only signal read from Picture is the luma for calligraphic inversions.
uniform sampler2D negative,letters,lower;
uniform float typelight,halo,clean,proscenium;
uniform int backing;
uniform vec4 zone,zone2;
float field(vec2 p,vec4 bounds){
    vec2 d=(p-bounds.xy)*asp;
    vec2 b=bounds.zw*asp;
    if(b.x<=0.)return 0.;
    float dist=box(d,max(b-.092,vec2(.01)))-.079;
    return 1.-smoothstep(-.058,.136,dist);
}
float keyLight(vec2 p) {
    float base=sat((texture(negative,p).r*255.-16.)/219.);
    if(backing==0) return base;
    vec4 l=texture(lower,p);
    return mix(base,luma(l.rgb),l.a);
}
void main(){
    vec2 s=uv;
    vec4 text=texture(letters,s);
    float a=text.a;
    vec2 dd=vec2(1./1920.,1./1080.)*1.79;
    float outa=0.;
    float e=max(field(s,zone),field(s,zone2));
    if(halo>0.){
        outa=max(max(texture(letters,s+dd).a,texture(letters,s-dd).a),
            max(texture(letters,s+dd*vec2(1,-1)).a,texture(letters,s-dd*vec2(1,-1)).a));
        outa=max(outa,max(max(texture(letters,s+dd*vec2(0,1.36)).a,texture(letters,s-dd*vec2(0,1.36)).a),
                     max(texture(letters,s+dd*vec2(1.36,0)).a,texture(letters,s-dd*vec2(1.36,0)).a)));
    }
    float shade=0.;
    if(proscenium>0.){
        float top=1.-smoothstep(.227,.493,s.y);
        float wing=1.-smoothstep(.30,.50,abs(s.x-.5));
        shade=proscenium*top*(.41+.59*wing);
    }
    float coast=sat(outa*halo);
    if(clean>.0){
        float lod=clamp(log2(1./px.y)-4.42,3.,6.);
        float h=textureLod(letters,s,lod).a;
        float h2=textureLod(letters,s,lod-.99).a;
        float strokes=smoothstep(.001,.059,h*.81+h2*.19);
        coast+=sat(clean*e*strokes)*(1.-coast);
    }
    vec4 l=backing!=0 ? texture(lower,s):vec4(0.);
    float blank=(1.-a)*(1.-coast);
    float opa=1.-blank*(1.-shade)*(1.-l.a);
    if(opa<.5/255.){frag=vec4(0.);return;}
    float dark=typelight;
    if(typelight<0.){
        float sampleL=.32*keyLight(s)*(1.-shade);
        sampleL+=.17*keyLight(s+dd*1.87)+.17*keyLight(s-dd*1.87);
        sampleL+=.17*keyLight(s+dd*vec2(-1.,1.)*1.87)+.17*keyLight(s-dd*vec2(-1.,1.)*1.87);
        dark=1.-smoothstep(.4,.51,sampleL);
    }
    vec3 color=text.rgb;
    vec3 bright=color+vec3(1.-max(max(color.r,color.g),color.b));
    vec3 light=mix(color,bright,dark);
    vec3 sheet=mono(1.-dark);
    // Source-over arithmetic, premultiplied during calculation, unassociated on disk.
    vec3 ink=light*a+sheet*(1.-a)*coast+l.rgb*l.a*(1.-shade)*blank;
    frag=vec4(ink/opa,opa);
}
