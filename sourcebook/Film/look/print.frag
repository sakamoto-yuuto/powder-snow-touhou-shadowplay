#version 430
#include "common.glsl"
uniform sampler2D film,letters;
uniform float paper,typelight,halo,clean,proscenium;
uniform int eligible;
uniform vec4 zone,zone2;
float field(vec2 p,vec4 bounds){
    vec2 d=(p-bounds.xy)*asp;
    vec2 b=bounds.zw*asp;
    if(b.x<=0.)return 0.;
    float dist=box(d,max(b-.092,vec2(.01)))-.079;
    return 1.-smoothstep(-.058,.136,dist);
}
void main(){
    vec2 s=screen();
    vec3 bg=texture(film,uv).rgb;
    if(eligible==0){frag=vec4(bg,1.);return;}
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
    if(proscenium>0.){
        // Let the light bridge recede under this line, like a dimmed fly gallery.
        float top=1.-smoothstep(.227,.493,s.y);
        float wing=1.-smoothstep(.30,.50,abs(s.x-.5));
        bg*=1.-proscenium*top*(.41+.59*wing);
    }
    float dark=typelight;
    if(typelight<0.){
        float sampleL=.32*luma(bg);
        sampleL+=.17*luma(texture(film,uv+dd*1.87).rgb)+.17*luma(texture(film,uv-dd*1.87).rgb);
        sampleL+=.17*luma(texture(film,uv+dd*vec2(-1.,1.)*1.87).rgb)+.17*luma(texture(film,uv-dd*vec2(-1.,1.)*1.87).rgb);
        dark=1.-smoothstep(.4,.51,sampleL);
    }
    // page() is a caller-owned Skia kUnpremul_AlphaType RGBA8 canvas.
    vec3 color=text.rgb;
    vec3 bright=color+vec3(1.-max(max(color.r,color.g),color.b));
    vec3 light=mix(color,bright,dark);
    vec3 sheet=mono(1.-dark);
    // Support the actual strokes instead of fogging a full subtitle rectangle.
    if(clean>.0){
        float lod=clamp(log2(1./px.y)-4.42,3.,6.);
        float h=textureLod(letters,s,lod).a;
        float h2=textureLod(letters,s,lod-.99).a;
        float strokes=smoothstep(.001,.059,h*.81+h2*.19);
        bg=mix(bg,sheet,sat(clean*e*strokes));
    }
    bg=mix(bg,sheet,sat(outa*halo));
    vec3 finalColor=mix(bg,light,a);
    frag=vec4(finalColor,1.);
}
