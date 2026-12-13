"""Compare measured ModelSheets strokes with horizontal cuts from fit.py; units are cm."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'
from pathlib import Path
import json,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parent
tag=sys.argv[1] if len(sys.argv)>1 else 'E'
model=json.loads((root/f'{tag}-fit.json').read_text(encoding='utf-8'))
out={}
# Eye line to heel datum of the two full-sheet drawings, ~888 px = 148.47 cm.
K=5.984
paper=Image.new('RGB',(1440,1050),'#F6F5F2')
draw=ImageDraw.Draw(paper)
ink='#262D42'
weak='#596078'
orange='#C65D43'
teal='#007F84'
def label(x,y,s,size=21,color=ink,bold=False,anchor='la'):
    font=ImageFont.truetype('local-fonts/msyh'+('bd' if bold else '')+'.ttc',size)
    draw.text((x,y),s,font=font,fill=color,anchor=anchor)
label(54,28,'舞台站姿与设定稿的腿部轮廓',35,ink,True)
label(54,87,'正视与侧视取相同的 20 个高度。横向半宽按左右平均，侧面仅比较从最前到最后的长度。',21,weak)
for c,(role,name,cx,cy,foot,title) in enumerate((('Y','Yuki',327,766,996,'森川由绮'),
                                              ('R','Rina',335,764,1000,'绪方理奈'))):
    ref=np.array(Image.open(root.parent.parent/'ModelSheets'/(name+'.png')).convert('RGB'))
    limits=model[role]['basis']['limits']
    heights=[int(v) for v in limits]
    sheet=[]
    for z in heights:
        row=ref[round(foot-z*K),:,:]
        a,b=[np.flatnonzero(row[x-99:x+99].min(axis=1)<216)-99 for x in (cx,cy)]
        sheet.append([(a[a>=0].min()-a[a<0].max())/(2*K),
                      (a.max()-a.min())/(2*K),(b.max()-b.min())/K])
    sheet=np.array(sheet)
    metrics={}
    x0=48+699*c
    draw.rounded_rectangle((x0,150,x0+643,929),radius=18,fill='white')
    label(x0+25,169,title,25,ink,True)
    for p,(pose,title2,color) in enumerate((('basis','基础站姿',orange),('display','收腿站姿',teal))):
        pr=np.array(list(model[role][pose]['limits'].values()))
        dist=np.abs(pr[:,:2]-sheet[:,:2])
        depth=np.abs(pr[:,3]-pr[:,2]-sheet[:,2])
        metrics[pose]={'mean_front_cm':round(float(dist.mean()),4),
            'mean_depth_cm':round(float(depth.mean()),4),
            'maximum_front_cm':round(float(dist.max()),4),
            'z_at_greatest_front_error':heights[int(dist.argmax()//2)],
            'front_cm_by_height':{z:list(np.round(err,3)) for z,err in zip(heights,dist)}}
        x0p=x0+168+305*p
        y0=771
        factor=8.5
        label(x0p,230,title2,22,color,True,'ma')
        for z in (0,10,20,30,40,50,60):
            yy=y0-z*factor
            draw.line((x0p-103,yy,x0p+103,yy),fill='#DEDFE6')
            if p==0:
                label(x0p-112,yy,str(z),14,weak,False,'rm')
        for vec,col,wd in [(pr,color,3),(sheet,ink,1)]:
            for edge in (0,1):
                for s in (-1,1):
                    pts=[(round(x0p+s*factor*d[edge]),round(y0-z*factor)) for z,d in zip(heights,vec)]
                    draw.line(pts,fill=col,width=wd)
                    if wd==1:
                        for xx,yy in pts:
                            draw.ellipse((xx-1.4,yy-1.4,xx+1.4,yy+1.4),fill=col)
        label(x0p,806,'正面  %.2f cm'%dist.mean(),22,color,True,'ma')
        label(x0p,847,'侧面  %.2f cm'%depth.mean(),19,weak,False,'ma')
    out[role]=metrics
    print(role,{p:(m['mean_front_cm'],m['mean_depth_cm'],m['maximum_front_cm']) for p,m in metrics.items()})
label(52,951,'黑点为设定线，彩线为网格投影。下方数值是平均绝对偏差。每厘米约 6 像素。',20,ink)
label(52,989,'同一组设定图用于调整与复核。发丝、裙摆、内部明暗与鞋底接触单独检查。',18,weak)
(root/f'{tag}-error.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf-8')
paper.save(root/f'{tag}-compare.png')
