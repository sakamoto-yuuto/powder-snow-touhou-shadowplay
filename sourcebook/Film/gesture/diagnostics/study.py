from make import *
from gpu import GPU
import inspect,subprocess as sp
code=inspect.getsource(catch)
def test(width,back,el,pole,ypos,reach_z=118):
    txt=code.replace("w=play(u,(0,47),(.61,44),(1,42.8))","w="+str(width)+"-2.5*u")
    txt=txt.replace("-34-3.5*lift",str(back)+"-1.7*lift").replace("111+12*lift",str(reach_z-9)+"+9*lift")
    txt=txt.replace("[s*43,-6,87]",f"[s*50,-40,{pole}]").replace("el=46+9*lift","el="+str(el))
    txt=txt.replace(".462-.11*lift+.022*cup",str(ypos)+"-.08*lift+.009*cup").replace("far=2214","far=2213")
    txt=txt.replace('11.4-9.48*follow+.24*cup','10.7-8.1*follow+.23*cup').replace('.41+.24*lift','.35+.18*lift')
    d=dict(globals());exec(txt,d)
    return d['catch']
gpu=GPU(400,225,samples=4)
args=['ffmpeg','-loglevel','error','-threads','2','-f','rawvideo','-pix_fmt','gray','-s','400x225','-r','15','-i','-','-y','-vf','vflip,tile=4x5:padding=3:color=gray','-frames:v','1','study.png']
f=sp.Popen(args,stdin=sp.PIPE)
log(f'ffmpeg PID {f.pid} 接试构图 GPU 原始帧，勿停。')
for setting in [(44,-25,-7,105,.36),(43,-25,-12,103,.36),(43,-26,-9,102,.36),(42,-26,-16,98,.36),(43,-28,-9,102,.36)]:
    print(setting)
    func=test(*setting)
    for t in [0,.25,.58,.99]:
        p,c,uv=func(t)
        print(t,project(c,p.pt(8)).round(2),project(c,p.pt(9)).round(2))
        gpu.begin();gpu.raster.clear(1.,1.,1.,1.,depth=1.)
        gpu.draw(p,c)
        gpu.end('result')
        f.stdin.write(gpu.target('result')[1].read(components=1,alignment=1))
f.stdin.close();rc=f.wait()
log(f'ffmpeg PID {f.pid} 退出 {rc}。下一步核歌词净区。')
