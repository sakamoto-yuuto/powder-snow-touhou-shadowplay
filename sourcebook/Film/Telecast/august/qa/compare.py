"""Extract four paired camera reads for the silhouette hand audit."""
import sys,os,subprocess
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'look'),str(HERE.parent)]
from wind import note
from race import run,twig
from august import dress
from tvhill import shoot,sycamore
from core import load,actors,project
from fixtures import getprop
import gpu
frag="""#version 430
in vec2 uv;
out vec4 color;
uniform sampler2D plate;
void main(){
    vec4 c=texture(plate,uv);
    vec3 paper=vec3(.969,.953,.918);
    vec3 ink=mix(vec3(.06,.07,.089),paper,c.r);
    if(abs(c.g-28./32.)<.01)ink=vec3(.14,.67,.84);
    if(abs(c.g-29./32.)<.01)ink=vec3(.94,.40,.062);
    color=vec4(mix(paper,ink,c.a),1.);
}"""
if __name__=='__main__':
    g=gpu.GPU(896,504,1)
    note(f'PID{os.getpid()} python -B qa/compare.py。qa/compare.log，叠加可见手部定位色。')
    for role in 'GB':
        d=load(actors[role]+'.npz')
        d['mesh_parts'][25:31]=28;d['mesh_parts'][31:37]=29
        g.model[role]=gpu.Mesh(g,role,d)
        del d
    prog,va=gpu.screenprogram(g.ctx,frag)
    cmd=['ffmpeg','-v','error','-nostdin','-y','-threads','1','-f','rawvideo','-pixel_format','rgba','-video_size','896x504','-i','-','-filter_threads','1','-vf','vflip,crop=596:504,tile=4x2:padding=2:color=white','-frames:v','1','-q:v','2','-threads','1',str(HERE/'qa/hands.jpg')]
    ff=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    note(f'PID{ff.pid} FFmpeg 校验拼图，下一步看前后差。')
    try:
        for added in (False,True):
            for t in (444.3,444.73333333333335,445.25,446.):
                p,q=run(t,'G'),run(t,'B')
                c=shoot(t)
                # A centred crop of the film projection; optics and pose unchanged.
                mid=(project(c,p.pt(3))+project(c,q.pt(3)))*.5
                zoom=1.52+(t-444.3)*.46
                c[0]=(c[0]-(2*mid[0]-1)*c[3])*zoom
                c[1]=(c[1]-(1.-2*mid[1]-.18/zoom)*c[3])*zoom
                g.begin()
                for v in (q,p):
                    if added:dress(g,v,c,t)
                    else:g.draw(v,c,.8)
                getprop(g,'august.stick',sycamore).hard(c@twig(p),t)
                g.end('test').use(0);g.screen.use();g.ctx.enable_only(0)
                prog['plate'].value=0;va.render(vertices=3)
                ff.stdin.write(g.fetch())
    finally:
        ff.stdin.close();ret=ff.wait()
    assert ret==0
    note(f'qa/hands.jpg 完成，ffmpeg PID{ff.pid} exit0，下步检查。')
