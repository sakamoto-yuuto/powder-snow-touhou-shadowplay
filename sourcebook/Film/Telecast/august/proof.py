"""Silhouette tests. Draw only the characters in a local off-screen OpenGL context."""
from pathlib import Path
import sys,os,subprocess
import numpy as np
from wind import note
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/'look'),str(HERE.parent)]
from core import V,camera,project,at
from race import run, twig
from august import dress
import gpu

frag="""#version 430
in vec2 uv;
out vec4 color;
uniform sampler2D plate;
uniform vec2 a,b,d;
float line(vec2 a,vec2 b){
    vec2 u=(uv-a)*vec2(1.777778,1.),v=(b-a)*vec2(1.777778,1.);
    return length(u-v*clamp(dot(u,v)/max(dot(v,v),.000001),0.,1.));
}
void main(){
    vec4 c=texture(plate,uv);
    vec3 paper=vec3(.966,.953,.916);
    float twig=min(line(a,b),line(mix(a,b,.69),d));
    vec3 bg=mix(vec3(.46,.35,.23),paper,smoothstep(.002,.004,twig));
    color=vec4(mix(bg,mix(vec3(.051,.054,.066),paper,c.r),c.a),1.);
}"""
class Lens:
    def __init__(self,w):
        self.w=w; self.h=w*9//16
        self.g=gpu.GPU(w,self.h,4)
        self.prog,self.va=gpu.screenprogram(self.g.ctx,frag)
    def shoot(self,t,roles,az=0,el=0,kind='body'):
        p=run(t,roles[0])
        q=run(t,roles[1]) if len(roles)>1 else None
        mid=V(p.l[0],p.l[1],58.8)
        width=244
        if q is not None:mid=V(0,-1044,56.);width=342
        if kind=='near':mid=p.pt(3,[0,1,87.]);width=143.
        if kind=='cap':mid=p.pt(5,[0,-1,102.]);width=86.
        c=camera(mid,az,el,width)
        g=self.g
        g.begin()
        dress(g,p,c,t)
        if q is not None:dress(g,q,c,t)
        tx=g.end('p')
        g.screen.use()
        g.ctx.enable_only(0)
        tx.use(0)
        self.prog['plate'].value=0
        for key,val in [('a',[0,0,-6]),('b',[0,0,35]),('d',[8,0,31])]:
            u,v=project(c,at(twig(p),val))
            self.prog[key].value=(u,1.-v) if p.who=='G' else (-1.,-1.)
        self.va.render(vertices=3)
        return g.fetch()
    def export(self,name,cues,columns=0):
        cmd=['ffmpeg','-nostdin','-v','error','-y','-threads','1','-f','rawvideo','-pixel_format','rgba','-framerate','120','-video_size',f'{self.w}x{self.h}','-i','-','-an','-filter_threads','1']
        if columns:
            shape=f'{columns}x{len(cues)//columns}'
            crop='' if len(cues[0][1])==2 else f'crop={self.h}:{self.h},'
            cmd+=['-vf',f'vflip,{crop}tile={shape}:padding=2:color=white','-frames:v','1','-q:v','2','-threads','1']
        else:cmd+=['-vf','vflip,tile=2x2','-c:v','libx264','-threads','2','-crf','15','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart']
        name=str(HERE/name)
        proc=subprocess.Popen(cmd+[name],stdin=subprocess.PIPE)
        note(f'ffmpeg PID{proc.pid} {name} {len(cues)} 次摄影，proof.log。请等生成。')
        try:
            for cue in cues:proc.stdin.write(self.shoot(*cue))
        finally:
            proc.stdin.close()
            ret=proc.wait()
        assert ret==0
        note(f'{name} FFmpeg PID{proc.pid} exit{ret}，下步复查。')
def main(prefix,which):
    note(f'PID{os.getpid()} python -B proof.py {prefix} {which}，日志 proof.log。')
    c=Lens(576 if which!='movie' else 640)
    if which in ('all','cap'):
        c.export(prefix+'-cap.jpg',[(t,'B',az,el,'cap') for t in (437.51,438.43,442.23) for az,el in ((0,0),(52,6),(97,4),(180,0),(0,28))],5)
    if which in ('all','hair'):
        c.export(prefix+'-hair.jpg',[(t,'G',az,el,'near') for t in [434.25,435.69,436.36,438.17,439.43,440.42] for az,el in ((0,4),(90,0),(180,0),(-90,12))],4)
    if which in ('all','turn'):
        times=[433.35,434.25,435.32,435.62,435.80,436.04,436.28,436.63,437.31,437.83,438.07,438.29,438.63,438.94,439.29,439.57,439.84,440.16,440.86,441.80]
        c.export(prefix+'-turn.jpg',[(t,'G',0,4) for t in times],5)
    if which in ('all','pair'):
        c.export(prefix+'-pair.jpg',[(t,'GB',0,20) for t in (441.93,442.12,442.58,443.57,444.34,444.73,444.91,445.09,445.23,445.46,445.71,446.25)],3)
    if which=='movie':
        cues=[]
        for t in 434.75+np.arange(204)/30:
            cues.extend([(t,'G',0,4),(t,'G',92,0),(t,'G',180,2),(t,'B',53,5)])
        c.export(prefix+'-turns.mp4',cues)
    note(f'PID{os.getpid()} 所有预设实拍已完成，即将退出。下步观察。')
if __name__=='__main__':main(*sys.argv[1:])
