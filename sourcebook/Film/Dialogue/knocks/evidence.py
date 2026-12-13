from pair import *
from PIL import Image,ImageDraw,ImageFont
A=raw(ta);B=raw(tb)
x=filt(A.mean(1));y=filt(B.mean(1))
result=[]
w=1260;h=745
img=Image.new('RGB',(w,h),'#fafaf9')
draw=ImageDraw.Draw(img)
def font(sz):
    return ImageFont.truetype('local-fonts/arial.ttf',sz)
draw.text((32,21),'TV audio   /   same waveform, 206.940 seconds apart',font=font(30),fill='#141b28')
draw.text((32,64),'Mid channel, 360–3800 Hz     ·     source AAC, 48 kHz     ·     correlation in shaded 5 ms windows',font=font(20),fill='#455467')
draw.text((35,115),'02:47',font=font(22),fill='#00659f')
draw.text((35,150),'06:14',font=font(22),fill='#c94c00')
for u,color,v in [(x,'#00659f',127),(y,'#c94c00',164)]:
    draw.line([(128+k,v-np.max(np.abs(part))*58) for k,part in enumerate(np.array_split(u[4800:33600],1080))],fill=color,width=2)
    draw.line([(128+k,v+np.max(np.abs(part))*58) for k,part in enumerate(np.array_split(u[4800:33600],1080))],fill=color,width=2)
for i,t in enumerate([.155,.350,.545]):
    st=round(t*sr)
    dt=round(.005*sr)
    p=st+np.argmax(abs(x[st:st+dt])+abs(y[st:st+dt]))
    q=float(norm(x[st:st+dt],y[st:st+dt]))
    peaks=[round(float(z+p/sr),6) for z in [ta,tb]]
    anchor=[round(z+t,6) for z in [ta,tb]]
    result.append(dict(peak=peaks,window=anchor,correlation=q))
    y0=281+157*i
    draw.rectangle((340,y0-58,527,y0+58),fill='#e4e6e7')
    for u,color in [(x,'#00659f'),(y,'#c94c00')]:
        draw.line([(152+k*.78,y0-v*106) for k,v in enumerate(u[st-dt:st+dt*4])],fill=color,width=2)
    draw.text((34,y0-36),f'{anchor[0]:.3f} s',font=font(19),fill='#00659f')
    draw.text((34,y0+4),f'{anchor[1]:.3f} s',font=font(19),fill='#c94c00')
    draw.text((1105,y0-15),f'r = {q:.3f}',font=font(22),fill='#222936')
    draw.line((153,y0+64,1088,y0+64),fill='#acb4c0')
for i in range(6):
    draw.text((144+i*187,671),str(-5+5*i)+' ms',font=font(17),fill='#414e60')
img.save(base/'paired.png')
(base/'metrics.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(result)
