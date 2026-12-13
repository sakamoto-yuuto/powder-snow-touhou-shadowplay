"""Dailies using the actual couture meshes and the project's GPU skin shader."""
import os
import sys
import subprocess
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/'look'),str(ROOT/'Telecast')]
from core import camera,project,at,V,mat,Rz,tr
import gpu
from race import run, twig


# The twig is a projected registration mark for the prop artist only.
preview="""#version 430
in vec2 uv;
out vec4 color;
uniform sampler2D plate;
uniform vec2 handle;
uniform vec2 tip;
uniform vec2 fork;
uniform float floorY;
float stroke(vec2 a,vec2 b){
    vec2 d=(b-a)*vec2(1.7778,1), p=(uv-a)*vec2(1.7778,1);
    float q=clamp(dot(d,p)/max(.0000001,dot(d,d)),0.,1.);
    return length(p-d*q);
}
void main(){
    vec4 u=texture(plate,uv);
    vec3 bg=vec3(.974,.965,.942)-.07*(1.-smoothstep(floorY-.001,floorY+.001,uv.y));
    float branch=min(stroke(handle,tip),stroke(mix(handle,tip,.69),fork));
    bg=mix(vec3(.43,.225,.10),bg,smoothstep(.002,.005,branch));
    vec3 ink=vec3(.075,.084,.099)+.295*u.r;
    color=vec4(mix(bg,ink,u.a),1.);
}
"""


class Camera:
    def __init__(self,width):
        self.w=width
        self.h=width*9//16
        self.g=gpu.GPU(self.w,self.h,4)
        self.prog,self.va=gpu.screenprogram(self.g.ctx,preview)

    def shoot(self,t,who,az=90,el=0):
        g=self.g
        p=run(t,who[0])
        single=len(who)==1
        mid=V(p.l[0],p.l[1],59.) if single else V(0,-1044,55.)
        width=245 if single else 359
        cam=camera(mid,az,el,width)
        g.begin()
        g.draw(p,cam)
        if not single:g.draw(run(t,who[1]),cam)
        tx=g.end("p")
        g.screen.use()
        g.ctx.enable_only(0)
        tx.use(0)
        self.prog["plate"].value=0
        self.prog["floorY"].value=1.-project(cam,mid-V(0,0,mid[-1]))[1] if el==0 else -1.
        for key,pt in zip(("handle","tip","fork"),((0,0,-6),(0,0,35),(7,0,33))):
            uv=project(cam,at(twig(p),pt))
            self.prog[key].value=(uv[0],1.-uv[1]) if who[0]=='G' else (-2.,-2.)
        self.va.render(vertices=3)
        return g.fetch()

    def make(self,output,cues,cols=0):
        ff=["ffmpeg","-nostdin","-y","-loglevel","error","-f","rawvideo","-framerate","120" if cols==-1 else "30",
            "-pixel_format","rgba","-video_size",f"{self.w}x{self.h}","-i","pipe:0","-an"]
        if cols>0:
            rows=(len(cues)+cols-1)//cols
            crop="" if len(cues[0][1])==2 else f"crop={self.h}:{self.h},"
            ff+=["-vf",f"vflip,{crop}tile={cols}x{rows}:padding=2:color=white","-frames:v","1","-q:v","2"]
        else:
            ff+=["-vf","vflip,tile=2x2" if cols==-1 else "vflip","-c:v","libx264","-threads","2","-crf","17","-pix_fmt","yuv420p","-preset","fast","-movflags","+faststart"]
        ff+=[str(HERE/output)]
        proc=subprocess.Popen(ff,stdin=subprocess.PIPE)
        print("ffmpeg",proc.pid,output,flush=True)
        try:
            for args in cues:
                proc.stdin.write(self.shoot(*args))
        finally:
            proc.stdin.close()
        assert proc.wait()==0
        print("complete",output,len(cues),flush=True)


def main(n):
    c=Camera(448)
    print("pid",os.getpid(),flush=True)
    c.make(n+"-run.jpg",[(start+i*.05,who,az,0) for start,who in ((434.25,"G"),(437.52,"B"))
                          for az in (90,180) for i in range(12)],6)
    c.make(n+"-turn.jpg",[(t,"G",0,4) for t in (435.18,435.39,435.55,435.73,435.89,436.1,436.43,437.44,
                             437.68,437.86,438.08,438.29,438.55,438.81,439.07,439.26,439.45,439.71,439.93,440.16)],5)
    c.make(n+"-last.jpg",[(t,"GB",0,18) for t in (441.68,441.87,442.01,442.33,442.8,443.4,444.25,444.54,
                           444.72,444.87,445.03,445.19,445.31,445.44,445.6,445.74,445.93,446.26)],3)
    c.make(n+"-lean.jpg",[(t,"B",az,0) for az in (75,0,170) for t in (441.86,442.05,442.34,445.21,445.41,445.73)],6)


if __name__=='__main__':
    main(sys.argv[1])
