"""Audit and re-render an existing Blender scene without any external textures."""
from pathlib import Path
import json, bpy
from math import degrees
from mathutils import Vector
scene=bpy.context.scene
root=Path(bpy.data.filepath).parent
(root/'work').mkdir(exist_ok=True)
audit={'blender':bpy.app.version_string,'resolution':[scene.render.resolution_x,scene.render.resolution_y], 'samples':scene.cycles.samples, 'active_view':scene.camera.name, 'objects':len(scene.objects),'cameras':{},'packed_images':[], 'meshes':len(bpy.data.meshes),'vertices':sum(len(m.vertices) for m in bpy.data.meshes),'faces':sum(len(m.polygons) for m in bpy.data.meshes)}
axis=Vector((0,0,-1))
def direction(o):
    return o.matrix_world.to_quaternion() @ axis
for o in scene.objects:
    if o.type=='CAMERA':
        audit['cameras'][o.name]={'location_m':list(o.matrix_world.translation*scene.unit_settings.scale_length),'optical_axis':list(direction(o)),'angle_to_main_deg':degrees(direction(scene.camera).angle(direction(o)))}
for im in bpy.data.images:
    if im.type in ('RENDER_RESULT','COMPOSITING'):continue
    assert im.packed_file,im.name
    audit['packed_images'].append(im.name)
assert not bpy.data.libraries
assert audit['resolution']==[1080,1440] and scene.render.resolution_percentage==100
print(json.dumps(audit,ensure_ascii=False,indent=2))
(root/'work'/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='METAL'
p.get_devices_for_type('METAL')
for d in p.devices:d.use=d.type=='METAL'
scene.cycles.device='GPU'
scene.render.filepath=str(root/'work'/'reopened.png')
bpy.ops.render.render(write_still=True)
