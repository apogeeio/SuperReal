"""Build a metric pavement scene using only generated materials. Run with Blender -b -t 5 -P model.py."""
import bpy,math,random,os,sys
from math import sin,cos,pi,sqrt
from mathutils import Vector, Euler
from pathlib import Path
R=Path(__file__).resolve().parent
random.seed(67191)
U=random.uniform
scale=.30
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene
S.render.engine='CYCLES'
S.render.resolution_x=1080;S.render.resolution_y=1440
S.render.resolution_percentage=int(os.getenv('PCT','100'))
S.cycles.samples=int(os.getenv('SPP','8'));S.cycles.use_adaptive_sampling=False
S.cycles.max_bounces=3;S.cycles.diffuse_bounces=2;S.cycles.glossy_bounces=2
S.cycles.use_denoising=False
S.cycles.pixel_filter_type='BLACKMAN_HARRIS'
S.cycles.filter_width=1.18
S.render.image_settings.file_format='PNG'
S.render.image_settings.color_mode='RGB';S.render.image_settings.color_depth='16'
S.render.use_file_extension=True
S.view_settings.view_transform='Standard'
S.render.film_transparent=False
S.render.dither_intensity=.22
S.unit_settings.system='METRIC'
if os.getenv('GPU','0')=='1':
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='METAL';prefs.refresh_devices()
    for d in prefs.devices:d.use=d.type=='METAL'
    S.cycles.device='GPU'
def group(name):
    global G
    G=bpy.data.collections.new(name);S.collection.children.link(G)
def obj(n,data):
    o=bpy.data.objects.new(n,data);G.objects.link(o);return o
group('Illumination and calibrated cameras')
W=bpy.data.worlds.new('Overcast sky');
W.node_tree.nodes['Background'].inputs[0].default_value=(.982,.992,1,1)
W.node_tree.nodes['Background'].inputs[1].default_value=.854;S.world=W
sun=bpy.data.lights.new('Diffuse winter light','SUN');sun.energy=.67;sun.angle=1.49;sun.color=(1,.96,.87)
o=obj('South opening',sun);o.rotation_euler=(math.radians(-26),math.radians(25),0);o.location=(.8,1.8,4)
def camera(name,loc,angles,fl):
    c=bpy.data.cameras.new(name);c.lens=fl*36/1440;c.sensor_fit='AUTO';c.sensor_width=36;c.clip_start=.02
    o=obj(name,c);o.location=Vector(loc)*scale;o.rotation_euler=Euler([math.radians(a)for a in angles]);return o
S.camera=camera('Handheld · primary',(.27796,-.497816,2.11436),(45.50368,1.97886,-12.4352),1093.971)
alt=camera('Inspection · side',(-1.15,-.16,2.275),(52,0,-32),1430)
alt.rotation_euler=(Vector((.66*scale,1.665*scale,.002))-alt.location).to_track_quat('-Z','Y').to_euler()
def srgb(rgb):
    return tuple((c/255/12.92 if c<10.31 else ((c/255+.055)/1.055)**2.4)for c in rgb)+(1,)
def material(name,col=None,tex=None,rough=.79,metal=0,depth=.00022,strength=.45,spec=.26):
    m=bpy.data.materials.new(name);nt=m.node_tree;L=nt.links.new
    def N(kind,x,y):
        q=nt.nodes.new('ShaderNode'+kind);q.location=(x,y);return q
    b=nt.nodes['Principled BSDF'];b.location=(360,260);nt.nodes['Material Output'].location=(680,260)
    b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Specular IOR Level'].default_value=spec
    attr=N('Attribute',-430,530);attr.attribute_name='stone'
    mul=N('MixRGB',90,465);mul.blend_type='MULTIPLY';mul.inputs[0].default_value=1;L(attr.outputs['Color'],mul.inputs[2]);L(mul.outputs[0],b.inputs['Base Color'])
    if tex:
        im=N('TexImage',-530,270);im.image=bpy.data.images.load(str(R/(tex+'.png')),check_existing=True)
        L(im.outputs[0],mul.inputs[1])
        bump=N('Bump',90,0);bump.inputs['Strength'].default_value=strength;bump.inputs['Distance'].default_value=depth
        h=N('TexImage',-530,-60);h.image=bpy.data.images.load(str(R/(tex+'Relief.png')),check_existing=True);h.image.colorspace_settings.name='Non-Color'
        L(h.outputs[0],bump.inputs['Height']);L(bump.outputs[0],b.inputs['Normal'])
    else:
        mul.inputs[1].default_value=srgb(col)
    if name=='Midrib':mul.inputs[0].default_value=0.
    if name not in ['Midrib','Dry ochre','Copper beech','Recess','Sprout']:
        ge=N('NewGeometry',-1270,940);loc=N('VectorMath',-1030,940);loc.operation='MULTIPLY_ADD'
        loc.inputs[1].default_value=(1/(4*scale),1/(8*scale),0);loc.inputs[2].default_value=(1.25/4,.5/8,0)
        L(ge.outputs[0],loc.inputs[0])
        wear=N('TexImage',-795,940);wear.image=bpy.data.images.load(str(R/'wear.png'),check_existing=True);wear.extension='CLIP'
        L(loc.outputs[0],wear.inputs[0])
        blend=N('MixRGB',110,749);L(wear.outputs[1],blend.inputs[0]);L(mul.outputs[0],blend.inputs[1]);L(wear.outputs[0],blend.inputs[2])
        L(blend.outputs[0],b.inputs['Base Color'])
    return m
stone=material('Flamed salt and pepper granite',tex='salt',strength=.63,depth=.00045)
tan=material('Aged buff aggregate',tex='sand',depth=.00036,strength=.57)
blue=material('Weathered slate enamel',tex='coat',rough=.68,depth=.00017,strength=.37,metal=.14,spec=.32)
yellow=material('Chrome yellow • safety enamel',tex='signal',rough=.67,depth=.00014,metal=.03)
joint=material('Sand and tar',(105,94,78))
gap=material('Narrow reveal',(62,55,46))
shadow=material('Recess',(104,76,61))
frame=material('Aged steel',(102,101,99),rough=.52,metal=.67)
silver=material('Galvanized edge',(181,189,195),rough=.4,metal=.58)
black=material('Dark steel',(78,74,68),rough=.65,metal=.35)
rust=material('Oxide',(132,99,65))
def gray(x):return (x,x,x)
def emission(n,v,f,mat,cols=None,uv=None,smooth=0):
    me=bpy.data.meshes.new(n)
    me.from_pydata([(x*scale,y*scale,z*scale)for x,y,z in v],[],f)
    me.update()
    a=me.color_attributes.new(name='stone',type='FLOAT_COLOR',domain='POINT')
    if cols is None: cols=[1]*len(v)
    def cv(c):return (*c,1) if isinstance(c,(list,tuple)) else (c,c,c,1)
    a.data.foreach_set('color',[j for c in cols for j in cv(c)])
    if uv is not None:
        u=me.uv_layers.new();u.data.foreach_set('uv',[k for p in me.loops for k in uv[p.vertex_index]])
    if smooth:
        for p in me.polygons:
            if p.index<smooth:p.use_smooth=True
    ob=obj(n,me);me.materials.append(mat)
    return ob
def band(f,n,a,b):
    for i in range(n):
        j=(i+1)%n;f.append((a+i,a+j,b+j,b+i))
def brick(n,x1,x2,y1,y2,z0,z1,mat,transform=None,factor=1,bevel=0):
    p=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
    if transform:p=[transform(x,y)for x,y in p]
    v=[(x,y,z)for z in [z0,z1] for x,y in p]
    f=[(3,2,1,0),(4,5,6,7)];band(f,4,0,4)
    a=emission(n,v,f,mat,[factor]*8,[(x/1.55,y/1.55)for x,y,z in v] if mat in (stone,yellow) else None)
    if bevel:
        mod=a.modifiers.new('Rolled edge','BEVEL');mod.width=scale*bevel;mod.segments=3;mod.harden_normals=True
    return a
def grid(x,y):
    return (x*1.01+.010-.0067*(y-1.31),y+(x-.6)*(.00415*(y-1.31)-.003))
def path(x,y,bx,by,r,num,arc):
    # sample the perimeter counterclockwise, with outward vectors
    a=[]
    for j,(cx,cy) in enumerate([(x+bx-r,y-by+r),(x+bx-r,y+by-r),(x-bx+r,y+by-r),(x-bx+r,y-by+r)]):
        t0=(j-1)*pi/2
        for i in range(arc+1):
            t=t0+pi/2*i/arc;u=cos(t);v=sin(t)
            a.append((cx+r*u,cy+r*v,u,v))
        u=cos(t0+pi/2);v=sin(t0+pi/2)
        length=2*((by if j%2==0 else bx)-r);cnt=max(1,round(num*length))
        a.extend((cx+r*u-v*length*k/cnt,cy+r*v+u*length*k/cnt,u,v)for k in range(1,cnt))
    return a
def snip(p,sx,sy,x0,y0,d):
    out=[];dist=lambda p:sx*(p[0]-x0)+sy*(p[1]-y0)-d
    for a,b in zip(p,p[1:]+p[:1]):
        u=dist(a);v=dist(b)
        if u>=0:out.append(a)
        if (v<0)!=(u<0):
            t=u/(u-v);out.append(tuple(s+t*(q-s)for s,q in zip(a,b)))
    return out
def mottling(x,y,k=1.):
    return 1+k*(.042*sin(20*x+14*y)+.063*cos(7*y-11*x)+.036*sin(44*x-y*21))
def slab(n,x1,x2,y1,y2,high,mat,bev=.0035,rad=.006,tf=None,rib=False,cut=False,tint=(1,1,1),near=True,texshift=None):
    x=(x1+x2)/2;y=(y1+y2)/2;bx=(x2-x1)/2;by=(y2-y1)/2
    p=path(x,y,bx,by,min(rad,bx-.0001,by-.0001),115 if near else 34,7 if rib else 4)
    if rib and cut is False and y1>1.28 and y1<1.31:
        p=snip(p,0,-1,0,y1-.012,0)
    if cut is not False:
        # Trim the inlay, the ribs and the steel skins at their lifting lugs.
        for ix in [1,-1]:
            for iy in [1,-1]:
                ex=(1.024*cut+(.015 if cut==0 else .003)) if ix==1 else (1.024*(cut+1)-.004)
                ey=1.361 if iy==1 else 6.924
                p=snip(p,ix,iy,ex,ey,.305 if not rib else .31)
    if rib:
        levels=[(-.005,-.017,.656),(-.001,-.012,.674),(.002,-.009,.70),(.0055,-.0034,.761),(.009,-.0006,.89),(.012,0,.983)]
    elif mat==blue:levels=[(0,-.055,.36),(0,-.001,.73),(.00055,0,1)]
    else:levels=[(0,-.1,.39),(0,-bev*1.29,.57),(.47*bev,-bev*.53,.81),(bev,-.00045,.94),(bev*1.6,0,1)]
    a=len(p);v=[];c=[];f=[];uv=[]
    su,sv=texshift or (U(0,1),U(0,1))
    faults=[]
    for i in range(a):
        xx,yy,nx,ny=p[i]
        k=U(.00031,.00112) if mat!=blue else .00016
        chip=(max(0,U(-.974,.083))**.86*.038 if not rib and mat!=blue else 0)
        faults.append((k*U(-1,1)+chip,U(.88,1.085),k*U(-1,1)))
    for j,(offs,dark,fac) in enumerate(levels):
        loop=[]
        for i,(xx,yy,nx,ny) in enumerate(p):
            disp,wet,dh=faults[i]
            if rib:
                disp+=.00159*(sin(xx*31+yy*14)+.37*sin(xx*23-yy*69))+.0006*cos(32*xx+111*yy)
                dh+=.00078*sin(xx*20-yy*21)
            g=offs+disp*(.3 if j==0 else 1)
            X=xx-nx*g;Y=yy-ny*g
            if j==len(levels)-1 and not rib:dh*=.33
            if j==len(levels)-1:wet=.91+.09*wet
            loop.append((X,Y,high+dark+dh,wet*fac*mottling(X,Y,.49 if mat!=blue else .14)))
        m=len(loop)
        if j and m!=count:raise ValueError('Loop size')
        count=m
        for X,Y,h,b in loop:
            if tf:X,Y=tf(X,Y)
            if mat in (tan,stone) and not tf and Y<1.3:
                X+=max(0,1-Y)*max(0,1-abs(X))*.011
                Y+=max(0,min(Y,(1.30-Y)*3.33))*.027*min(1.55,max(-.72,X-.59))
            v.append((X,Y,h));c.append(tuple(k*b for k in tint));uv.append((X/5.5,(Y-1.2)/6) if mat==blue else (X/2.615+su,Y/2.615+sv))
        if j:band(f,m,(j-1)*m,j*m)
    smooth=len(f) if rib else 0
    f.extend([tuple(reversed(range(m))),tuple(range(len(v)-m,len(v)))])
    return emission(n,v,f,mat,c,uv,smooth)
group('Bedding and deep expansion joints')
brick('Bed course',-5,10,-4,18,-.28,-.016,joint)
brick('Access chamber · recessed joints',.002,6.14,1.325,6.963,-.15,-.021,black,grid)
group('Paving · staggered granite')
for i in range(-4,9):
    if i==0:continue
    if i<0:
        ys=[j+(.038 if j in (2,4) else -.024 if j>=6 else 0)+U(-.009,.009)for j in range(-4+(i+1)%2,18,2)]
    elif i<=5:
        ys=[-3,-1,1,1.305,6.99,9,11,13,15,17] if i%2==1 else [-3,-1,1.305,6.99,8,10,12,14,16]
    else:ys=list(range(-3,18,2))
    for a,b in zip(ys,ys[1:]):
        if b-a>3:continue
        off=-.015 if a>=6.99 else 0.
        x1=i+.005+off;x2=i+1-.005+off
        if i==-1:x2=-.006 if b<6 else -.027
        if i<0:
            x1=i+.003-.012
            x2=i+1-.003-.012 if i<-1 else x2
        if i==1 and b<2:x1=1.009
        if i==1 and b>6.9:x1=.978
        if i==1 and b<2:
            if b==1:b=1.003
            if a==1:a=1.003
        if a==6.99:a+=.016*(i-1)
        if i==6 and a<6.99 and b>1.3:x1=6.227
        if i<0 and a>=6.99 and b<=9:a-=.004
        if a>=.99 and a<1.04 and i==1:a=1.003
        
        if i<0 and 1.9<a<2.1:a+=.026
        if i<0 and 1.9<b<2.1:b+=.011
        k=U(.924,1.002);q=U(-.016,.016)
        if i==-1 and 0.1<a<4:k*=.975
        if a>6:k*=1.011
        slab('G603 • %02d / %02d'%(i,int(a)),x1,x2,a+.004,b-.004,U(-.003,.001),stone,bev=U(.003,.0055),rad=U(.005,.014),tint=(k+q,k,k-q),near=-2<=a<=6 and -2<=i<4)
group('Guidance course · stone and abrasive insert')
def tactile(j,x1,x2,a,b,top,inside=False):
    tf=grid if inside else None
    k=U(.976,1.036);q=U(-.018,.018);t=(k+q,k,k-q)
    if j==1 and inside:t=(.96,.932,.905)
    if j==0 or j==1 and not inside:t=(.974,.944,.920)
    if j==2:t=(1.064,1.032,1.01)
    s=(U(0,1),U(0,1))
    slab('Buff paver '+str(j),x1,x2,a,b,top,tan,.0033 if not inside else .0017,.005,tf,tint=t,cut=0 if inside else False,near=j<7,texshift=s)
    for i in range(4):
        if inside:
            xx=[.105,.372,.621,.866][i]
            if j in [1,6]:xx=[.109,.381,.626,.865][i]
        else:xx=x1+(x2-x1)*[.114,.371,.626,.88][i]
        r=.049+U(-.002,.002) if not inside else .046+U(-.002,.002)
        y0=j+U(.063,.082);y1=j+U(.924,.947)
        if j==1 and not inside:y1=b+.003
        if j==0:y1-=.007
        if j==1 and inside:xx+=[.011,.005,.007,.019][i]
        if j>=3 and inside:xx+=.002-(j-3)*.003
        if inside:
            y0=max(a+.018,y0+.011);y1=min(b-.022,y1+.042)
            if j==1:y0=1.368+(.072 if i in (0,3) else .111)
            if j==6:y1=6.93-(.069 if i in (0,3) else .015)
        slab('Raised bar %02d.%d'%(j,i+1),xx-r,xx+r,y0,y1,top+U(.0149,.0167),tan,rad=U(.033,.043),tf=tf,rib=True,cut=0 if inside else False,tint=tuple(z*.975 for z in t),near=j<7,texshift=s)
for j in range(-3,16):
    if j>=7:tactile(j,-.021,.968,j+.009,j+.991,U(-.002,.002))
    elif j<1:tactile(j,.004,.995,j+.001,j+.998,U(-.002,.001))
    elif j==1:tactile(1,.003,.995,1.011,1.288,-.003)
for j in range(1,7):
    tactile(j,.027,1.002,1.363 if j==1 else j+.032,6.919 if j==6 else j+1.030,U(-.0028,-.0004),True)
group('Lift out cover · smooth panels')
P=1.024
for j in range(1,6):
    k=[1.0,1.006,1.016,1.005,.974,1.01][j]
    slab('Steel lid · bay '+str(j),j*P+(.012 if j==1 else (.00013 if j==2 else .0034 if j==3 else .0049)),(j+1)*P-(.0001 if j==1 else .0032 if j==2 else .0051),1.362,6.923,-.001,blue,bev=.0014,rad=.002,tf=grid,cut=j,tint=gray(k),near=False)
group('Stainless perimeter and flashing')
for a,b,m,z in [(-.005,.004,black,.001),(.004,.022,silver,.003),(.022,.025,frame,.001),(.999,1.008,silver,.0004),(1.007,1.019,black,.0015),(1.019,1.028,silver,.002),(1.028,1.036,frame,.001)]:
    brick('Channel · longitudinal',a,b,1.338,6.95,-.029,z,m,grid,bevel=.0009)
for a,b,m,z in [(1.291,1.32,joint,-.0065),(1.32,1.334,black,.002),(1.334,1.342,frame,.003),(1.342,1.347,gap,.002),(1.346,1.361,silver,.003),(1.361,1.374,black,.003),(6.921,6.937,frame,.001),(6.937,6.953,silver,.003),(6.953,6.99,black,.001)]:
    brick('Channel · transverse',-.006,P*6,a,b,-.029,z,m,grid,bevel=.0011)
for j in range(1,6):
    brick('Steel seam between lifting plates',P*j-.004,P*j+.003,1.36,1.665,-.022,.0051,black,grid,bevel=.0007)
    brick('Steel seam between lifting plates',P*j-.004,P*j+.003,6.623,6.924,-.022,.0051,black,grid,bevel=.0007)
for x0,x1 in [(.002,.376),(.772,1.002),(1.05,1.218),(1.722,1.91),(1.94,2.14),(2.85,3.04),(3.04,3.29)]:
    brick('Enamel edge remnant',x0,x1,1.323,1.333,-.003,.0028,yellow,grid,bevel=.0007)
group('Safety corners · machined dog bone lift sockets')
def tab(j,sx,sy,mat):
    x0=P*j+(.015 if j==0 else .003) if sx==1 else P*(j+1)-.004
    y0=1.361 if sy==1 else 6.924
    # angular sweep, with rays also through the exact three corners
    d=.302 if j==0 or sx<0 else .301
    cx=cy=d*.337
    ang=sorted([2*pi*(i+.05)/128 for i in range(128)]+[math.atan2(y-cy,x-cx)%(2*pi)for x,y in [(0,0),(d,0),(0,d)]])
    edges=[]
    for a in ang:
        X=cos(a);Y=sin(a)
        outer=min(b/g for b,g in [(cx,-X),(cy,-Y),(d-cx-cy,X+Y)]if g>1e-7)
        A=(X-Y)/sqrt(2);B=(X+Y)/sqrt(2)
        inner=.0295*(1-.055*cos(4*a))
        if abs(B)>.0001 and .015*abs(A/B)<.04:inner=max(inner,.015/abs(B))
        if .017**2>(.04*B)**2:inner=max(inner,.04*abs(A)+sqrt(.017**2-(.04*B)**2))
        edges.append((X,Y,outer,inner+.00065*sin(13*a+sx)+.00056*cos(27*a+sy)))
    v=[];f=[];uv=[];c=[];m=len(edges)
    for layer,(out,z,k) in enumerate([(True,-.016,.5),(True,.004,.85),(True,.005,1),(False,.005,1),(False,.003,.68),(False,-.016,.36)]):
        for X,Y,O,I in edges:
            r=O-(.0016 if layer==2 else 0) if out else I+(.0022 if layer==3 else 0)
            u=cx+r*X;w=cy+r*Y
            x,y=grid(x0+sx*u,y0+sy*w)
            v.append((x,y,z));uv.append((x/1.2,y/1.2))
            c.append(k*U(.9,1.054))
        if layer:band(f,m,(layer-1)*m,layer*m)
    band(f,m,5*m,0)
    if sx*sy<0:f=[tuple(reversed(a))for a in f]
    ear=emission('Lifting ear • %d %d %d'%(j,sx,sy),v,f,mat,c,uv)
    ear.data.materials.append(rust)
    for poly in ear.data.polygons[4*m:]:poly.material_index=1
    # dark seat below the socket
    x,y=grid(x0+sx*cx,y0+sy*cy)
    p=[grid(x0+sx*(cx+I*X),y0+sy*(cy+I*Y)) for X,Y,O,I in edges]
    if sx*sy<0:p.reverse()
    emission('Iron keyway liner',[(x,y,-.0159)for x,y in p],[tuple(range(m))],shadow,[U(.69,1.16)for _ in p])
for j in range(6):
    for sx in (1,-1):
        for sy in (1,-1):tab(j,sx,sy,yellow)
group('Surrounding paving')
state=random.getstate()
# Continue the pavement beyond the two camera frusta.
for i in range(-9,15):
    for j in range(-8,32,2):
        if -4<=i<9 and -4<=j<16:continue
        brick('Perimeter · flamed stone',i+.005,i+.995,j+.004,j+1.996,-.12,-.004,stone,factor=U(.89,.96),bevel=.002)
brick('Subgrade',-9,15,-8,33,-.32,-.028,joint)
random.setstate(state)
group('Drain channel · broken sand bedding')
state=random.getstate()
for k in range(51):
    x=.019+k*.024;w=U(.008,.016);y=1.30+U(-.007,.006);h=U(-.009,-.005)
    brick('Sand bedding',x-w,x+w,y-.009,y+.016,-.02,h,joint,grid,U(.62,1.43),.0024)
random.setstate(state)
group('Found objects · dried leaf')
leaf1=material('Copper beech',(172,102,63));leaf2=material('Dry ochre',(207,148,101));vein=material('Midrib',(156,111,78))
def spline(name,points,radius,mat):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=2;cu.bevel_resolution=2;cu.bevel_depth=radius*scale
    s=cu.splines.new('POLY');s.points.add(len(points)-1)
    for q,p in zip(s.points,points):q.co=tuple(scale*t for t in p)+(1,)
    o=obj(name,cu);o.data.materials.append(mat);return o
def leaf(t,w):
    width=(.058 if w>0 else .062)*max(0,sin(pi*t**1.20))**.82*(1+.13*sin(t*9+w*3)+.053*sin(t*25))
    x=.642+.137*t+.211*w*width
    y=2.489-.093*t+.006*sin(5*t)+w*width
    z=.002+.0023*sin(3.15*t)+.003*t+.0094*abs(w)**1.2*sin(pi*t)+.003*w*sin(7*t)+.009*(t**12)+.003*(1-t)**5
    z=max(z,.0173-.0045*t-.19*max(0,x-.668))
    return (x,y,z)
for s in [-1,1]:
    v=[];c=[];f=[]
    for i in range(25):
        for k in range(6):
            t=i/24;w=s*k/5
            x,y,z=leaf(t,w);v.append((x+U(-.0008,.0008),y+U(-.0016,.0016),z+U(-.00074,.00074)))
            c.append((.917+.371*t+.179*sin(t*13)+.093*k/5)*U(.77,1.17))
            if k*i:
                j=len(v)-1;f.append((j-7,j-1,j,j-6) if s==1 else (j-6,j,j-1,j-7))
    emission('Leaf blade',v,f,leaf1 if s==1 else leaf2,c,smooth=len(f))
    for k in range(5):
        spline('Veinlet',[(x,y,z+.0006) for x,y,z in [leaf(.19+k*.118-.105*i/7,s*.81*i/7)for i in range(8)]],.00038,vein)
spline('Leaf petiole',[tuple(Vector(leaf(t/29,0))+Vector((0,0,.0008)))for t in range(30)]+[(.799,2.394,.01),(.828,2.384,.011)],.00128,vein)
group('Kerb detritus · flecks, grass and sand')
plant=material('Sprout',(128,138,78))
for j in range(11):
    base=U(.332,.369)+.004;ht=U(.021,.061);dx=U(-.033,.023);dy=U(-.047,.035);v=[];f=[]
    for k in range(10):
        t=k/9
        for g in [-1,1]:v.append((.006+dx*t*t+g*.003*(1-t),base+dy*t+g*.0012,ht*(1.5*t-.65*t*t)-.002))
        if k:f.append((2*k-2,2*k-1,2*k+1,2*k))
    emission('Grass shoot',v,f,plant,[U(.46,1.15)for p in v])
def grit(x,y,r,z,mat):
    v=[]
    for i in range(7):
        a=2*pi*i/7
        v.append((x+r*cos(a)*U(.7,1.24),y+r*sin(a)*U(.39,1.18),z+U(-.001,.0014)))
    v.append((x,y,z+r*.26))
    emission('Loose chip',v,[(i,(i+1)%7,7)for i in range(7)],mat,[U(.68,1.23)for p in v],[(xx,yy)for xx,yy,zz in v])
for x,y,r in [(.103,.965,.014),(.152,1.251,.0095),(.693,1.266,.013),(.711,1.277,.005),(.656,1.247,.003),(.092,.961,.005),(.108,.994,.004),(.104,1.02,.0035),(1.042,1.269,.006),(.132,1.289,.003)]:
    grit(x,y,r,.002,yellow)
for j in range(137):
    x=U(-.78,1.63);y=U(-.1,2.1);grit(x,y,U(.00093,.0041),.0017,random.choice([joint,frame,silver]))
S.render.filepath=str(R/(os.getenv('OUT','proof')+'.png'))
if os.getenv('SAVE','0')=='1':
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA'
            area.spaces.active.overlay.show_overlays=False
            area.spaces.active.shading.color_type='TEXTURE'
    # Include generators for inspection when the file is opened separately.
    for file in ['model.py','surfaces.py','weather.py','finish.py','camera.py']:
        bpy.data.texts.load(str(R/file),internal=True)
    bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(R/'Pavement.blend'))
if os.getenv('ALT')=='1':S.camera=alt
bpy.ops.render.render(write_still=True)
