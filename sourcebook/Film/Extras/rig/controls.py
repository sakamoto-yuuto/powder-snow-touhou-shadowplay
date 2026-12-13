"""Projected armature, control rings and contact indicators, using the actual bone heads/tails."""
import numpy as np
from math import pi
import moderngl as gl
from core import unit, data, actors

vs="""#version 430
in vec3 a;
in vec3 b;
in vec4 tint;
in vec4 mode;
out vec2 p;
flat out vec4 color;
flat out vec4 params;
flat out vec3 info;
void main(){
    vec2 delta=b.xy-a.xy; float l=length(delta);
    vec2 x=l<.0001?vec2(1,0):delta/l;
    vec2 y=vec2(-x.y,x.x);
    float border=mode.x+mode.y+3.;
    p=vec2((gl_VertexID&1)==0?-border:l+border,(gl_VertexID&2)==0?-border:border);
    vec2 s=a.xy+x*p.x+y*p.y;
    gl_Position=vec4(s*vec2(2./1920.,-2./1080.)+vec2(-1.,1.),0.,1.);
    color=tint; params=mode; info=vec3(l,a.z,b.z);
}"""
fs="""#version 430
in vec2 p;
flat in vec4 color;
flat in vec4 params;
flat in vec3 info;
uniform sampler2D geo;
uniform float focal;
out vec4 frag;
float sat(float t){return clamp(t,0.,1.);}
void main(){
    float L=info.x;
    float f=sat(p.x/max(.0001,L));
    float z=mix(info.y,info.z,f);
    vec4 surface=texelFetch(geo,ivec2(gl_FragCoord.xy),0);
    float fade=1.;
    if(params.w>.1 && surface.w>.01){
        float delta=z-surface.w;
        float limit=params.w;
        fade=1.-.71*smoothstep(limit,limit*2.,delta);
        if(surface.z>1.8)fade*=1.-.91*smoothstep(.04,.37,delta);
    }
    float r=params.x;
    float d=length(p-vec2(f*L,0));
    float kind=params.z;
    float width=params.y;
    float v=d-r;
    float fill=0.;
    if(kind>1.5 && kind<2.5){
        float k=smoothstep(0.,.18,f)*(1.-.79*smoothstep(.19,1.,f));
        v=d-r*(.29+.71*k);
    }
    if(kind>.5 && kind<1.5){
        float edge=abs(d-r);
        v=edge-.5*width;
        fill=1.-smoothstep(r-.5,r+.6,d);
    }
    float halo=1.-smoothstep(-.10,.98,v-.95);
    float line=1.-smoothstep(-.40,.43,v);
    vec3 c=mix(vec3(.042,.060,.082),color.rgb,line);
    float opacity=max(line,max(halo*.56,fill*.91));
    if(kind>2.5){ c=color.rgb; opacity=line; }
    frag=vec4(c,opacity*color.a*fade);
}"""

class Controls:
    def __init__(self,ctx):
        self.ctx=ctx
        self.prog=ctx.program(vertex_shader=vs,fragment_shader=fs)
        self.vbo=ctx.buffer(reserve=10000*14*4,dynamic=True)
        self.va=ctx.vertex_array(self.prog,[(self.vbo,'3f 3f 4f 4f /i','a','b','tint','mode')])
        self.owned=[self.va,self.vbo,self.prog]
    def line(self,a,b,w=1.,alpha=1.,kind=0,occlude=0.,tone=None):
        tint=self.color if tone is None else tone
        self.marks.append((*a,*b,*tint,alpha,w,0,kind,occlude))
    def ring(self,a,r,w=1.6,alpha=1.,occlude=0.,dot=0.):
        self.marks.append((*a,*a,*self.color,alpha,r,w,1.,occlude))
        if dot:self.line(a,a,dot,alpha,3.,occlude)
    def arc(self,a,b,r,w,alpha,step=80):
        # Construct an orthogonal 3D circle around a bone axis in scene centimetres.
        axis=unit(b-a)
        x=unit(np.cross(axis,[0.,0.,1.] if abs(axis[2])<.96 else [0.,1.,0.]))
        y=unit(np.cross(axis,x))
        t=np.linspace(0.,2*pi,step+1)[:,None]
        pts=self.project(a+r*(np.cos(t)*x+np.sin(t)*y))
        for i,(u,v) in enumerate(zip(pts,pts[1:])):
            front=(u[2]+v[2])*.5<self.project(a)[2]
            self.line(u,v,w,alpha*(1 if front else .63),3.)
    def project(self,v):
        p=np.asarray(v)@self.camera[:,:3].T+self.camera[:,3]
        depth=p[...,3:4]
        if self.ortho:depth=200.+(p[...,2:3]+1.)/np.linalg.norm(self.camera[2,:3])
        return np.concatenate((p[...,:2]/p[...,3:4]*[960.,-540.]+[960.,540.],depth),axis=-1)
    def contact(self,p,foot,world,heel,toe):
        # All sole vertices are weighted entirely to the corresponding foot bone.
        mesh=data(actors[p.who])
        name='sole.'+('L' if foot==12 else 'R')
        idx=next(i for i,n in enumerate(mesh['mesh_names']) if n.endswith(name))
        lo,hi=mesh['vert_offsets'][idx:idx+2]
        verts=mesh['verts'][lo:hi]@world[:3,:3].T+world[:3,3]
        z=max(0.,float(verts[:,2].min()))
        weight=np.exp(-(verts[:,2]-z)*5.)
        center=np.average(verts,axis=0,weights=weight)
        center[2]=0.
        # A grounded mark follows the pressure centre while the sole rocks from heel to toe.
        g=self.project(center)
        weight=np.exp(-z*1.65)
        self.line(heel,toe,2.1,.9,2,6.)
        self.ring(heel,4.6,1.5,.98,6.,1.5)
        self.line(toe,toe,2.3,.98,0,6.)
        wide=54.+17.*weight
        for i in range(-8,8):
            self.line(g+[i*wide/8,0,0],g+[(i+1)*wide/8,0,0],1.18,(1.-abs(i+.5)/8)*(.1+.8*weight),3.)
        self.ring(g,3.6,1.65,.06+.89*weight)
    def floor(self):
        for y in (-22.,0.,22.):
            a,b=self.project(np.array([[-310.,y,0.],[310.,y,0.]]))
            self.line(a,b,.55,.23 if y==0 else .09,3.,tone=(.66,.74,.80))
        for x in np.arange(-260.,260.,12.):
            u,v=self.project(np.array([[x,-4.,0.],[x,4.,0.]]))
            self.line(u,v,.72,.26,3.,tone=(.66,.74,.80))
    def actor(self,p,cam,f):
        self.camera=cam
        self.ortho=p.who=='W'
        kid=p.who in 'BG'
        close=(26012<=f<26080 or self.ortho)
        self.color=(.33,.951,.844) if p.who in 'BY' else (1.,.478,.367)
        m=p.world@p.skin
        heads=np.einsum('ijk,ik->ij',m[:,:3,:3],p.r.h)+m[:,:3,3]
        tails=np.einsum('ijk,ik->ij',m[:,:3,:3],p.r.tail)+m[:,:3,3]
        h=self.project(heads)
        tip=self.project(tails)
        if 26117<=f<26278:
            if p.who=='B':self.floor()
            for j in (12,19):self.contact(p,j,m[j],h[j],tip[j])
        if not close:
            for a,b in [(1,2),(2,3),(3,4),(4,5),(6,7),(13,14),(6,13),
                        (10,11),(17,18),(10,17),(11,12),(18,19)]:
                self.line(h[a],h[b],2.5 if not kid else 3.4,.88,2)
            for k in [1,2,3,4,5,10,11,17,18]:
                self.ring(h[k],4.4,1.5,.92,dot=1.45)
            self.arc(heads[1],heads[2],15.7 if not kid else 13.,.66,.67)
            self.arc(heads[5]+(tails[5]-heads[5])*.72,tails[5],14.6 if not kid else 12.5,.61,.62)
        for wrist,start in [(9,27),(16,43)]:
            shoulder=wrist-2
            elbow=wrist-1
            if not close:
                for a,b in [(shoulder,elbow),(elbow,wrist)]:
                    self.line(h[a],h[b],3.35,.98,2,8.)
                self.ring(h[shoulder],7.,2.,.96,8.,2.8)
                self.ring(h[elbow],6.8,2.,.96,8.,2.55)
            else:
                self.line(h[elbow],h[wrist],4.4,.95,2,3.2)
            self.arc(heads[wrist],heads[elbow],3.3 if kid else 4.45,.98 if close else .73,.9)
            scale=1. if close else .56
            for i in range(start,start+15,3):
                self.line(h[wrist],h[i],1.05*scale,.68,0,2.1)
                for j in range(i,i+3):
                    endpoint=h[j+1] if j<i+2 else tip[j]
                    self.line(h[j],endpoint,1.8*scale,.94,0,1.06)
                for j in range(i,i+3):
                    if close:self.ring(h[j],4.7 if j==i else 3.55,1.65,.99,1.06)
                    else:self.line(h[j],h[j],1.79,.98,0,1.06)
                self.line(tip[i+2],tip[i+2],2.4*scale,.96,0,1.06)
            self.ring(h[wrist],10.6 if close else 6.25,2.,1.,3.1,3.4 if close else 2.35)
    def draw(self,lineup,f,token,focal):
        self.marks=[]
        for p,cam in lineup:self.actor(p,cam,f)
        if f<4000:
            point=self.project(token[:3,3])
            self.color=(.26,.815,.772)
            self.ring(point,8.6,1.65,.91,dot=1.5)
        self.ctx.enable_only(gl.BLEND)
        self.ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
        self.prog['geo'].value=0
        self.vbo.write(np.array(self.marks,'f4'))
        self.va.render(mode=gl.TRIANGLE_STRIP,vertices=4,instances=len(self.marks))
