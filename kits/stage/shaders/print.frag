#version 430
uniform sampler2D scene;
uniform sampler2D bloom;
uniform sampler2D wide;
uniform float cue;
uniform float warmth;
uniform float force;
uniform float opening;
uniform float dim;
uniform float pair;
uniform float shut;
uniform float solo;
uniform float dawn;
uniform float burst;
uniform vec2 size;
uniform float clock;
out vec4 result;
vec3 srgb(vec3 c){return mix(c*12.92,1.055*pow(max(vec3(0.),c),vec3(1./2.4))-.055,step(.0031308,c));}
float hash(vec2 p){return fract(52.982*fract(.06711*p.x+.005839*p.y));}
void main(){
    vec2 uv=gl_FragCoord.xy/size;
    vec3 color=texture(scene,uv).rgb;
    vec3 b=texture(bloom,uv).rgb;
    vec3 c=texture(wide,uv).rgb;
    float lum=dot(color,vec3(.24,.62,.14));
    float dark=1.-smoothstep(.1,.77,lum);
    float on=mix(.28,1.,dawn)*(1.-.938*shut);
    color+=b*(.032+.022*cue+.012*burst)+c*(.024+.035*cue+.027*force+.038*pair+.015*burst);
    vec3 tint=mix(vec3(.351,.719,1.),vec3(1.,.572,.407),.45+.397*solo);
    vec2 pp=(uv-vec2(.493+solo*.194,1.137))*vec2(1.67,1.);
    vec2 ax=vec2(pp.x+.085*pp.y,pp.y);
    float pane=exp(-dot(ax,ax)*2.47);
    color+=tint*(.017+.094*pair+.113*burst)*on*pane;
    color+=vec3(.018,.026,.042)*on*pair*uv.y;
    // Halation of the top border has the actual timed cue, rather than a flash cut.
    color+=tint*(.022*burst+.009*pair)*on;
    color+=vec3(.064,.117,.187)*pow(uv.y,6.2)*(.098+.173*force)*on;
    vec3 lift=vec3(.0016,.0027,.0066);
    color+=dark*lift;
    color*=1.-.06*dark;
    color*=mix(vec3(.98,.996,1.027),vec3(1.047,1.,.96),warmth);
    color*=.98+.042*force;
    color-=.009;
    color=max(vec3(.0009,.0016,.004)*(.286+.714*dawn),color);
    color=mix(vec3(dot(color,vec3(.242,.618,.14))),color,1.068);
    vec3 hi=max(color-.829,vec3(0.));
    color=min(color,vec3(.829))+.191*(1.-exp(-hi/.192));
    vec3 rgb=srgb(max(vec3(.0),color));
    float grain=(hash(gl_FragCoord.xy+vec2(7.,13.)*floor(clock*30.))-.5)/255.;
    rgb+=grain;
    result=vec4(clamp(rgb*opening*dim,0.,1.),1.);
}
