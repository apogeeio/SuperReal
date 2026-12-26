"""Run with blender -b -t 5 -P build.py -- main 12 100 write"""
import bpy,sys,os
from pathlib import Path
from mathutils import Matrix,Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from paving import *
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
name=args[0] if args else 'main'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='B2 | Granite crossing'
s.render.engine='CYCLES'
s.cycles.samples=int(args[1]) if len(args)>1 else 12
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=False
s.cycles.max_bounces=2
s.cycles.diffuse_bounces=1
s.cycles.glossy_bounces=1
s.cycles.filter_width=1.05
s.cycles.seed=253
s.cycles.use_light_tree=True
s.render.resolution_x=1080;s.render.resolution_y=1440
s.render.resolution_percentage=int(args[2]) if len(args)>2 else 100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='8'
s.render.use_file_extension=True
s.view_settings.view_transform='Standard'
s.view_settings.look='None'
s.render.film_transparent=False
s.render.filepath='//'+name+'.png'
s.world=bpy.data.worlds.new('Pearl sky')
s.world.use_nodes=True
sky=s.world.node_tree.nodes['Background']
sky.inputs[0].default_value=(.995,.999,1,1)
sky.inputs[1].default_value= .739
def collection(n):
    c=bpy.data.collections.new(n);s.collection.children.link(c);return c
rig=collection('01 | Optics and daylight')
under=collection('02 | Bedding')
bays=dict((k,collection(k)) for k in ['Apron','Curb','Ash','Basalt','Walk','Return'])
def make_obj(name,data,c):
    ob=bpy.data.objects.new(name,data);c.objects.link(ob);return ob
def camera(n,angle,roll,d,xy=(0,0),yaw=0):
    lens=bpy.data.cameras.new(n)
    lens.lens=1190.16*36/1440
    lens.sensor_fit='VERTICAL';lens.sensor_height=36
    lens.clip_start=.03;lens.clip_end=50
    c=make_obj(n,lens,rig)
    c.matrix_world=Matrix.Translation((xy[0],xy[1],0))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(angle,4,'X')@Matrix.Translation((0,0,d))@Matrix.Rotation(roll,4,'Z')
    return c
main=camera('01 | Crossing',.654215,-.04565,1.3005)
side=camera('02 | Oblique',.749,-.025,1.11,(.08,.12),.29)
detail=camera('03 | Kerb',.78,.03,.45,(-.308,-.246),-.53)
s.camera=main
sun=bpy.data.lights.new('Diffuse sun','SUN');sun.energy=1.91;sun.angle=1.17
sobj=make_obj('Southwest light',sun,rig);sobj.location=(-2,-3,5)
sobj.rotation_euler=Vector((-1.12,-1.49,-1)).to_track_quat('-Z','Y').to_euler()

def slab_mat(tile):
    m=bpy.data.materials.new(tile['name']+' | '+tile['kind'])
    m.use_nodes=True
    m.diffuse_color=tuple((c/255)**2.2 for c in tile['albedo'])+(1,)
    nodes=m.node_tree.nodes;nodes.clear()
    link=m.node_tree.links.new
    def node(id,x,y):
        n=nodes.new('ShaderNode'+id);n.location=x,y;return n
    out=node('OutputMaterial',780,0)
    surf=node('BsdfDiffuse',300,40)
    surf.inputs['Roughness'].default_value=.0
    tex=node('TexImage',-680,120)
    tex.image=bpy.data.images.load(str(root/'surfaces'/(tile['name']+'.png')),check_existing=True)
    tex.extension='EXTEND'
    tex.interpolation='Linear'
    link(tex.outputs[0],surf.inputs['Color'])
    intensity=node('RGBToBW',-330,-170)
    link(tex.outputs['Color'],intensity.inputs[0])
    bump=node('Bump',-70,-130)
    bump.inputs['Distance'].default_value=.0007
    bump.inputs['Strength'].default_value=.34 if tile['kind']!='basalt' else .23
    link(intensity.outputs[0],bump.inputs['Height']);link(bump.outputs[0],surf.inputs['Normal'])
    link(surf.outputs[0],out.inputs[0])
    nodes.active=tex
    return m

def outline(t):
    rng=random.Random(t['seed']*13)
    P=[Vector(p) for p in t['poly']]
    N=[]
    for i,p in enumerate(P):
        d=(P[(i+1)%len(P)]-p).normalized()
        N.append(Vector((-d.y,d.x)))
    strip=[]
    for i,p in enumerate(P):
        d=P[(i+1)%len(P)]-p
        splits=max(3,ceil(d.length/.0029))
        mit1=(N[i]+N[i-1])/max(.12,1+N[i].dot(N[i-1]))
        mit2=(N[i]+N[(i+1)%len(P)])/max(.12,1+N[i].dot(N[(i+1)%len(P)]))
        e0=rng.uniform(-.00027,.00027); e1=rng.uniform(-.00031,.00031)
        scar=0
        for j in range(splits):
            q=j/splits
            offset=(1-q)*e0+q*e1
            n=mit1*(1-q)+mit2*q
            scar=scar*.67+(rng.random()**21)*rng.uniform(.00035,.0021)
            b=.00066+rng.uniform(-.00016,.00021)+scar*.6
            gap=t['gap']+offset+scar*.58+rng.uniform(-.00023,.00023)+.00038*sin(q*22.45+i)+.00019*sin(q*47)
            if j==0:b+=.00021
            strip.append((p+q*d+n*gap,n,b))
    return strip

def build(t):
    verts=[];faces=[];smooth=[]
    z=t['z']
    def ring(coords):
        j=len(verts);verts.extend(coords);return list(range(j,len(verts)))
    def connect(r1,r2,soft=False):
        start=len(faces)
        for i in range(len(r1)):
            faces.append((r1[i-1],r1[i],r2[i],r2[i-1]))
        if soft:smooth.extend(range(start,len(faces)))
    strip=outline(t)
    last=None
    for level,inset in [(-1,0),(-.96,0),(-.32,.16),(-.08,.55),(0,1)]:
        pts=[]
        for p,n,bevel in strip:
            q=p+n*(inset*bevel)
            pts.append((q.x,q.y,z+(-.049 if level==-1 else level*bevel)))
        loop=ring(pts)
        if last is None:faces.append(loop[::-1])
        else:connect(last,loop)
        last=loop
    # Fan cap triangulation gives stable UVs over irregular clipped edges
    center=(sum(x for x,y in t['poly'])/len(t['poly']),sum(y for x,y in t['poly'])/len(t['poly']),z)
    cidx=ring([center])[0]
    for k in range(len(last)):faces.append((last[k-1],last[k],cidx))
    rng=random.Random(t['seed']*3)
    for u0,v0,r,half,alpha,h in relief(t):
        ref=[]
        # A rounded nosing around the top of each truncated cone or rib.
        for sign in [1,-1]:
            base=-pi/2 if sign==1 else pi/2
            segments=14 if half==0 else 20
            for i in range(segments+int(bool(half))):
                a=base+i*pi/segments
                ref.append((half*sign,cos(a),sin(a),rng.uniform(-.00028,.00028)))
            if half>0:
                for i in range(1,49):
                    ref.append((sign*half*(1-i/24),0,sign,rng.uniform(-.00026,.00026)))
        last=None
        for fz,fr in [(-.18,1.003),(.09,.994),(.30,.95),(.78,.85),(.94,.791),(1,.72),(1,.62)]:
            pts=[]
            for du,cn,sn,ar in ref:
                rr=r*fr+ar
                u,v=pt(du+rr*cn,rr*sn,alpha,(u0,v0))
                x,y=pt(u,v)
                pts.append((x,y,z+fz*h))
            loop=ring(pts)
            if last is not None:connect(last,loop,True)
            else:faces.append(loop[::-1])
            last=loop
        faces.append(last)
    cx=sum(x for x,y in t['poly'])/len(t['poly'])
    cy=sum(y for x,y in t['poly'])/len(t['poly'])
    mesh=bpy.data.meshes.new(t['name'])
    mesh.from_pydata([(x-cx,y-cy,z) for x,y,z in verts],[],faces)
    mesh.update()
    for idx in smooth:mesh.polygons[idx].use_smooth=True
    uvlay=mesh.uv_layers.new(name='Paver')
    x0,y0,x1,y1=t['bbox']
    uvt=[]
    for x,y,z in verts:
        u,v=uv(x,y,t['rot'],(0,0))
        uvt.append(((u-x0)/(x1-x0),(v-y0)/(y1-y0)))
    import numpy as np
    ids=np.empty(len(mesh.loops),np.int32);mesh.loops.foreach_get('vertex_index',ids)
    uvlay.data.foreach_set('uv',np.array(uvt,dtype='f')[ids].ravel())
    ob=make_obj(t['name'],mesh,bays[t['name'].split('_')[0]])
    ob.location=(cx,cy,0)
    mesh.materials.append(slab_mat(t))
for t in schedule():build(t)
from stripe_mesh import apply_stripes
apply_stripes(root,s,make_obj,slab_mat)
bed=bpy.data.meshes.new('Bedding concrete');bed.from_pydata([(-1.82,-1.48,-.0026),(1.82,-1.48,-.0026),(1.82,2.86,-.0026),(-1.82,2.86,-.0026)],[],[(0,1,2,3)])
make_obj('Fine mortar',bed,under)
mat=bpy.data.materials.new('Dust in the joints')
mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.275,.246,.214,1);bs.inputs['Roughness'].default_value=.94
bed.materials.append(mat)
if 'write' in args:
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.overlay.show_overlays=False
                sp.shading.color_type='TEXTURE'
                sp.shading.light='FLAT'
                sp.region_3d.view_perspective='CAMERA'
                sp.region_3d.view_camera_zoom=3
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'B2_crossline.blend'),compress=False)
if 'side' in args:s.camera=side
if 'detail' in args:s.camera=detail
if 'gpu' in args:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='METAL';prefs.get_devices()
    for device in prefs.devices:device.use=device.type=='METAL'
    s.cycles.device='GPU'
if 'saveonly' not in args:
    s.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True)
