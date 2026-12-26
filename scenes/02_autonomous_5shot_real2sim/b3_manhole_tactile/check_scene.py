"""Verify a freshly opened packed file and render the inspection camera."""
import bpy,json
from pathlib import Path
D=Path(__file__).resolve().parent
S=bpy.context.scene
assert (S.render.resolution_x,S.render.resolution_y,S.render.resolution_percentage)==(1080,1440,100)
assert S.camera.name=='Handheld · primary'
images=[im for im in bpy.data.images if im.source=='FILE']
assert len(images)==9 and all(im.packed_file and im.packed_file.size>0 for im in images)
assert len(bpy.data.cameras)==2
assert all(im.filepath.lower().endswith('.png') for im in images)
data={'blender':bpy.app.version_string,'renderer':S.render.engine,'samples':S.cycles.samples,'objects':len(S.objects),'meshes':len(bpy.data.meshes),'packed':{im.name:im.packed_file.size for im in images},'cameras_m':{o.name:list(o.location) for o in S.objects if o.type=='CAMERA'},'generators':list(bpy.data.texts.keys())}
print(data)
(D/'scene_check.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
S.camera=bpy.data.objects['Inspection · side']
S.render.filepath=str(D/'side_raw.png')
bpy.ops.render.render(write_still=True)
