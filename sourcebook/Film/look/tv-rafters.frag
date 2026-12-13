#version 430
#include "common.glsl"
// Staggered rows of PAR cans receding from the camera. The second row lags a
// little as the tilt passes through the lighting grid. DoF closes at the end.
float can(vec2 p,float r,float blur,float power,float shutter) {
    vec2 d=p/r;
    float dist=length(d);
    float body=soft(dist-.95,blur);
    float shade=soft(dist-.71,blur*.61);
    float core=pow(max(0.,1.-.937*dist),.44);
    float h=exp(-1.48*dist)*.8;
    float halo=exp(-.63*dist)*.30;
    float streak=exp(-abs(d.x)*3.8-abs(d.y)*.51)*.83+exp(-abs(d.x)*.13-abs(d.y)*17.)*.39;
    float rim=bell(0.,max(.047,.77*blur),dist-1.16);
    float eyebrow=soft(abs(d.y+1.15)-.19,.02)*soft(abs(d.x)-1.13,.13);
    return power*(.38*body+.65*shade+.92*core+h+halo+.67*streak)+.265*rim+.16*eyebrow;
}
void main(){
    vec2 s=screen();
    vec2 p=(s-.5)*asp;
    float tilt=.502-.835*smoothstep(.0,.82,u);
    float y=.73-1.01*pow(1.-u,3.)+.51*u*u;
    float roll=.24+.25*ramp(.07,.60,u)-.56*ramp(.54,1.,u);
    float blur=.47-.391*ramp(.02,.54,u)+.57*ramp(.56,1.,u);
    float light=.0;
    for(int j=0;j<3;j++){
        float n=float(j);
        float k=1.+.4*n;
        vec2 q=turn(roll-.124*n)*p;
        q.x=q.x*k+tilt*(.64+.63*n)+.56*n;
        q.y=(q.y*k+.79-y*(1.64+.24*n))+.561*n-q.x*q.x*.07;
        float along=floor(q.x/.257+.5);
        float phase=hash(vec2(along,n));
        vec2 spot=vec2(mod(q.x+.1285,.257)-.1285,q.y);
        float power=(.37+.93*phase)*(.84+.33*kick)*(.53+.46*cos(.41*along+phase+.34*n+u*2.3));
        float r=.052+.007*n+.009*cos(along);
        float fill=can(spot,r,blur+.11*n,power,u);
        float beam=.077*exp(-abs(spot.x-.18*spot.y)*13.)*exp(-abs(spot.y)*5.);
        float truss=.67*line(q.y+.12,.001)+.19*line(q.y+.158,.003)+.22*line(abs(spot.x)-.038,.0017)*soft(abs(q.y+.113)-.084,.002);
        light+=fill+truss+beam;
    }
    light+=.24*exp(-2.*length(p))*ramp(.6,.997,u);
    light*=1.-.47*ramp(.38,.881,s.x);
    frag=vec4(mono(sat(light)),1.);
}
