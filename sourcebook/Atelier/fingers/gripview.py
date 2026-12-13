from render import *
def gripview(tag):
    data=dict(np.load(base/(tag+'.npz')))
    image=Image.new('RGB',(1344,840),'white')
    for i,(ang,pit) in enumerate([(-28,-44),(-126,9),(33,-24),(157,25)]):
        img=pic(data,ang,pit,i>1,18.,(26.1,-2.15,78.48),(672,420),52)
        image.paste(img,(i%2*672,i//2*420))
    image.save(base/(tag+'.png'))

if __name__=='__main__':
    print('PID',os.getpid())
    gripview(sys.argv[1])
