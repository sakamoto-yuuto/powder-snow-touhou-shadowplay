#version 430
layout(location=0) out vec4 outputpixel;
uniform sampler2D color;
uniform sampler2D flags;
uniform sampler2D data;
uniform float pixels;
uniform float scale;
uniform int background;
uniform int mode;
uniform vec3 paper;
uniform float width;
const vec2 stepdir[12]=vec2[12](
    vec2(1.,0.),vec2(.866025,.5),vec2(.5,.866025),vec2(.0,1.),
    vec2(-.5,.866025),vec2(-.866025,.5),vec2(-1.,0.),vec2(-.866025,-.5),
    vec2(-.5,-.866025),vec2(0.,-1.),vec2(.5,-.866025),vec2(.866025,-.5));
float sat(float v){return clamp(v,0.,1.);}
vec3 encode(vec3 v){
    v=clamp(v,.0,1.);
    return mix(12.92*v,1.055*pow(max(vec3(0.),v),vec3(.41666666))-.055,step(vec3(.0031308),v));
}
void main(){
    ivec2 pt=ivec2(gl_FragCoord.xy);
    vec4 rgb=texelFetch(color,pt,0);
    vec2 uv=gl_FragCoord.xy/vec2(textureSize(color,0));
    if(rgb.a<.5){
        vec3 bg=paper;
        if(background==1){
            bg=mix(vec3(.13,.2,.29),vec3(.68,.82,.93),smoothstep(.11,1.25,uv.y));
            bg+=.13*exp(-3.4*dot(uv-vec2(.873,.695),uv-vec2(.873,.695)));
        }
        outputpixel=vec4(bg,background==2?0.:1.);return;
    }
    vec4 stroke=texelFetch(flags,pt,0);
    vec4 f=texelFetch(data,pt,0);
    float line=.0;
    if(stroke.w>.001 && mode==0){
        // Pressure changes mitre length. Sample depth transitions on the foreground side only.
        float tap=max(.75,pixels*stroke.w);
        float q=.0;
        float lit=0.;
        for(int i=0;i<12;i++){
            ivec2 k=clamp(pt+ivec2(round(stepdir[i]*tap)),ivec2(0),textureSize(data,0)-ivec2(1));
            vec4 n=texelFetch(data,k,0);
            float dz=f.w-n.w;
            float slope=scale*tap*(1.08+1.125*sqrt(max(0.,1.-f.x*f.x))/max(.215,f.x));
            float edge=smoothstep(slope+.031,slope*1.775+.123,dz);
            bool empty=n.z<.5;
            if(empty)edge=1.;
            bool gaze=(n.y>1.5&&n.y<2.5);
            bool mask=(f.y>.5 && f.y<2.5);
            if(mask && gaze)edge=0.;
            if(!empty&&abs(n.y-f.y)<.2&&abs(f.y-1.)<.3)edge*=.16;
            float h=texelFetch(flags,k,0).w;
            if(!empty&&n.z==3.&&h<.01&&mask)edge*=.19;
            lit+=edge;
            q=max(q,edge);
        }
        line=sat(q*(.585+.44*smoothstep(.0,3.49,lit)))*width;
    }
    vec3 col=mix(encode(rgb.xyz),encode(stroke.xyz),line);
    outputpixel=vec4(col,1.);
}
