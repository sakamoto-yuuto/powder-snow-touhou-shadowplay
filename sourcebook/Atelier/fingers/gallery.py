"""Plot saved mesh snapshots, without a GPU."""
from render import *
import json
tag=sys.argv[1]
metrics=json.loads((base/(tag+'-sweep1.json')).read_text())['summary']
W,H=1740,1340
im=Image.new('RGB',(W,H),'#F6F4F1')
d=ImageDraw.Draw(im)
ink='#232D43'; dim='#6C7182'; rose='#A34765'
def text(x,y,s,size=23,fg=ink,b=False,anchor='la'):
    f=ImageFont.truetype('local-fonts/msyh'+('bd' if b else '')+'.ttc',size)
    d.text((x,y),s,font=f,anchor=anchor,fill=fg)
text(48,27,'握麦   /   掌弓与五指的配合',36,ink,True)
text(1690,38,'ATELIER     /     60 Hz     /     BLENDER  5.2.2',20,dim,True,'ra')
for i,(t,caption) in enumerate([(0,'自然放松'),(47,'话筒就位'),(78,'合拢五指')]):
    x=45+554*i
    data=dict(np.load(base/(tag+'-'+str(t)+'.npz')))
    if t==0:
        keep=data['rgb'][:,0]>.65
        data['rgb']=data['rgb'][keep]; data['tri']=data['tri'][keep]
    patch=pic(data,-109,-12,False,24.7,(25.7,-3.2,78.8),(537,512),60.)
    im.paste(patch,(x,99))
    text(x+10,623,f'F{t:03d}',22,rose,True)
    text(x+96,620,caption,24,ink,True)
for j,(t,a,p,h,capt) in enumerate([(78,34,-31,True,'手背与掌指关节'),(108,-73,-34,False,'提起话筒')]):
    data=dict(np.load(base/(tag+'-'+str(t)+'.npz')))
    x=45+j*832
    patch=pic(data,a,p,h,19.8,(25.7,-3.,78.55 if not j else 82.7),(813,485),54.)
    im.paste(patch,(x,691))
    text(x+10,1193,f'F{t:03d}',22,rose,True)
    text(x+96,1190,capt,24,ink,True)
d.line((45,1253,1689,1253),fill='#C8C7CA',width=2)
text(47,1270,f"四指、拇指与掌面共用一张网格。重开工程抽检 {metrics['samples']} 个时点，理想杆面与手部最小间隙约 {metrics['min_gap_mm']:.2f} mm。",23,dim)
im.save(base/(tag+'.png'))
print('gallery PID',os.getpid(),tag)
