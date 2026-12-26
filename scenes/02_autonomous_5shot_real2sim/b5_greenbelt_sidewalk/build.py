"""Build a streetside planting bed in metres. Run with Blender background mode."""
import bpy, os, sys, math, random, time
import numpy as np
from mathutils import Vector, Matrix
from math import sin,cos,pi,sqrt
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
now=time.monotonic
start=now()
def log(*args):print(round(now()-start,1),*args,flush=True)
def stage(name):
    log(name)
    exec(compile(Path(name+'.py').read_text(),name+'.py','exec'),globals())
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.engine='CYCLES'
S.render.resolution_x=1080
S.render.resolution_y=1440
S.render.resolution_percentage=int(os.getenv('RES','100'))
S.render.image_settings.file_format='PNG'
S.render.image_settings.color_mode='RGB'
S.render.image_settings.compression=18
S.render.use_persistent_data=False
S.cycles.samples=int(os.getenv('SPP','88'))
S.cycles.use_denoising=os.getenv('DEN','0')=='1'
S.cycles.use_adaptive_sampling=False
S.cycles.max_bounces=3
S.cycles.diffuse_bounces=2
S.cycles.glossy_bounces=2
S.cycles.sample_clamp_indirect=3
S.cycles.pixel_filter_type='BLACKMAN_HARRIS'
S.cycles.filter_width=.823
S.cycles.caustics_reflective=S.cycles.caustics_refractive=False
S.cycles.device='GPU'
pref=bpy.context.preferences.addons['cycles'].preferences
try:
    pref.compute_device_type='METAL'
    pref.refresh_devices()
    for device in pref.devices:device.use=device.type=='METAL'
    if not any(device.use for device in pref.devices):S.cycles.device='CPU'
except TypeError:
    S.cycles.device='CPU'
S.view_settings.view_transform='Standard'
S.view_settings.use_curve_mapping=True
curve=S.view_settings.curve_mapping
curve.initialize()
def shape(pts,channel=3):
    c=curve.curves[channel]
    c.points[0].location=(0,pts[0])
    c.points[1].location=(1,pts[-1])
    for x,y in pts[1:-1]:c.points.new(x,y)
    curve.update()
shape([.0168,(.04,.057),(.24,.279),(.6,.653),.929])
shape([.001,(.25,.255),(.6,.605),.994],0)
shape([.0001,(.25,.249),(.6,.601),.994],2)
def collection(name):
    global group
    group=bpy.data.collections.new(name);S.collection.children.link(group)
collection("01 · Optics & diffuse sky")
def obj(name,data):
    o=bpy.data.objects.new(name,data);group.objects.link(o);return o
cam=obj("Pavement | 28 mm",bpy.data.cameras.new("Mobile wide | 3:4"))
S.camera=cam
cam.data.lens=27.98
cam.data.sensor_width=36
cam.data.clip_start=.025
cam.data.dof.use_dof=True
cam.data.dof.focus_distance=2.34
cam.data.dof.aperture_fstop=12.8
cam.location=(.4264,-.63455,1.37286)
def rot(axis,a):return Matrix.Rotation(math.radians(a),3,axis)
cam.rotation_euler=(rot('Z',20.6555)@rot('X',43.6725)@rot('Y',4.6362)).to_euler()
def link(a,b):
    if isinstance(a,bpy.types.NodeSocket):tree.links.new(a,b)
    else:b.default_value=a
def node(name,params={},x=0,y=0):
    n=tree.nodes.new('ShaderNode'+name)
    n.location=(x,y)
    for i,v in params.items():link(v,n.inputs[i])
    return n
def linear(x):return x/3294.6 if x<10.31 else ((x/255+.055)/1.055)**2.4
def rgb(c):
    if isinstance(c,str):c=tuple(bytes.fromhex(c))
    return tuple(linear(v) for v in c)+(1,)
def mix(f,a,b,mode='MIX',x=0,y=200):
    m=node('MixRGB',{0:f,1:a,2:b},x,y);m.blend_type=mode;return m.outputs[0]
def times(a,b,fac=1,**kw):return mix(fac,a,b,'MULTIPLY',**kw)
def vm(a,b,op='MULTIPLY',x=-900,y=300):
    n=node('VectorMath',{},x,y);n.operation=op;link(a,n.inputs[0]);link(b,n.inputs[1])
    return n.outputs[1 if op=='DOT_PRODUCT' else 0]
def ramp(f,pairs,x=-440,y=200):
    n=node('ValToRGB',{0:f},x,y)
    cr=n.color_ramp
    for i,(p,c) in enumerate(pairs):
        e=cr.elements[i] if i<2 else cr.elements.new(p)
        e.position=p;e.color=rgb(c) if isinstance(c,str)else c
    return n.outputs[0]
def bw(v):return (v,v,v,1)
def noise(vec,scale,detail=3,rough=.61,distort=0,x=-700,y=200):
    return node('TexNoise',{'Vector':vec,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':distort},x,y).outputs[0]
def image(name,vec,data=False,x=-700,y=-200):
    n=node('TexImage',{0:vec},x,y)
    im=bpy.data.images.load(str(root/(name+'.png')),check_existing=True)
    if data:im.colorspace_settings.name='Non-Color'
    n.image=im;return n.outputs[0]
def bump(f,strength,distance,x=120,y=-280):
    link(node('Bump',{'Height':f,'Strength':strength,'Distance':distance},x,y).outputs[0],bs.inputs['Normal'])
def attr(name='pigment',x=-920,y=550):
    n=node('Attribute',{},x,y);n.attribute_name=name;return n.outputs[0]
def material(name,c='FFFFFF',rough=.62,metal=0,spec=.28):
    global tree,bs,geo,pos,out,mat
    mat=bpy.data.materials.new(name)
    tree=mat.node_tree;tree.nodes.clear()
    out=node('OutputMaterial',{},920,320)
    bs=node('BsdfPrincipled',{'Base Color':rgb(c),'Roughness':rough,'Metallic':metal,'Specular IOR Level':spec},500,320)
    link(bs.outputs[0],out.inputs[0])
    geo=node('NewGeometry',{},-1340,120)
    pos=geo.outputs['Position']
    mat.diffuse_color=rgb(c);return mat
def paint(v):link(v,bs.inputs['Base Color'])
def weather(name,c1,c2,size,grain=480,depth=.0008,rough=.76,metal=0):
    m=material(name,c2,rough,metal)
    paint(ramp(noise(pos,size,5,.74,.25),[(.25,c1),(.75,c2)]))
    bump(noise(pos,grain,3,.68,x=-640,y=-220),.55,depth)
    return m
S.world=bpy.data.worlds.new('Cloud deck')
tree=S.world.node_tree;tree.nodes.clear()
sky=node('TexCoord',{},-1240,120).outputs['Normal']
f=vm(sky,(-.624,-.34,-.71),'DOT_PRODUCT')
skycol=ramp(f,[(0,(.120,.149,.18,1)),(.32,(.54,.6,.65,1)),(.73,(1.33,1.38,1.47,1)),(1,(2.71,2.67,2.58,1))])
link(node('Background',{0:skycol,1:.96},0,150).outputs[0],node('OutputWorld',{},300,150).inputs[0])
sun=obj('Patch of thinner cloud',bpy.data.lights.new('Soft daylight','SUN'))
sun.data.angle=.871
sun.data.energy=.196
sun.data.color=(1,.955,.862)
sun.rotation_euler=Vector((.78,.19,1.4)).to_track_quat('Z','Y').to_euler()
bounce=obj('Sky gap above verge',bpy.data.lights.new('Secondary cloud opening','AREA'))
bounce.data.shape='DISK'
bounce.data.size=4.2
bounce.data.energy=38
bounce.data.color=(1.,.977,.844)
bounce.location=(-1.74,2.54,2.93)
bounce.rotation_euler=Vector((.71,-.91,-2.53)).to_track_quat('-Z','Y').to_euler()
def mesh(name,verts,faces,m=None,pig=None,uv=None,smooth=False):
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts,[],faces)
    data.update()
    if pig is not None:
        a=data.attributes.new('pigment','FLOAT_VECTOR','POINT')
        a.data.foreach_set('vector',np.asarray(pig,dtype='f').ravel())
    if uv is not None:
        a=data.attributes.new('surface','FLOAT_VECTOR','POINT')
        a.data.foreach_set('vector',np.asarray(uv,dtype='f').ravel())
    if smooth:data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    if m:data.materials.append(m)
    return obj(name,data)
def bevel(o,width,segments=3):
    if width:
        b=o.modifiers.new('Rounded arris','BEVEL');b.width=width;b.segments=segments;b.harden_normals=True
        w=o.modifiers.new('Face normals','WEIGHTED_NORMAL');w.keep_sharp=True
    return o
def box(name,loc,sz,m,b=0,angle=0):
    x,y,z=[s/2 for s in sz]
    o=mesh(name,[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    o.location=loc;o.rotation_euler.z=angle
    return bevel(o,b)
def tube(name,a,b,r,m,n=32,bv=0,r2=None):
    d=Vector(b)-Vector(a);h=d.length/2
    verts=[(rad*cos(t*2*pi/n),rad*sin(t*2*pi/n),z) for rad,z in [(r,-h),(r2 or r,h)] for t in range(n)]
    o=mesh(name,verts,[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]+[tuple(reversed(range(n))),tuple(range(n,n*2))],m)
    for i in range(n):o.data.polygons[i].use_smooth=True
    o.location=(Vector(a)+Vector(b))*.5;o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return bevel(o,bv,2)
def seed(i):
    global rng,u,rand,pick,gauss
    rng=random.Random(i);u=rng.uniform;rand=rng.random;pick=rng.choice;gauss=rng.gauss
seed(8716)
stage('street')
if os.getenv('PASS','full')!='street':
    stage('earth')
    stage('foliage')
stage('sensor')
stage('cameras')
add_views(cam)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
name=os.getenv('OUT','rebuild')
S.render.filepath='//cycles.png'
S['camera_jpeg_quality']=int(os.getenv('CODEC','83'))
S['length_unit']='metre'
S['capture']='Cycles RGB -> sRGB sensor response -> camera JPEG -> PNG'
S['render_script']='render.py'


if os.getenv('SAVE','1')=='1':
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'greenbelt.blend'),compress=True)
S.render.filepath=str(root/(name+'.png'))
log('render')
bpy.ops.render.render(write_still=True)
if int(os.getenv('CODEC','83')):
    stage('encode')
    encode_camera(S,root/(name+'.png'),int(os.getenv('CODEC','83')),keep=True)
log('done')
