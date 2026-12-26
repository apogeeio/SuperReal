"""Validate packed resources, render two off-axis inspection views."""
from pathlib import Path
import bpy
root=Path(__file__).resolve().parent
s=bpy.context.scene
print('Scene:',s.name,' Camera:',s.camera.name,'format:',s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)
print('Meshes:',len(bpy.data.meshes),' triangles:',sum(len(m.loop_triangles) for m in bpy.data.meshes))
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage)==(1080,1440,100)
tex=[i for i in bpy.data.images if i.source=='FILE']
print('Textures:',len(tex),' packed:',sum(i.packed_file is not None for i in tex))
assert all(i.packed_file is not None for i in tex)
for n,c in [('side','02 | Oblique'),('detail','03 | Kerb')]:
    s.camera=bpy.data.objects[c]
    s.render.filepath=str(root/(n+'_cycles.png'))
    bpy.ops.render.render(write_still=True)
