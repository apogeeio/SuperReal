"""Build the metric road section, pigments, daylight and calibrated cameras in Blender."""
import bpy, os, sys
from mathutils import Vector,Matrix
import numpy as np
path=os.path.dirname(os.path.abspath(__file__))
os.chdir(path);sys.path.insert(0,path)
from shape import p, wave, boundary, band, end, raised, paint_h
from math import pi
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
job=args[0] if args else 'preview'
samples=int(args[1]) if len(args)>1 else 84
pct=int(args[2]) if len(args)>2 else 100
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.name='Ramp | urban crossing'
sc.render.engine='CYCLES'
sc.unit_settings.system='METRIC'
sc.cycles.samples=samples;sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=False
sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=1
sc.cycles.sample_clamp_indirect=4
sc.cycles.pixel_filter_type='BLACKMAN_HARRIS';sc.cycles.filter_width=.955
if 'gpu' in args:
 prefs=bpy.context.preferences.addons['cycles'].preferences
 prefs.compute_device_type='METAL'
 for dev in prefs.get_devices_for_type('METAL'):dev.use=dev.type=='METAL'
 sc.cycles.device='GPU'
sc.render.resolution_percentage=pct;sc.render.resolution_x=1440;sc.render.resolution_y=1080
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.image_settings.color_depth='8'
sc.view_settings.view_transform='Standard';sc.render.dither_intensity=1.
def node(nt,kind,x,y=0,name=''):
 n=nt.nodes.new(kind);n.location=x,y
 if name:n.label=name
 return n
def connect(nt,a,b):nt.links.new(a,b)
def mat(name,atlas,resp,dist,roughness=.65):
 m=bpy.data.materials.new(name);m.use_nodes=True
 nt=m.node_tree;nt.nodes.clear()
 def n(*a):return node(nt,*a)
 def tex(name,h,srgb):
  t=n('ShaderNodeTexImage',-760,h,name);t.image=bpy.data.images.load(os.path.join(path,name+'.png'))
  t.image.colorspace_settings.name='sRGB' if srgb else 'Non-Color'
  t.interpolation='Linear'
  return t
 out=n('ShaderNodeOutputMaterial',380,100)
 sh=n('ShaderNodeBsdfPrincipled',30,100,'Thermoplastic' if atlas=='polychrome' else 'Mineral')
 t=tex(atlas,270,True)
 connect(nt,t.outputs[0],sh.inputs['Base Color'])
 r=tex(resp,-90,False)
 sep=n('ShaderNodeSeparateColor',-440,-96,'Height  /  roughness  /  film')
 connect(nt,r.outputs[0],sep.inputs[0])
 b=n('ShaderNodeBump',-210,-200)
 b.inputs['Distance'].default_value=dist
 connect(nt,sep.outputs[0],b.inputs['Height']);connect(nt,b.outputs[0],sh.inputs['Normal'])
 mul=n('ShaderNodeMath',-193,64);mul.operation='MULTIPLY'
 connect(nt,sep.outputs[1],mul.inputs[0]);mul.inputs[1].default_value=roughness
 connect(nt,mul.outputs[0],sh.inputs['Roughness'])
 sh.inputs['Specular IOR Level'].default_value=.103
 if atlas=='polychrome':
  # The dark paint is more diffuse than the bright road paint.
  s=n('ShaderNodeMath',-227,320);s.operation='MULTIPLY_ADD';s.inputs[1].default_value=-.303;s.inputs[2].default_value=.619
  connect(nt,sep.outputs[2],s.inputs[0]);connect(nt,s.outputs[0],sh.inputs['Specular IOR Level'])
 connect(nt,sh.outputs[0],out.inputs['Surface'])
 return m
hump=mat('01  /  Reflective traffic coating','polychrome','film',.00022,.61)
west=mat('02  /  Old macadam','west','west_r',.00110,.9)
east=mat('03  /  Patched macadam','east','east_r',.00101,.93)
cement=mat('04  /  Concrete slab','cement','cement_r',.00044,.91)
def uv_coords(vertices,uv,m):
 # For the extension past the first four painted bands, fold only inside
 # unmarked pavement or the alternating coats. Never repeat the end joint.
 xy=vertices[:,:2].copy()
 u,v=xy.T
 if m in (west,east,hump):
  if m==hump:
   last=1.427+.004*wave(u,.08,939)
   repeat=.815
   amp=.029*np.sin(np.pi*np.clip(u,0,1))**2
  else:
   last=1.563+.027*wave(u,.081,15)
   repeat=.781
   amp=.015*np.sin(np.pi*(u-uv[0])/uv[2])**2
  tail=v>last
  dv=v[tail]-last[tail]
  u[tail]+=amp[tail]*np.sin(dv*16+u[tail]*8)*np.minimum(1,dv*7)
  v[tail]=last[tail]-repeat+np.abs(dv%(2*repeat)-repeat)
 return (xy-uv[:2])/uv[2:]

def grid(name,m,x,y,z,uv,closed=False):
 x,y,z=np.broadcast_arrays(x,y,z);ny,nx=x.shape
 vertices=np.stack((x,y,z),-1).reshape(-1,3)
 i=np.arange(x.size,dtype=np.int32).reshape(x.shape)
 q=i[:-1,:-1].ravel();faces=np.column_stack((q,q+1,q+nx+1,q+nx))
 n_smooth=len(faces)
 if closed:
  idx=np.concatenate((i[0,:-1],i[:-1,-1],i[-1,:0:-1],i[:0:-1,0]))
  rim=vertices[idx].copy();rim[:,2]=-.006
  ridx=x.size+np.arange(len(idx),dtype=np.int32)
  side=np.stack([idx,ridx,np.roll(ridx,-1),np.roll(idx,-1)],axis=-1)
  vertices=np.vstack([vertices,rim])
  faces=np.vstack([faces,side])
 loops=faces.ravel()
 sizes=np.full(len(faces),4,dtype=np.int32)
 if closed:
  loops=np.concatenate((loops,ridx[::-1]));sizes=np.append(sizes,len(ridx)).astype(np.int32)
 mesh=bpy.data.meshes.new(name)
 mesh.vertices.add(len(vertices));mesh.vertices.foreach_set('co',vertices.astype('f').ravel())
 mesh.loops.add(len(loops));mesh.loops.foreach_set('vertex_index',loops)
 mesh.polygons.add(len(sizes));mesh.polygons.foreach_set('loop_start',(sizes.cumsum()-sizes).astype(np.int32))
 mesh.polygons.foreach_set('use_smooth',np.arange(len(sizes))<n_smooth)
 mesh.update(calc_edges=True)
 u=mesh.uv_layers.new(name='Metric material coordinates')
 tex=uv_coords(vertices,uv,m)
 u.data.foreach_set('uv',tex[loops].astype('f').ravel())
 o=bpy.data.objects.new(name,mesh);sc.collection.objects.link(o);mesh.materials.append(m)
 return o
def sample(lo,hi,n):
 return lo+np.linspace(0,1,n,endpoint=False)[:,None]*(hi-lo)
def skin(x):
 a,b=band(x)
 y=np.vstack((sample(end(x),a-.004,78),sample(a-.004,a+.004,9),sample(a+.004,b-.004,20),sample(b-.004,b+.004,9),sample(b+.004,.44,57),sample(.44+x*0,1.65,335),sample(1.65+x*0,4.95,140),x*0+4.95))
 return y
def sheet(x):
 v=skin(x)
 l,r=boundary(v)
 u=x*(r-l)+l
 # crest and marking in a single continuous driving surface
 z=raised(u,v)+paint_h(u,v)
 v+=np.exp(-v/.012)*(end(u)-end(x))
 return grid('Hump  •  continuous collision surface',hump,u,v,z,(-.05,-.03,1.1,1.64),True)
deck=sheet(np.linspace(0,1,445)[None,:])
deck['nominal_width_m']=1.0;deck['nominal_height_m']=.067;deck['length_m']=4.95
def verge(m,lo,hi,start,title):
 x=np.linspace(lo,hi,239)[None,:];v=skin(x)
 grid(title,m,x,v,paint_h(x,v), (start,-.025,.8,1.64))
verge(west,-.72,.08,-.72,'Asphalt  •  west')
verge(east,.92,1.72,.92,'Asphalt  •  east')
x=np.linspace(-.72,1.72,1114)[None,:]
grid('Asphalt • core',west,np.array([[.079,.921]]),np.array([[0],[4.95]]),-.0006,(-.72,-.025,.8,1.64))
vc=np.vstack([sample(-1,end(x)+.001,28),end(x)+.001])
grid('Concrete  •  leading joint',cement,x,vc,.00021,(-.25,-1,1.50,1.02))
def rig(name,dx=0,dy=0,dz=0,pan=0,ang=0):
 f,tilt,roll,yaw,h,cx,cy=p[:7]
 center=Vector((.5,0,0))-Matrix.Rotation(-yaw,3,'Z')@Vector((cx,cy,-h))
 rot=Matrix.Rotation(-yaw+pan,3,'Z')@Matrix.Rotation(pi/2-tilt+ang,3,'X')@Matrix.Rotation(-roll,3,'Z')
 lens=bpy.data.cameras.new(name);lens.sensor_width=36;lens.lens=36*f/1440
 lens.clip_start=.02;lens.clip_end=40
 cam=bpy.data.objects.new(name,lens);sc.collection.objects.link(cam)
 cam.location=center+Vector((dx,dy,dz));cam.rotation_euler=rot.to_euler()
 return cam
main=rig('01  /  Reference')
alt=rig('02  /  Left baseline',-.185,.095,.066,-.19,.017)
sc.camera=main
# diffuse skylight with a directional clear-sky lobe and a low sun
world=bpy.data.worlds.new('Overcast courtyard');sc.world=world
world.use_nodes=True;nt=world.node_tree;nt.nodes.clear()
def wn(*a):return node(nt,*a)
out=wn('ShaderNodeOutputWorld',560)
back=wn('ShaderNodeBackground',330);connect(nt,back.outputs[0],out.inputs[0])
t=wn('ShaderNodeTexCoord',-990)
sep=wn('ShaderNodeVectorMath',-760);sep.operation='DOT_PRODUCT';sep.inputs[1].default_value=(1,.027,.34);connect(nt,t.outputs['Generated'],sep.inputs[0])
r=wn('ShaderNodeMapRange',-511,60,'Bright opening')
connect(nt,sep.outputs['Value'],r.inputs['Value'])
for k,v in [('From Min',.007),('From Max',.109),('To Min',.003),('To Max',1.45)]:r.inputs[k].default_value=v
lightpath=wn('ShaderNodeLightPath',-508,-257)
mix=wn('ShaderNodeMixRGB',-73)
mix.inputs[1].default_value=(.818,.822,.84,1)
connect(nt,r.outputs[0],mix.inputs[2]);connect(nt,lightpath.outputs['Is Glossy Ray'],mix.inputs[0]);connect(nt,mix.outputs[0],back.inputs['Color'])
world.cycles.sampling_method='NONE'
sun=bpy.data.lights.new('Late afternoon','SUN')
sun.energy=2.84;sun.angle=.113
sun.color=(1,.774,.77);sun.specular_factor=0
lamp=bpy.data.objects.new('Low sun',sun);sc.collection.objects.link(lamp)
lamp.rotation_euler=Vector((1,.07,.17)).to_track_quat('Z','Y').to_euler()
from optics import capture,write
capture(sc)
def render(tag):
 write(sc,path,tag)
if 'pack' in args:
 bpy.ops.file.pack_all()
 for image in bpy.data.images:
  if image.packed_file: image.filepath='//'+os.path.basename(image.filepath)
 sc.render.filepath='//final.png'
 for screen in bpy.data.screens:
  for ar in screen.areas:
   if ar.type=='VIEW_3D':
    ar.spaces.active.region_3d.view_perspective='CAMERA'
    ar.spaces.active.overlay.show_overlays=False
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(path,'B1_speedbump.blend'),compress=True)
if job!='save':render(job)
if 'alt' in args:
 sc.camera=alt;sc.cycles.samples=min(samples,64);render('offset')
