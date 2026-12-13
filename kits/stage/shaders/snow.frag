#version 430
in vec2 uv;
flat in float radius;
flat in float defocus;
flat in vec4 color;
flat in float z;
flat in float spin;
flat in float starlight;
uniform sampler2D art;
uniform sampler2D info;
uniform sampler2D screen;
uniform vec2 resolution;
uniform float distanceToEye;
uniform float sparse;
out vec4 petal;
float soft(float x){return exp(-x*x);}
void main(){
    vec2 v=gl_FragCoord.xy/resolution;
    vec4 data=texture(info,v);
    vec4 bg=texture(screen,v);
    float visible=1.-smoothstep(bg.a-3.,bg.a+3.,z);
    float occupied=texture(art,v).a;
    float front=1.-smoothstep(distanceToEye-data.w-1.,distanceToEye-data.w+1.,z);
    float protect=(data.y==1.||data.y==2.)?.049:data.y==6.?.178:.39;
    if(data.y==3.)protect=.491;
    visible*=mix(1.,front*protect,occupied);
    if(visible<.00017)discard;
    float focus=radius/(radius+defocus+.001);
    vec2 p=uv;
    float a=atan(p.y,p.x)+spin;
    float shape=1.+.116*focus*cos(a*6.);
    float d=length(p)*shape;
    float outer=1.-smoothstep(.626,.972,d);
    float core=.49+.51*soft(d*1.59);
    float alpha=core*outer;
    alpha+=.29*starlight*(soft(p.x*16.)*soft(p.y*.81)+soft(p.y*17.)*soft(p.x*.98));
    float k=clamp(alpha*visible*color.a*sparse,.0,.91);
    petal=vec4(color.rgb*k,k*.89);
}
