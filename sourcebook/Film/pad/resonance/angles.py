"""Art review sheets comparing the palm as seen by the actual shot camera."""
from preview import *
from performance import solve
from PIL import ImageDraw
def choose(title,times,opts):
    q=pack()
    R,G=one(q)
    g=GPU(512,288,2)
    film=show.Film(g)
    sheet=Image.new('RGB',(len(times)*272,len(opts)*174),(20,20,20))
    ink=ImageDraw.Draw(sheet)
    idx=np.array([at(sec) for sec in times])
    for row,option in enumerate(opts):
        tmpR=R.copy()
        goals=[]
        for j in (9,16):
            P=coord(G,j)
            r=rot(P);xyz=points(P)
            if title=='release':
                roll=option[0] if j==9 else option[1]
                r[idx]=r[idx]@euler(0,roll,0)
            elif title=='ink' and j==16:
                plane=rot(q['paper'][fr[idx]]);tip=points(q['pen'][fr[idx]])
                turn=plane@euler(0,option[0],0)@plane.swapaxes(1,2)
                r[idx]=turn@r[idx]
                xyz[idx]=tip-mul(r[idx],nib_local)
                q['pen'][fr[idx]]=tx(r[idx],xyz[idx])@pen_local
            elif title=='marker' and j==16:
                p=q['pen'][fr[idx]]
                r[idx]=rot(p)@euler(0,0,option[0])@rot(pen_local).T
                xyz[idx]=points(p)-mul(r[idx],nib_local)
                # Clip roll is frozen during pick-up.
                for i in idx[t[idx]>60.]:
                    q['pen'][fr[i]]=tx(r[i],xyz[i])@pen_local
            goals.append((xyz,r))
        if title in ('ink','marker'):
            for b in (52,55):
                for c,v in enumerate((.8,1.,.52)):
                    tmpR[idx,b+c]=tmpR[idx,b+c]@euler(option[1]*v,0,0)
        stats=solve(tmpR,G,goals)
        q['q'][fr[idx]]=rots(tmpR)[idx]
        use(q)
        for x,i in enumerate(idx):
            im=frame(g,film,start+i).resize((272,153),Image.Resampling.LANCZOS)
            sheet.paste(im,(272*x,row*174))
            ink.text((x*272+3,row*174+154),f'{t[i]:.2f}s  {option}  wrist {stats[0,i,2]:.1f}/{stats[1,i,2]:.1f}',fill='white')
    sheet.save(title+'.jpg',quality=94)
    log(f'{title}.jpg 共 {len(opts)} 套备选旋转的实拍，下一步逐行挑选。')
if __name__=='__main__':
    startlog()
    choose('release',[74.41,74.86,75.42,75.95,76.43],[(0,0),(18,18),(40,34),(65,55),(-16,-25),(-37,-45),(-55,-64)])
    choose('ink',[57.46,58.71,60.1,68.37,70.16],[(0,0),(0,15),(15,24),(-10,24),(-18,25),(23,15)])
    choose('marker',[55.91,56.19,72.82,73.11,73.23],[(0,0),(0,22),(22,22),(42,20),(-24,22),(-52,20),(-72,20)])
    log('角度对照生成结束，无遗留进程。')
