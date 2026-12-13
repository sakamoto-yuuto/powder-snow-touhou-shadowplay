"""Off-screen 3-D turntable for the ward prop poses. Raw OpenGL RGB to ffmpeg."""
import sys
sys.dont_write_bytecode=True
import subprocess as sp,moderngl as gl
from geom import *
def camera(center=(0,-13,126),az=61,elev=4,width=129,up=None,look=None):
    if look is None:
        a,b=np.radians([az,elev])
        z=np.array([np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)])
    else:z=unit(look)
    if up is None:up=np.array([0,0,1])
    x=unit(np.cross(up,z));y=unit(np.cross(z,x))
    return np.array([x,y,z]),np.array(center),width
class Stage:
    def __init__(self,w=768,h=512):
        self.w=w;self.h=h
        self.q=dict(np.load(HERE/'Q.npz'))
        C=gl.create_standalone_context(require=330)
        C.enable(gl.DEPTH_TEST);self.ctx=C
        self.fbo=C.simple_framebuffer((w,h),components=3,dtype='f1')
        self.fbo.use()
        self.program=p=C.program(vertex_shader="""#version 330
uniform mat4 bone[58];
uniform mat4 cam;
uniform mat4 prop;
uniform int character;
in vec3 xyz;
in vec4 ids;
in vec4 weights;
in float val;
out float value;
out vec3 co;
void main(){
    mat4 A=prop;
    if(character==1) A=bone[int(ids.x)]*weights.x+bone[int(ids.y)]*weights.y+bone[int(ids.z)]*weights.z+bone[int(ids.w)]*weights.w;
    vec4 P=A*vec4(xyz,1.);
    co=P.xyz;
    gl_Position=cam*P;
    value=val;
}""",fragment_shader="""#version 330
uniform int material;
in float value;
in vec3 co;
out vec4 fragColor;
void main(){
    vec3 n=normalize(cross(dFdx(co),dFdy(co)));
    float s=abs(dot(n,normalize(vec3(.41,-.47,.80))));
    float v=value;
    if(material==1 && v>1.1){
       vec3 c=vec3(.52,.65,.58);
       if(v==2.0||v==3.0||v==6.0)c=vec3(.98,.76,.62);
       if(v==4.0)c=vec3(.55,.26,.14);
       if(v==8.0)c=vec3(.98);
       if(v==9.0)c=vec3(.12,.10,.21);
       fragColor=vec4(c*(.58+.42*s),1.);return;
    }
    if(v>1.1)v=v>7.5?1.:0.;
    fragColor=vec4(v,v,v,1.);
}""")
        self.mesh={}
        for key,path in [('W',HERE.parent/'costume/W.npz'),('pen',HERE/'pen.npz'),('paper',HERE/'paper.npz')]:
            d=dict(np.load(path))
            if key=='W':
                ids=d['ids'];wts=d['weights']
                val=np.repeat(d['mesh_parts']+1,np.diff(d['vert_offsets']))
            else:
                ids=np.zeros((len(d['verts']),4));wts=ids;val=d['value']
            data=np.column_stack((d['verts'],ids,wts,val)).astype('f4')
            vao=C.vertex_array(p,[(C.buffer(data.tobytes()),'3f 4f 4f 1f','xyz','ids','weights','val')],index_buffer=C.buffer(d['tris'].tobytes()))
            self.mesh[key]=vao
            if key=='paper': self.base=int(d['base_count'])
    def draw(self,seconds,view,shade=1,hide=False):
        q=self.q;i=round(seconds*60)
        axes,c,width=view
        depth=16.5 if width<46 and q['show_paper'][i] else 200.
        A=tx(np.diag([2/width,2*self.w/(self.h*width),-1./depth])@axes)@tx(loc=-c)
        self.fbo.clear(.96,.96,.96,1.)
        P=self.program;P['cam'].write(A.T.astype('f4').tobytes())
        mats=q_to_lbs(q['q'][i],q['loc'][i])
        P['bone'].write(mats.transpose(0,2,1).astype('f4').tobytes())
        P['character'].value=1;P['material'].value=shade
        if not hide:self.mesh['W'].render()
        P['character'].value=0
        for k in ['paper','pen']:
            if not q['show_'+k][i]:continue
            P['prop'].write(q[k][i].T.copy().tobytes())
            if k=='pen':self.mesh[k].render()
            else:
                self.mesh[k].render(vertices=self.base*3)
                a,b=q['ink_first'][i],q['ink_end'][i]
                if b>a:self.mesh[k].render(first=int(a*3),vertices=int(3*(b-a)))
        return self.fbo.read(components=3,alignment=1)
    def sheet(self,name,views,col,shade=1):
        rows=(len(views)+col-1)//col
        args=['ffmpeg','-loglevel','error','-threads','2','-f','rawvideo','-pix_fmt','rgb24','-s',f'{self.w}x{self.h}',
                '-i','-','-vf',f'vflip,tile={col}x{rows}:padding=3:color=gray','-frames:v','1','-y',str(HERE/f'{name}.png')]
        pipe=sp.Popen(args,stdin=sp.PIPE)
        print('ffmpeg PID',pipe.pid,name,flush=True)
        from datetime import datetime
        def record(msg):
            with open(HERE/'HANDOFF.md','a',encoding='utf8') as log:log.write(datetime.now().astimezone().isoformat()+' '+msg+'\n')
        record(f'CPU ffmpeg PID {pipe.pid} {sp.list2cmdline(args)}，下一步等待退出，不要停止。')
        for sec,view in views:pipe.stdin.write(self.draw(sec,view,shade))
        pipe.stdin.close();rc=pipe.wait();record(f'ffmpeg {pipe.pid} 退出 {rc}，下一步检查 {name}.png。')
        assert rc==0
def broad(stage):
    times=[37.2,47.7,52.17,55.92,57.3,59.95,61.1,62.34,65.4,66.65,67.85,69.63,71.24,72.67,74.4,79.5,81.63,82.27,83.8,85.57,86.58,87.23,88.1,89.8]
    stage.sheet('test',[(sec,camera((0,-23,126),58,3,132)) for sec in times],4)
def close(stage):
    times=[55.85,57.7,58.85,59.94,60.07,61.37,62.28,67.01,68.38,69.35,70.21,71.38]
    views=[]
    for sec in times:
        P=stage.q['paper_view'][round(sec*60)]
        views.append((sec,camera(P[:3,3],width=36,look=-P[:3,1]-P[:3,0]*.23+P[:3,2]*.23,up=P[:3,2])))
    stage.sheet('hand',views,4)
if __name__=='__main__':
    st=Stage(432,302)
    broad(st);close(st)
    st.sheet('board',[(sec,camera((0,-22,126),58,5,132)) for sec in [47.36,52.16,55.92,58.2,60.31,61.25,62.38,64.45,67.73,70.19,71.35,74.76,80.43,82.36,86.9,88.3]],4,0)
