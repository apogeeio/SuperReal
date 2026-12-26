"""Render with the packed materials, including the camera JPEG encode/decode."""
import os,sys,bpy
root=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,root)
from optics import write
out=os.path.join(root,"rerender")
os.makedirs(out,exist_ok=True)
scene=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['final']
for tag in args:
 if tag not in ('final','offset'):
  raise ValueError('Expected final or offset')
 prefix='01' if tag=='final' else '02'
 scene.camera=next(c for c in scene.objects if c.type=='CAMERA' and c.name.startswith(prefix))
 scene.cycles.samples=84 if tag=='final' else 64
 write(scene,out,tag)
