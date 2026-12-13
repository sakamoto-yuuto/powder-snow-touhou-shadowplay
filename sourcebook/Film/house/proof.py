"""Raw depth-tested views rendered from the actual NPZ buffers through look.gpu."""
import sys,zlib,struct
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'look'))
from gpu import *
shots={
 # target, azimuth, elevation, width at target, distance, hide, cast
 'hall':((0,-91,180),0,-5.4,2100,2320,[1,3,4,14],'YRTp'),
 'reverse':((0,-1180,94),180,-9,555,830,[14],'T'),
 'vacant':((0,-1008,77),180,-11,1110,1350,[11,12,13,14],'T'),
 'crane':((-65,-484,41),-21,-49,3000,2860,[4,5,6,14],'YRTp'),
 'oculus':((0,-60,223),-16,18,975,658,[3,4,8,11,14,15],'YRp'),
 'duet':((0,-35,106),-12,-4,705,862,[3,4,5,6,8,11,14],'YRp'),
 'stage':((0,-90,202),1,-5,1750,1680,[14],'YRp'),
 'balcony':((0,-1180,182),173,-5,1530,1580,[5,6],'T'),
 'rear':((0,-105,170),-4.0,-2.1,1640,1660,[3,4,14,15],'YRTp'),
 'duoside':((-10,-33,168),-27,4,1175,846,[3,4,6,8,11,14,15],'YRp'),
 'stalls':((0,-261,148),-1,-3,1350,2240,[3,4,5,6,14,15],'YRp'),
 'witness':((0,-91,156),-4.25,-1.92,1975,2180,[3,4,14,15],'YRTp'),
 'overlook':((0,-93,120),0,-7.8,2120,2270,[1,3,4,14,15],'YRTp'),
 'glance':((0,-38,125),-2.10,-2,874,1310,[2,3,4,5,6,14,15],'YRTp'),
 'bare':((0,-90,94),0,-2.25,1530,2200,[3,4,5,6,11,12,13,14,15],''),
}
def mask(parts):return sum(1<<i for i in parts)
def save(path,dev):
    def block(tag,data):
        return struct.pack('!I',len(data))+tag+data+struct.pack('!I',zlib.crc32(tag+data))
    width,height=dev.size
    header=struct.pack('!2I5B',width,height,8,0,0,0,0)
    raw=dev.target('proof')[1].read(components=1,alignment=1)
    raster=b''.join(b'\0'+raw[i*width:(i+1)*width] for i in reversed(range(height)))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+block(b'IHDR',header)+block(b'IDAT',zlib.compress(raster))+block(b'IEND',b''))
def actors_at(dev,cast,c):
    if 'p' in cast:
        dev.objdraw('piano',c,127.,m=mat(Rz(-90),(-97,126,0)),inv=True,hide=2)
    for who,x,yaw in [('Y',-49,-16),('R',55,22)]:
        if who in cast:
            m=data('grip/'+who)
            a=Pose(who,m['q'])
            a.world=mat(Rz(yaw),(x,-55,0))
            dev.draw(a,c)
            dev.objdraw('mic',c,127.,m=a.world@m['mic'],inv=True)
    if 'T' in cast:
        idle=data('walk/idle')
        b=Pose('T',idle['q'][70],idle['loc'][70])
        b.world=mat(Rz(179),(0,-1180,0))
        dev.draw(b,c)
def proof(mode):
    dev=GPU(864,486,4)
    # For black-background blocking only, draw the film cast in reversed ink.
    dev.person=dev.ctx.program(vertex_shader=source('mesh.vert'),fragment_shader=source('mesh.frag').replace('frag=vec4(q,','frag=vec4(1.-q,'))
    for name,(target,az,el,width,distance,hide,cast) in shots.items():
        if mode and name not in mode:continue
        c=camera(target,az=az,el=el,width=width,dist=distance)
        dev.begin()
        dev.objdraw('theatre',c,127.,hide=mask(hide))
        actors_at(dev,cast,c)
        dev.end('proof')
        save(here/(name+'.png'),dev)
        print(name,'mask',mask(hide),'cast',cast)
if __name__=='__main__':proof(sys.argv[1:])
