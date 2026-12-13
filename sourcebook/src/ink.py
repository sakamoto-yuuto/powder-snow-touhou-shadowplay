"""Render monochrome proofs from the same meshes as the portfolio. No image thresholds."""
import bpy,sys
from pathlib import Path
home=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(home/'src'))
import beauty as studio
ed=studio.ed
sc=ed.sc
s=studio.s
inks=home/'Review'/'Ink'
inks.mkdir(exist_ok=True,parents=True)
mat=bpy.data.materials.new('Paper cut')
if not mat.node_tree:mat.use_nodes=True
nt=mat.node_tree
em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(0,0,0,1)
nt.links.new(em.outputs[0],nt.nodes.get('Material Output').inputs['Surface'])
bpy.context.view_layer.material_override=mat
tree=sc.world.node_tree
for n in tree.nodes:
 if n.type=='BACKGROUND':
  for link in list(n.inputs[0].links):tree.links.remove(link)
  n.inputs[0].default_value=(1,1,1,1);n.inputs[1].default_value=1.3
sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=False
sc.cycles.max_bounces=0
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='BW'
sc.render.image_settings.compression=50
sc.render.image_settings.color_depth='8'
if 'measure' in sys.argv:
 from triptych import sheets
 out=home/'Tests'/'figure'/sys.argv[-1]/'mask'
 out.mkdir(parents=True,exist_ok=True)
 sheets(ed,s,str(out),6)
for i in [] if 'measure' in sys.argv else [0,6,12,18]+[i for i in range(24) if i%6]:
 for view in ['face','full']:
  name=f'Review/Ink/{view}-{i:02d}.png'
  if (home/name).exists() and 'redo' not in sys.argv:continue
  ed.orbit(view,i)
  s.render(name,8)
