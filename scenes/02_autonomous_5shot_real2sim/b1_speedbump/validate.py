"""Read-only structural checks for the delivered packed scene."""
import bpy, numpy as np
sc=bpy.context.scene
assert (sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage)==(1440,1080,100)
assert len([o for o in sc.objects if o.type=='CAMERA'])==2
assert sc.camera.name.startswith("01")
assert sc.compositing_node_group
files=[im for im in bpy.data.images if im.source=='FILE']
assert len(files)==8
for im in files:
 print('packed',im.name, im.size[:])
 assert im.packed_file and im.size[0]>0
for o in sc.objects:
 if o.type!='MESH':continue
 m=o.data
 verts=np.empty(3*len(m.vertices),dtype=np.float32)
 m.vertices.foreach_get('co',verts)
 assert np.isfinite(verts).all()
 verts=verts.reshape((-1,3))
 print(o.name,len(m.polygons),verts.min(0),verts.max(0))
 if o.name.startswith("Hump"):
  # Each edge is shared by two faces in the solid road hump.
  idx=np.empty(len(m.loops),dtype=np.int32)
  m.loops.foreach_get('edge_index',idx)
  assert (np.bincount(idx)==2).all()
  assert np.all((verts[:,2] < .09) & (verts[:,2] >= -.01))
  assert len(m.uv_layers)==1 and m.uv_layers.active
  print('Surface z at mid-span',verts[(np.abs(verts[:,1]-.65)<.01),2].max())
print('Packed scene OK')
