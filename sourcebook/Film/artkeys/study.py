from proof import *
def contact():
    im=Image.new('L',(4*444,3*296),246)
    for i,view in enumerate([(-414,275,153),(-320,330,172),(-245,440,184),(-155,395,153),(-504,90,302),(-458,269,309),(-372,362,290),(-260,440,293),(-420,190,72),(-380,298,81),(-216,325,75),(288,370,116)]):
        p=proof('angle%02d'%i,view,(0,-85,81),440,px=444,py=296,ss=1)
        im.paste(p,(i%4*444,i//4*296))
    im.save(here/'proofs'/'angles.png')
contact()
