"""Continue a separated-track print as soon as the matching picture and its receipt are complete."""
from unit import *
from retag import tag
from assemble import master,dest
import argparse
def release(ed,wait):
    pic=output(ed,'plate');ink=output(ed,'type');w,h,n,_=props(ed)
    journal('ready for negative',ed,pic)
    stop=time.monotonic()+wait
    while not (pic.exists() and dbfile(pic).exists()):
        if time.monotonic()>stop:raise TimeoutError(ed+' picture is missing')
        time.sleep(6)
    # negative.py writes the validated receipt last and only its own part files are removed.
    tag(ed)
    if not existing(ink,frames=n,width=w,start=0,end=n,voices_sha=sha(ROOT/'Dialogue/voices.json')):
        space(ink.parent,8.5 if w==1920 else 20)
        launch('ink.py',[ed],HERE/('type-'+ed+'.log'))
    journal('layer set available',ed,ink)
    master(ed)
    journal('to proof',ed,dest(ed))
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('edition',choices=EDITIONS)
    cli.add_argument('--wait',type=int,default=0)
    a=cli.parse_args();release(a.edition,a.wait)
