"""Re-render the packed scene, including optional secondary views."""
from pathlib import Path
import os, bpy, json, time, sys
BASE=Path(__file__).resolve().parent
def include(file):
    exec(compile((BASE/file).read_text(), file,'exec'),globals())
include('encode.py')
S=bpy.context.scene
pref=bpy.context.preferences.addons['cycles'].preferences
try:
    pref.compute_device_type='METAL'
    pref.refresh_devices()
    for device in pref.devices:device.use=device.type=='METAL'
    S.cycles.device='GPU' if any(d.use for d in pref.devices) else 'CPU'
except TypeError:
    S.cycles.device='CPU'
if len([o for o in S.objects if o.type=='CAMERA'])==1:
    include('cameras.py')
    add_views(S.camera)
def record():
    packed=[i.name for i in bpy.data.images if i.source=='FILE' and i.packed_file]
    missing=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file and i.name!='Render Result']
    assert sorted(packed)==['cleave.png','gneiss.png','granules.png','loam.png'] and not missing,(packed,missing)
    cameras=[{'name':c.name,'location_m':list(c.location),'rotation_xyz_rad':list(c.rotation_euler),'lens_mm':c.data.lens} for c in S.objects if c.type=='CAMERA']
    info={'blender':bpy.app.version_string,'objects':len(S.objects),'vertices':sum(len(m.vertices)for m in bpy.data.meshes),'faces':sum(len(m.polygons)for m in bpy.data.meshes),'materials':len(bpy.data.materials),'packed_images':packed,'unpacked_images':missing,'cameras':cameras,'samples':S.cycles.samples}
    print(json.dumps(info,ensure_ascii=False,indent=2),flush=True)
    (BASE/'scene_check.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
record()
choices=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['main']
for view in choices:
    if view=='check':continue
    i={'main':0,'left':1,'right':2}[view]
    S.camera=sorted([o for o in S.objects if o.type=='CAMERA'],key=lambda o:o.name)[i]
    name=['replay','offset_left','offset_right'][i]
    S.render.resolution_percentage=int(os.getenv('RES','100'))
    S.cycles.samples=int(os.getenv('SPP','88'))
    S.render.filepath=str(BASE/(name+'_cycles.png'))
    bpy.ops.render.render(write_still=True)
    encode_camera(S,BASE/(name+'.png'),int(os.getenv('CODEC','83')))

