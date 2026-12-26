"""Grass paving study. Analytic camera, procedural surfaces and geometry. Run with blender -b -t 5 -P scene.py"""
import bpy, math, random, time, os, sys
from mathutils import Vector, Matrix, Euler
from math import sin,cos,pi,sqrt
import numpy as np
from collections import defaultdict
from random import uniform as R, choice as C, random as U, randint as I
from pathlib import Path
root=Path(__file__).resolve().parent
os.chdir(root)
random.seed(40856)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
scene.unit_settings.scale_length=.25
scene.render.engine='CYCLES'
scene.cycles.samples=int(os.environ.get('SPP','32'))
scene.cycles.use_denoising=False
scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.cycles.max_bounces=4
scene.cycles.diffuse_bounces=2
scene.cycles.glossy_bounces=2
scene.cycles.transmission_bounces=1
scene.cycles.use_adaptive_sampling=False
scene.cycles.sample_clamp_indirect=3
scene.render.resolution_x=1080
scene.render.resolution_y=1440
scene.render.resolution_percentage=int(os.environ.get('SIZE','100'))
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.film_transparent=False
scene.render.filter_size=.93
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.world=bpy.data.worlds.new('Cloud cover')
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.578,.591,.616,1)
if os.environ.get('DEVICE','METAL')=='METAL':
    p=bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type='METAL'
    p.get_devices_for_type('METAL')
    for d in p.devices:d.use=d.type=='METAL'
    scene.cycles.device='GPU'

def collection(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c
base=collection('01   Ground and drainage')
blocks=collection('02   Cast grass pavers')
edge=collection('03   Kerb, rail and tactile paving')
aggregate=collection('04   Crushed stone')
litter=collection('05   Fallen leaves and seed litter')
accents=collection('06   Local details')
lighting=collection('07   Overcast daylight and cameras')
def obj(name,data,col):
    a=bpy.data.objects.new(name,data)
    col.objects.link(a)
    return a
cam_data=bpy.data.cameras.new('Wide angle')
cam=obj('Main view',cam_data,lighting)
cam_data.lens=36*1027.54/1440
cam_data.sensor_fit='VERTICAL'
cam_data.sensor_height=36
cam_data.clip_start=.015
M=Euler((-.302386,-.029742,-.620229),'ZXY').to_matrix().to_4x4()
M.translation=(-.782,.183,-7.76374)
cam.matrix_world=M.inverted()
scene.camera=cam
def area(x,y,z,size,power):
    l=bpy.data.lights.new('Bright sky', 'AREA')
    l.energy=power
    l.shape='DISK'
    l.size=size
    a=obj('Bright sky',l,lighting)
    a.location=x,-y,z
    a.rotation_euler=Vector((-x,y,-z)).to_track_quat('-Z','Y').to_euler()
area(4.6,-3.,7.8,3.8,362)
area(-5,2,7.7,6,67)

def srgb(rgb):
    return tuple((max(c,0)/255)**2.2 for c in rgb)+(1,)
def mat(name):
    global nt,bs
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    nt=m.node_tree
    bs=nt.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value=.88
    bs.inputs['Specular IOR Level'].default_value=.19
    return m
def attach(v,s):
    if isinstance(v,bpy.types.NodeSocket): nt.links.new(v,s)
    else: s.default_value=v
def node(t,**kw):
    n=nt.nodes.new(t)
    for k,v in kw.items(): attach(v,n.inputs[k])
    return n
def calc(op,a,b):
    n=node('ShaderNodeMath')
    n.operation=op
    attach(a,n.inputs[0]);attach(b,n.inputs[1])
    return n.outputs[0]
def mul(a,b):return calc('MULTIPLY',a,b)
def add(a,b):return calc('ADD',a,b)
def cen(a,b=1.):return mul(add(a,-.5),b)
def mix(f,a,b,mode='MIX'):
    n=node('ShaderNodeMixRGB')
    n.blend_type=mode
    attach(f,n.inputs[0]);attach(a,n.inputs[1]);attach(b,n.inputs[2])
    return n.outputs[0]
def colmul(a,b):return mix(1.,a,b,'MULTIPLY')
def pos():return node('ShaderNodeNewGeometry').outputs['Position']
def attr(a):n=node('ShaderNodeAttribute');n.attribute_name=a;return n.outputs
def noise(sc,d=2,r=.65,p=None,dist=0.):
    n=node('ShaderNodeTexNoise',Scale=sc,Detail=d,Roughness=r,Distortion=dist)
    attach(p if p is not None else pos(),n.inputs['Vector'])
    return n.outputs['Fac']
def cells(sc):
    n=node('ShaderNodeTexVoronoi',Vector=pos(),Scale=sc)
    return n.outputs[0]
def ramp(v,*a):
    n=node('ShaderNodeValToRGB',Fac=v)
    cr=n.color_ramp
    cr.elements.remove(cr.elements[1])
    for i,(x,c) in enumerate(a):
        e=cr.elements.new(x) if i else cr.elements[0];e.position=x
        e.color=srgb(c) if type(c) in (list,tuple) else (c,c,c,1)
    return n.outputs[0]
def surface(color,height=None,dist=.004,strength=.5):
    attach(color,bs.inputs['Base Color'])
    if height is not None:
        b=node('ShaderNodeBump',Strength=strength,Distance=dist,Height=height)
        attach(b.outputs[0],bs.inputs['Normal'])
    # Lay the procedural graph out by distance from the output.
    ranks={}
    def visit(n,k):
        if ranks.get(n,-1)>=k:return
        ranks[n]=k
        for s in n.inputs:
            for l in s.links:visit(l.from_node,k+1)
    visit(nt.nodes['Material Output'],0)
    levels=defaultdict(list)
    for n,k in ranks.items():levels[k].append(n)
    for k,nodes in levels.items():
        for i,n in enumerate(nodes):
            n.location=(-k*290,470*(i-.5*(len(nodes)-1)))
def flat(name,rgb,metal=0,rough=.82):
    m=mat(name);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
    surface(srgb(rgb))
    return m

exec((root/'weather.py').read_text())
def stone(name,a,b,kind):
    m=mat(name)
    broad=noise(.64,4,.74)
    mittel=noise(5.1,5,.76)
    patina=noise(13.7,3,.8,dist=.21)
    grains=noise(53,2,.74)
    grit=noise(122,1,.62)
    crack=cells(27)
    fac=add(.53,add(cen(broad,2.35),cen(mittel,1.09)))
    if kind==0:
        fac=add(fac,cen(patina,.65))
    color=mix(fac,srgb(a),srgb(b))
    # pockets of eroded cement, embedded quartz/concrete fines
    grain=add(cen(grains,1.45),cen(grit,1.54))
    amp=1.22 if kind==0 else 1.49 if kind==1 else .35
    color=colmul(color,add(1.,mul(grain,amp)))
    pit=add(crack,cen(patina,.55))
    holes=ramp(pit,(.08,.73 if kind!=2 else .19),(.157,.061),(.31,0))
    color=mix(holes,color,srgb((35,33,25)))
    fleck=add(add(grit,cen(grains,.75)),cen(mittel,.55))
    color=mix(ramp(fleck,(.684,0),(.885,.43 if kind==0 else .69 if kind==1 else .13)),color,srgb((232,230,221)))
    if kind==0:
        stain=ramp(add(add(mittel,cen(broad,1.06)),cen(grains,.83)),(.13,.86),(.238,.4),(.31,0))
        color=mix(stain,color,srgb((57,52,39)))
    rim=attr('Wear')['Fac']
    mud=add(mul(rim,add(.76,cen(patina,1.8))),mul(cen(grains,1),rim))
    color=mix(mud,color,srgb((57,53,37)))
    color=weather(color,kind,grains,grit,rim,broad,mittel,patina)
    color=colmul(color,attr('Tone')['Color'])
    h=add(add(mul(holes,-1.5),mul(grains,.82)),add(mul(grit,.54),mul(patina,.7)))
    surface(color,h,.0068 if kind==0 else .003,.77)
    return m
cement=stone('Porous cement   •   rain stains and exposed fines',(119,120,117),(167,169,166),0)
granite=stone('Flamed granite   •   coarse salt and pepper',(124,124,121),(185,185,179),1)
kerb=stone('Limestone   •   abraded arris',(136,134,126),(190,189,182),2)
basalt=stone('Grooved tactile slab',(85,84,82),(150,150,144),1)
m=soil=mat('Packed soil   •   humus and grit')
n=noise(6,5,.68);q=noise(62,2,.75);w=noise(137,1)
val=add(add(q,cen(w,1.3)),cen(n,1))
surface(ramp(val,(.14,(38,32,28)),(.47,(110,91,78)),(.71,(149,133,117)),(.85,(223,210,193))),add(val,n),.023,.66)
steel=flat('Oxidized extrusion',(86,82,78),.68,.37)
chrome=mat('Polished stainless edge')
bs.inputs['Metallic'].default_value=.82
bs.inputs['Roughness'].default_value=.18
pat=ramp(add(mul(add(coordinate(0),2.3),.68),cen(noise(4),.31)),(.001,(42,36,28)),(.49,(112,111,107)),(.93,(220,224,229)))
surface(colmul(pat,(1.44,1.44,1.44,1.)),noise(36),.0006,.16)
gap=flat('Bituminous joint',(58,54,48))
def norm(x,y):
    l=max(1e-9,(x*x+y*y)**.5)
    return x/l,y/l
def interpolation(a,b,t):
    return tuple(x*(1-t)+y*t for x,y in zip(a,b))
class Batch:
    def __init__(self,col,name,m):
        self.v=[];self.f=[];self.w=[];self.t=[];self.uv=[]
        self.col,self.name,self.m=col,name,m
    def pt(self,p,t=None,w=None,uv=None):
        self.v.append((p[0],-p[1],p[2]))
        if w!=None:self.w.append(w)
        if t!=None:self.t.append((*t,1))
        if uv!=None:self.uv.append((*uv,0.))
        return len(self.v)-1
    def face(self,*v):
        self.f.append(v[::-1])
    def strip(self,a,b,loop=False):
        for i in range(0 if loop else 1,len(a)):
            self.face(a[i-1],a[i],b[i],b[i-1])
    def emit(self,smooth=False):
        if len(self.v)==0:return
        mesh=bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v,[],self.f)
        for data,name,fmt,key in [(self.t,'Tone','FLOAT_COLOR','color'),(self.uv,'Coords','FLOAT_VECTOR','vector'),(self.w,'Wear','FLOAT','value')]:
            if data:
                at=mesh.attributes.new(name,fmt,'POINT')
                at.data.foreach_set(key,np.asarray(data,'f').ravel())
        mesh.materials.append(self.m)
        if smooth:mesh.polygons.foreach_set('use_smooth',np.ones(len(self.f),dtype=bool))
        mesh.update()
        return obj(self.name,mesh,self.col)
def rect(x,y,u,v):
    return [(x,y),(u,y),(u,v),(x,v)]
def slab(batch,poly,z=0,depth=.32,bevel=.012,rounding=.02,tone=(1,1,1),rough=.003,step=.05,rim=.6,slope=(0,0)):
    # A multi-ring rolled lip with irregular exposed edges and small spalls
    path=[]
    for i,(x,y) in enumerate(poly):
        prev=poly[i-1];nxt=poly[(i+1)%len(poly)]
        dx,dy=norm(prev[0]-x,prev[1]-y)
        ex,ey=norm(nxt[0]-x,nxt[1]-y)
        r=min(max(bevel*3.55,rounding)*R(.87,1.22)*(.57 if dx*ey-dy*ex<0 else 1.), math.dist(prev,(x,y))*.437, math.dist(nxt,(x,y))*.437)
        for t in (0,.33,.67,1):
            path.append((x+r*(dx*(1-t)**2+ex*t*t),y+r*(dy*(1-t)**2+ey*t*t)))
    p=[]
    for i,b in enumerate(path):
        a=path[i-1]
        L=math.dist(a,b)
        for j in range(math.ceil(L/step)):
            p.append(interpolation(a,b,j/math.ceil(L/step)))
    row=[[] for i in range(5)]
    cx,cy=np.mean(poly,axis=0)
    for i,(x,y) in enumerate(p):
        a=p[i-1];b=p[(i+1)%len(p)]
        dx,dy=norm(a[1]-b[1],b[0]-a[0])
        # normal to CCW polygon points to interior
        zz=z+(x-cx)*slope[0]+(y-cy)*slope[1]
        w=R(-rough,rough)
        chip=rough*R(1,4) if U()<.06 else 0
        be=bevel*R(.68,1.38)
        wear=rim*R(.61,1.2)
        if len(poly)==4: be=min(be,rounding*.53)
        # Moisture and mud wick out along the porous lips
        decay=1.7+.61*sin(3*x+y)+.46*cos(5*y-2*x)+.38*sin(7*x+7*y)
        if len(poly)==4:decay=1.
        for j,(d,h,k) in enumerate([(w,-depth,1),(w,-be*1.5-chip,.95),(w+be*.32+chip,-be*.42-chip*.42,.62),(w+be*1.1+chip,0,.36),(w+be*(1.33+1.42*decay)+chip,0,0)]):
            row[j].append(batch.pt((x+d*dx,y+d*dy,zz+h),tone,k*wear))
    for a,b in zip(row,row[1:]):batch.strip(a,b,True)
    batch.face(*row[-1])
    batch.face(*row[0][::-1])
def simple(name,col,m,bounds,z,r=.003,d=.08,w=.35,j=.0003):
    b=Batch(col,name,m)
    slab(b,rect(*bounds),z,d,r,r*1.25,rough=j,rim=w,step=.08)
    return b.emit()
simple('Subgrade',base,soil,(-13,-12,12,12),-.047)
# Local bedding
pavers=Batch(blocks,'Permeable blocks   •   field',cement)
border=Batch(blocks,'Permeable blocks   •   returns',cement)
def paver(x,y,dx,dy,rot=False):
    a=dy if rot else dx;b=dx if rot else dy
    x+=dx/2+R(-.004,.004);y+=dy/2+R(-.004,.004)
    A=a*.5-R(.002,.0065);B=b*.5-R(.002,.0065)
    H=A-R(.247,.28);W=B-R(.159,.177)
    pts=[(-H,-B),(H,-B),(H,-W),(A,-W),(A,W),(H,W),(H,B),(-H,B),(-H,W),(-A,W),(-A,-W),(-H,-W)]
    yaw=R(-.02,.02)+(pi/2 if rot else 0)
    ring=[(x+u*cos(yaw)-v*sin(yaw),y+v*cos(yaw)+u*sin(yaw)) for u,v in pts]
    t=R(.944,1.107)
    if U()<.12:t*=R(.81,.892)
    tone=(t,t*R(.986,1.014),t*R(.97,1.025))
    slab(border if rot else pavers,ring,R(-.009,.007),.31,R(.007,.016),.131,tone,.0065,.018,R(.53,1.08),(R(-.016,.016),R(-.016,.016)))
V=.773
for j in range(-6,10):
    for i in range(-10,(2 if j<-4 or j>=-1 else 0)):
        paver(i,-1.025 if i>=0 and j==-1 else j*V,1,1.025 if i>=0 and j==-1 else V)
for i in range(3):
    for j in range(2):
        x=(0,.755,1.49,2.)
        paver(x[i],-3.092+j*1.034,x[i+1]-x[i],1.034,True)
for i in range(2):
    ys=[-4.638,-3.64,-2.79,-1.929]+[-.018+j*1.014 for j in range(-1,10)]
    for a,b in zip(ys,ys[1:]):
        paver(2+i*.815,a,.815,b-a,True)
pavers.emit();border.emit()
# Flamed granite and rail
g=Batch(edge,'Granite walkway',granite)
for j in range(3):
    y=-4.78-j*2.5
    for i in range(-3,5):
        x=-4+i*2.48
        if i==0 and j==0:continue
        x1=x+2.48
        if i==1 and j==0:
            slab(g,[(x+.009,y-2.48),(.76,y-2.48),(1.35,y-.014),(x+.009,y-.014)],.042,.28,.014,.019,rough=.002,rim=.39)
        elif i==2 and j==0:
            slab(g,[(.779,y-2.48),(1.46,y-2.48),(3.32,y-.014),(1.37,y-.014)],.042,.28,.014,.019,rough=.002,rim=.41)
            slab(g,[(1.49,y-2.48),(x1,y-2.48),(x1,y-.014),(3.35,y-.014)],.042,.28,.014,.019,rough=.002,rim=.34)
        else:slab(g,rect(x+.009,y-2.48,x1-.009,y-.014),.042,.28,.014,.019,rough=.002,rim=.38)
g.emit()
for j,y in enumerate([-4.714,-7.285]):
    simple('Rail bedding',edge,gap,(-12,y-.075,10,y+.073),.039,d=.15)
    simple('Capped channel',edge,steel,(-12,y-.064,10,y+.054),.047,d=.08)
    simple('Bright lip',edge,chrome,(-12,y-.04,10,y-.002),.056,d=.011)
    simple('Pencil bevel',edge,chrome,(-12,y+.013,10,y+.023),.052,d=.008)
simple('Tactile strip',edge,basalt,(-3.985,-7.255,-1.535,-4.798),.04,r=.022,d=.25)
for i in range(5):
    x=-3.76+i*.492
    simple('Raised bar',edge,basalt,(x-.091,-7.12,x+.091,-4.96),.081,r=.025,d=.048,w=.56,j=.002)
# pavement terminus
k=Batch(edge,'Sandstone kerb',kerb)
for a,b in [(-7,-3.88),(-3.88,-1.21),(-1.21,2.95),(2.95,7.45)]:
    slab(k,rect(3.68,a+.008,4.46,b-.008),.006,.38,.028,.043,(1.04,1.02,1.),.005,.04,.86)
k.emit()
g=Batch(edge,'Stone offcuts',granite)
for i,(a,b) in enumerate(zip([-5.4,-1.62,.21,1.24,2.52,4.72],[-1.62,.21,1.24,2.52,4.72,6.92])):
    f=lambda y:4.84+y*.25
    slab(g,[(4.48,a+.011),(max(4.58,f(a))-.014,a+.011),(max(4.58,f(b))-.014,b-.011),(4.48,b-.011)],-.021,.29,.011,.009,rough=.0024,rim=.5)
    slab(g,[(max(4.58,f(a))+.014,a+.011),(9,a+.011),(9,b-.011),(max(4.58,f(b))+.014,b-.011)],-.021,.29,.015,.019,rough=.003,rim=.61)
g.emit()

# Map voids independently of the brick meshes. Control the composition of the debris bed by patch.
seeds=[]
for j in range(-6,9):
    for i in range(-9,(3 if j<=-5 or j>=-1 else 1)):
        if i>=0 and j==-1:continue
        seeds.append((i,j*V,0,.95 if j==-6 else 1))
for y in (-3.092,-2.058,-1.025):
    for x in (0,.76,1.49,2.):
        seeds.append((x,y,1,1))
for y in ys[:-1]:
    for x in (2.,2.815,3.63):
        if x==2 and y>-.99:continue
        seeds.append((x,y,1,.85 if x==3.63 else 1))
def inframe(x,y):
    x1,y1,z1=M@Vector((x,-y,0))
    return abs(x1)<-z1*.7 and abs(y1)<-z1*.87
seeds=[s for s in seeds if inframe(*s[:2])]
def offset(s,u,v):
    return (s[0]-v,s[1]+u) if s[2] else (s[0]+u,s[1]+v)
# Angular granite chips. Keep the oxide coating darker at the bases.
peb=mat('Crushed traprock   •   mica flecks')
a=noise(32,2,.7);b=noise(117,1)
p=add(b,cen(a,1.3))
tone=attr('Tone')['Color']
surface(colmul(ramp(p,(.13,.27),(.43,.8),(.68,1.12),(.9,1.56)),tone),p,.008,.7)
stones=Batch(aggregate,'Crushed aggregate',peb)
debris=Batch(aggregate,'Leaf mould, fragments and chippings',peb)
def rock(batch,x,y,z,r,q,h,rgb,n):
    angle=R(-pi,pi)
    base=R(0,2*pi)
    ab=[base+2*pi*(i+R(-.21,.21))/n for i in range(n)]
    a=R(-.35,.35);b=R(-.42,.42)
    t=srgb(rgb)[:3]
    rows=[]
    for j,(k,l) in enumerate([(-1,.77),(.27,1.),(1,R(.4,.85))]):
        row=[]
        for A in ab:
            L=l*R(.82,1.14)
            u,v=cos(A)*L,sin(A)*L
            dx,dy=r*u,q*v
            alt=z+h*(k+a*u+b*v+R(-.24,.18))
            row.append(batch.pt((x+cos(angle)*dx-sin(angle)*dy,y+sin(angle)*dx+cos(angle)*dy,alt),[m*[.31,.72,1.17][j] for m in t]))
        if rows:batch.strip(rows[-1],row,True)
        rows.append(row)
    batch.face(*rows[-1]);batch.face(*rows[0][::-1])
def grey():
    c=R(122,188)
    if U()<.08:return (c+26,c+20,c+11)
    return (c-2,c,c+R(-8,8))
def humus():
    return C([(111,96,81),(64,47,36),(95,80,70),(130,106,91),(86,68,57),(154,124,99),(70,57,41),(104,80,66),(178,147,113)])
random.seed(920)
patches=[]
for s in seeds:
    x,y,rot,mag=s
    upper=(x<-.8 and y<-1.75)
    amount=R(.05,1.12)
    if upper:amount*=.53
    if (x,y) in [(0,0),(-1,0),(-1,V),(0,V),(1,V),(-1,-2*V),(0,-V)]:amount=.94
    if x==3.63: amount*=.51
    if x==0 and y==0:amount=.61
    patches.append((s,amount))
    near=[]
    for i in range(int(11*amount)):
        for a in range(12):
            u,v=R(-.195,.195),R(-.099,.099)
            r=R(.059,.135)*(1 if i<4 else .65)*mag
            if all(math.hypot(u-xx,v-yy)>.84*(r+rr) for xx,yy,rr in near):break
        else:continue
        near.append((u,v,r))
        rock(stones,*offset(s,u,v),-.05+R(-.009,.003),r,r*R(.53,.99),min(.063,r*R(.51,.84)),grey(),I(5,8))
    for i in range(I(18,39)):
        xy=offset(s,R(-.262,.262),R(-.157,.157))
        r=R(.012,.068)*mag
        rock(debris,*xy,-.055+R(-.008,.011),r,r*R(.45,1),r*R(.31,.92),grey() if U()<.18 else humus(),I(4,6))
# Dirt along the rail and kerb, plus local seam buildup
for a in range(750):
    if U()<.5:x,y=R(-6,3.6),R(-4.67,-4.578)
    else:x,y=R(3.56,3.69),R(-4.5,4.4)
    r=R(.007,.048)
    rock(debris,x,y,-.05+R(-.009,.021),r,r*R(.4,.9),r*.97,grey() if U()<.26 else humus(),4)
for a in range(2500):
    x,y=R(-7,2),R(-4.62,6.16)
    if U()<.35:x=round(x)+R(-.018,.018)
    else:y=round(y/V)*V+R(-.018,.018)
    if not inframe(x,y):continue
    r=R(.005,.028)
    rock(debris,x,y,-.019+R(-.013,.003),r,r*R(.3,.95),r*.69,grey() if U()<.16 else humus(),4)
exec((root/'fill.py').read_text())
stones.emit();debris.emit()

from mathutils.bvhtree import BVHTree
def make_surface_tree():
    vertices=[];fl=[]
    for col in [base,blocks,edge,aggregate]:
        for o in col.objects:
            shift=len(vertices)
            vertices.extend([v.co[:] for v in o.data.vertices])
            fl.extend([tuple(k+shift for k in f.vertices) for f in o.data.polygons])
    return BVHTree.FromPolygons(vertices,fl)
ground=make_surface_tree()
def elev(x,y):
    p=ground.ray_cast((x,-y,1),(0,0,-1),2)[0]
    return p.z if p is not None else -.06
exec((root/'leaves.py').read_text())
exec((root/'detail.py').read_text())
exec((root/'optics.py').read_text())
exec((root/'render.py').read_text())
