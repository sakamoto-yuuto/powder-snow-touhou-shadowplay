"""One small drawing per captured frame, in time order. Diagnostic stick figures only."""
from build import *
from studies import Image,paint
from gather import log
def frames():
    out=P/'proof'/'frames'
    out.mkdir(exist_ok=True)
    docs=json.loads((P/'clips.json').read_text(encoding='utf8'))
    total=0
    for d in docs:
        slug=d['id']
        g=rig('Y')
        with np.load(P/'clips'/(slug+'.npz')) as a:
            q=a['Y'];h,m=decode(g,q.astype(float),a['Y_loc'].astype(float))
            points=proxy(g,h,m)
        n=len(q);w,h=99,145
        cols=15;rows=(n+cols-1)//cols
        im=Image.new('RGB',(cols*w,rows*h),'#faf8f4')
        angle=.28 if slug in ['pirouette','unfurl','fold','jete','balance','arabesque','glance'] else 1.20
        for j in range(n):
            y,x=divmod(j,cols)
            center=points['pelvis'][j]*[1,1,0]
            pose={k:v[j]-center for k,v in points.items()}
            paint(im,(x*w,y*h,w,h),pose,str(j),angle)
        im.save(out/(slug+'.png'))
        total+=n
        log(f'proof/frames/{slug}.png 逐帧关节图 {n} 帧，合计 {total} 帧。')
    log(f'完成逐帧图 {total} 个 Y 帧，R 可读各段预览，下一步核对指标。')
if __name__=='__main__':
    log(f'PID {os.getpid()} python frame_proof.py > frames.log 生成逐帧关节图，不触及场景。')
    frames()
