#version 430
uniform mat4 mvp;
uniform mat4 skin[58];
uniform vec3 mouth;
uniform float lip;
in vec3 pos;
in vec3 seatform;
uniform float unseat;
uniform int cull;
uniform vec3 breeze;
in vec2 tag;
in vec4 wei;
in uvec4 idx;
flat out vec2 code;
out vec3 local;
out float aspectSide;
void main(){
    vec3 p=pos-unseat*seatform; local=p;
    if(((cull>>int(tag.x))&1)!=0){gl_Position=vec4(0.,0.,2.,1.);return;}
    if(tag.x==3.||tag.x==12.||tag.x==9.||tag.x==7.){
        float fall=(tag.x==7.||tag.x==9.)?1.-smoothstep(58.,96.,p.z):1.-smoothstep(111.,153.,p.z);
        if(tag.x==12.)fall*=.39;
        float v=sin(p.x*.16+p.y*.10+p.z*.154+breeze.z)+.28*sin(p.x*.31-p.z*.36+2.*breeze.z);
        p.xy+=fall*breeze.xy*v;
        p.z+=fall*breeze.y*.19*cos(p.x*.27+p.z*.22+1.6*breeze.z);
    }
    if(tag.x==15.){
        vec3 r=p-vec3(0.,.65,151.);
        // Sit the headband on the hair shell when looking obliquely past the fringe.
        p+=normalize(r)*(.29+.42*smoothstep(150.,157.,p.z));
    }
    code=tag;
    // Insert photography can isolate the forearms in front of the near plane.
    if((cull & (1<<20))!=0 && tag.x==2. && idx.x!=7u && idx.x!=8u && idx.x!=14u && idx.x!=15u && idx.x!=9u && idx.x!=16u)code.x=-1.;
    if(pos.x>0. && tag.x==10.) code.x=16.;
    if(pos.x>0. && tag.x==5.) code.x=18.;
    if(pos.x>0. && tag.x==6.) code.x=17.;
    aspectSide=0.;
    float z=pos.z-lip;
    if(lip>0 && tag.x==1 && pos.y<0 && z<2.0){
        float a=mouth.x;
        float f=1.0-smoothstep(2.0,5.6,abs(pos.x));
        float w=smoothstep(1.,7.7,-pos.y)*f;
        float jaw=1.-smoothstep(-.33,.09,z);
        float lift=exp(-pow(abs(z+.13),2.)*1.6);
        p.z-=a*w*(jaw*(.66+.48*lift)-(1.-jaw)*.119*lift);
        p.y+=a*w*(.17*jaw-.154*lift)-mouth.y*w*.293*lift;
        p.z+=mouth.z*.23*w*lift*abs(pos.x);
        // The aperture is evaluated on the moved jaw, so a vowel retains its shape even after a nod.
        local=p;
        mat4 q=mvp*skin[5];
        vec4 centre=q*vec4(.0,-8.2,lip,1.);
        vec2 mid=centre.xy/centre.w;
        mat4 fcam=transpose(q);
        vec3 side=cross(fcam[0].xyz-mid.x*fcam[3].xyz,fcam[1].xyz-mid.y*fcam[3].xyz);
        aspectSide=abs(normalize(side).x);
    }
    mat4 b=wei.x*skin[idx.x]+wei.y*skin[idx.y]+wei.z*skin[idx.z]+wei.w*skin[idx.w];
    gl_Position=mvp*(b*vec4(p,1.));
}
