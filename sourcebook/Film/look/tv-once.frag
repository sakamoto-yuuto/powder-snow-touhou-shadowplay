#version 430
#include "common.glsl"
uniform sampler2D hand,garment;
uniform vec2 pin;
void main(){
    vec2 s=screen();
    vec2 delta=(s-pin)*asp;
    float r=length(delta);
    float theta=atan(delta.y,delta.x);
    float rise=ramp(423.465,424.184,t);
    float burst=ramp(423.82,425.041,t);
    float p=abs(delta.y-.07*delta.x);
    float bow=ramp(423.545,424.018,t);
    float spoke=bow*(exp(-p*268.)+.48*exp(-p*61.))*exp(-abs(delta.x)*2.89);
    float radius=.16*rise+.985*burst*burst;
    float disc=soft(r-radius,.048+burst*.094);
    float flash=exp(-r*4.18)*rise;
    float corona=exp(-r*r*19.)*(.038+.729*bow);
    float rays=pow(max(0.,cos(theta*27.+burst*.47)),32.)*pow(max(.0,1.-r),1.4);
    float shine=rise*exp(-r*.69)*(.14+.38*rays);
    vec3 c=texture(hand,uv).rgb;
    vec4 g=texture(garment,uv);
    float part=g.g*32.;
    float skin=clamp(1.-min(abs(part-2.),abs(part-5.)),0.,1.)*g.a;
    float silk=clamp(1.-min(abs(part-4.),abs(part-7.)),0.,1.)*g.a;
    vec2 n=vec2(.00091,.00162);
    float hem=min(min(texture(garment,uv+n).a,texture(garment,uv-n).a),
                  min(texture(garment,uv+vec2(n.x,-n.y)).a,texture(garment,uv-vec2(n.x,-n.y)).a));
    vec2 garden=(s-.5)*asp;
    float sun=sat(.45-.55*s.y+garden.x*.31);
    float shrubs=fb(6.*garden+vec2(.09*t,.33))+.37*fb(42.*garden+vec2(.17*t,.07));
    float tile=smoothstep(.543,.57,shrubs-sun*.54);
    float back=.347+.21*sun+.108*tile+.183*smoothstep(.776,.803,shrubs-sun*.51);
    c=mix(mono(back),c,sat(g.a));
    float sheen=fb(vec2(11.,1.2)*s-vec2(.131*t,.17))*smoothstep(.12,.76,s.y);
    c=mix(c,mono(.284-.21*c.r-.128*sheen),silk*hem);
    c=mix(c,mono(.033),skin*.48);
    float string=sat(1.-abs(part-10.))*sat(1.-g.r);
    for(int j=-1;j<=1;++j){
        vec4 h=texture(garment,uv+vec2(.00134*float(j),.00051));
        string=max(string,.73*sat(1.-abs(h.g*32.-10.))*sat(1.-h.r));
    }
    c=mix(c,mono(.86),.88*string);
    c+=mono(.89*spoke+.51*flash+1.27*shine+corona);
    c=mix(c,mono(1.),sat(disc+ramp(424.72,425.146,t)));
    frag=vec4(c,1.);
}
