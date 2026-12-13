"""Save selected world-space snapshots for a CPU contact sheet."""
import sys,os,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe import *
log(('PID',os.getpid(),'snap',ver))
bpy.ops.wm.open_mainfile(filepath=str(base/(ver+'.blend')),load_ui=False,use_scripts=False)
s=bpy.context.scene
for t in (0,21,47,62,78,108):
    s.frame_set(t)
    check(s.objects['Y.Fingers.L'],ver+'-'+str(t),list(s.objects['Vocal / grip origin'].children))
