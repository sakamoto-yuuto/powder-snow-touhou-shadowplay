#version 430
in vec3 vertex, face, origin, macro, motion;
in float label;
in vec4 fate;
uniform mat4 mvp;
uniform mat3 view;
uniform float t;
flat out vec3 pigment;

void main(){
    float h=(origin.z+origin.x*.29-64.)/114.;
    // Densely connected islands remain readable at the start of the shot.
    float salt=.053*sin(origin.x*.31+origin.y*.18)+.023*cos(origin.z*.64);
    float endT=.08+1.74*h+salt+.28*(fate.x-.5);
    float rem=endT-t;
    float bloom=smoothstep(-.13,.57,rem);
    float lock=1.-smoothstep(-.07,.18,rem);
    float scatter=bloom*min(1.,.43+.41*rem);
    float linger=step(.79,fate.y);
    float nearSeed=step(.89,fate.y);
    float fly=rem*(.71+.18*fate.w);
    vec3 off=motion;
    float ang=fly*.94+.06*cos(1.4*t);
    mat2 whirl=mat2(cos(ang),sin(ang),-sin(ang),cos(ang));
    off.xy=whirl*off.xy;
    off.z+=4.2*sin(3.4*fly+fate.z*6.28);
    off.x+=11.*sin(fly*2.8+1.2*fate.w);
    vec3 p=origin+scatter*off*mix(1.,.063,nearSeed);
    float dose=mix(.39+.81*fate.z,1.,lock);
    dose*=1.-(1.-linger)*smoothstep(.16,.52,rem);
    // Moving points become little shards turning into axis-aligned cells.
    float spin=scatter*(11.*fate.w+1.63);
    mat2 roll=mat2(cos(spin),sin(spin),-sin(spin),cos(spin));
    vec3 point=vertex, norm=face;
    point.xz=roll*point.xz;norm.xz=roll*norm.xz;
    mat2 yaw=mat2(cos(ang*bloom),sin(ang*bloom),-sin(ang*bloom),cos(ang*bloom));
    point.yz=yaw*point.yz;norm.yz=yaw*norm.yz;
    gl_Position=mvp*vec4(p+point*.40*dose,1.);
    if(dose<.012)gl_Position=vec4(0,0,2,1);
    vec3 n=view*macro;
    vec3 nf=view*norm;
    vec3 key=normalize(vec3(-.61,.76,.4));
    float sky=clamp(.47+.49*dot(key,n),0.,1.);
    float spec=clamp(.51+.49*dot(key,nf),0.,1.);
    vec3 shadow=vec3(.14,.18,.19);
    vec3 paper=vec3(.89,.85,.77);
    if(label>10.5 || label<3.5){
        paper=vec3(.36,.39,.39);shadow=vec3(.061,.074,.081);
    }else if(label>9.5){
        paper=vec3(.52,.66,.65);shadow=vec3(.113,.164,.17);
    }else if(label>6.5){
        paper=vec3(.97,.921,.81);shadow=vec3(.276,.217,.18);
    }
    vec3 stationary=mix(shadow,paper,sky*.53+.47*spec)+.054*(fate.w-.5);
    vec3 sparks=mix(vec3(.119,.155,.161),vec3(.56,.63,.613),fate.z)*(.81+.37*spec);
    if(fate.w>.944)sparks=vec3(.67,.227,.151)*(.64+.48*spec);
    vec3 col=mix(sparks, stationary,lock);
    float seam=(1.-smoothstep(.018,.067,abs(rem+.03)))*step(.65,fate.z);
    pigment=mix(col,vec3(.64,.224,.155)*(.82+.26*spec),seam*.74);
}
