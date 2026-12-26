collection("06 · Soil and decomposing litter")
seed(55221)
soil=material('Topsoil | mineral and humus','695138',.92,0,.12)
vsoil=vm(pos,(.59,.59,.59))
paint(times(image('loam',vsoil,x=-450,y=450),(1.86,1.75,1.53,1)))
bump(image('granules',vsoil,True),.88,.004)
# Relief generated at 18 mm intervals, interpolated for litter, crowns and stones.
xmin,xmax,ymin,ymax=-2.237,-.004,-1.7,7.2
nc,nr=129,492
X=np.linspace(xmin,xmax,nc);Y=np.linspace(ymin,ymax,nr)
def micro(x,y):return (.005*sin(9*x+sin(y*2))*cos(7*y)+.003*sin(23*y+x*4)*cos(22*x+3*y)+.003*cos(42*x+12*y)*cos(31*y-18*x))
def hgrid(x,y):return -.014+micro(x,y)+u(-.0036,.0036)-.007*math.exp(x*18)
heights=[[hgrid(x,y)for x in X]for y in Y]
def ground(x,y):
    a=min(nc-1.001,max(0,(x-xmin)/(xmax-xmin)*(nc-1)))
    b=min(nr-1.001,max(0,(y-ymin)/(ymax-ymin)*(nr-1)))
    i,j=int(a),int(b);fx,fy=a-i,b-j
    return (1-fy)*((1-fx)*heights[j][i]+fx*heights[j][i+1])+fy*((1-fx)*heights[j+1][i]+fx*heights[j+1][i+1])
mesh('Earth | irregular surface',[(x,y,heights[j][i])for j,y in enumerate(Y) for i,x in enumerate(X)],[(i,i+1,i+nc+1,i+nc) for j in range(nr-1) for i in range(j*nc,j*nc+nc-1)],soil,smooth=True)
def tint3(c,f=1):return tuple(v*f for v in c[:3])
def randomsoil():
    x=u(-2.205,-.015)
    return x,u(-.85,5.3+.56*x)
def scattermat(name,base,sz=220,rough=.9,spec=.14):
    m=material(name,base,rough,0,spec)
    var=ramp(noise(pos,sz,4,.7,.41),[(.24,bw(.44)),(.76,bw(1.67))])
    paint(times(attr(),var))
    bump(noise(pos,sz*2,2,x=-650,y=-320),.72,.001)
    return m
class Batch:
    def __init__(self,uv=False):
        self.V=[];self.F=[];self.C=[];self.U=[] if uv else None
    def end(self,name,m,smooth=False):
        o=mesh(name,self.V,self.F,m,self.C,self.U,smooth)
        self.__init__(self.U is not None)
        return o
    def strips(self,n,w):
        k=len(self.V)
        self.F.extend((a,a+1,a+w+1,a+w) for i in range(n-1) for a in range(k+i*w,k+i*w+w-1))
    def point(self,p,c,t=None):
        self.V.append(p);self.C.append(c[:3])
        if t is not None:self.U.append(t)
b=Batch()
grit=scattermat('Clods and gravel','856C4A',305)
palette=[rgb(c) for c in '635047 948076 B7ADA3 5C4A34 A48A65 674834 98704A A4805F 72563B 413322 79594B 978675 BEA583 5F5038'.split()]
def rock(x,y,rad,base,c):
    # Two offset broken rings form each pebble.
    k=len(b.V)
    r2=rad*u(.5,1.26)
    h=rad*u(.45,1.45)
    a=u(0,pi);ca,sa=cos(a),sin(a)
    for j in range(5):
        t=j*1.25664
        xx,yy=rad*cos(t),r2*sin(t)
        dx,dy=xx*ca-yy*sa,xx*sa+yy*ca
        b.point((x+dx,y+dy,base-.25*h),c)
        b.point((x+dx*u(.25,.91),y+dy*u(.25,.94),base+h*u(.32,.91)),tint3(c,u(.75,1.31)))
        b.F.append((k+2*j,k+(2*j+2)%10,k+(2*j+3)%10,k+2*j+1))
    b.F.append(tuple(k+2*j+1 for j in range(5)))
for i in range(26600):
    x,y=randomsoil()
    if rand()<.2:x=u(-.145,-.012)
    rad=.0011+.007*rand()**2.8
    if i<665:rad=u(.007,.019)
    rock(x,y,rad,ground(x,y),tint3(pick(palette),u(.5,1.28)))
for i in range(370):
    x,y=.001+(.124*rand()**6),u(-.6,5.3)
    rock(x,y,.00048+.0025*rand()**2,-.00023,pick(palette))
b.end("Mineral fragments",grit)
log('gravel')
twig=scattermat('Shredded bark and straw','89674A',166)
def stick(x,y,length,w,a,c,offset=0,n=5,flex=.23):
    b.strips(n,3)
    ph=u(0,6.28);dz=u(.001,.006)
    for j in range(n):
        t=j/(n-1)
        ca,sa=cos(a),sin(a)
        h=ground(x,y)+offset+dz*sin(pi*t)
        r=w*(1-t*.48)
        for dx in (-1,0,1):
            b.point((x+dx*sa*r,y-dx*ca*r,h+r*(1.62 if dx==0 else -.43)),tint3(c,u(.61,1.41)))
        x+=length/(n-1)*ca;y+=length/(n-1)*sa
        a+=u(-flex,flex)
drycolors=[rgb(c)for c in 'B7A081 635139 99754C 92816E AF9467 53432A 6D5430 CBB994 816758 9D8668'.split()]
for i in range(10650):
    x,y=randomsoil()
    stick(x,y,.012+.103*rand()**2,u(.0006,.0025),u(0,6.28),pick(drycolors),u(-.0003,.005),4,.42)
for i in range(430):
    x,y=randomsoil()
    stick(x,y,u(.06,.28),u(.0012,.0049),u(0,6.28),pick(drycolors),u(.003,.014),8,.28)
b.end('Twigs, root fibres and husks',twig)
log('twigs')
dry=scattermat('Mottled dried leaves','967466',113)
drypal=[rgb(c) for c in '7B6456 A29181 816553 705042 A68F7A A3948B 887B72 8E633F 755344 907B6A 765A47 634531 9B836F 9F8D78 A6754B 847364 706254 A29A94 53402F 784D43 C0AF99'.split()]
def fallen(x,y,ln,w,a,c):
    sa,ca=sin(a),cos(a);n=10
    off=u(.0015,.008)
    tilt=u(-.45,.45)
    twist=u(-1.1,1.1)
    curl=u(-.13,.3)*ln
    cross=u(-.3,.625)
    bend=w*u(-1.1,1.1)
    ofs=rand()*6
    b.strips(n,5)
    for j in range(n):
        t=j/(n-1)
        h=t-.5
        ax=x+ca*h*ln+sa*bend*h*h
        ay=y+sa*h*ln-ca*bend*h*h
        r=w*(.025+sin(t**.83*pi)**.76)*u(.86,1.09)
        mid=ground(ax,ay)+off+curl*(4*h*h if curl>0 else 4*h*h-1)
        for dv in (-1,-.11,0,.11,1):
            side=r*dv*(u(.55,.89) if abs(dv)==1 and rand()<.085 else 1)
            z=mid+side*(tilt+twist*h)+abs(side)*cross+.00095*sin(11*t+ofs+dv)
            xx,yy=ax+sa*side,ay-ca*side
            z=max(z,ground(xx,yy)+.0002)
            b.point((xx,yy,z),tint3(c,(1.49 if dv==0 else u(.56,1.36))*(.8 if j in (0,n-1)else 1)))
for i in range(2247):
    x,y=randomsoil()
    if rand()<.175:x=u(-.32,-.036)
    l=.025+rand()**1.15*.069
    if rand()<.09:l*=1.44
    fallen(x,y,l,l*u(.128,.345),u(0,6.283),tint3(pick(drypal),u(.92,1.56)))
b.end('Dry leaves | curled and split',dry,True)
log('dry leaves')
# Crushed grit in the joints, and occasional windblown chaff on the walk
seed(75865)
for j in range(-2,10):
    for i in range(2):
        for q in range(rng.randint(21,77)):
            x=i*.3+u(.001,.298)
            y=(j-i*.5)*L+u(-.0013,.0014)
            rock(x,y,u(.00046,.0026),u(-.0034,-.0013),tint3(pick(palette),u(.61,1.22)))
for x,y,r in [(.342,.514,.006),(.502,1.99,.004),(.488,2.04,.003),(.041,-.003,.0085),
              (.186,.18,.0041),(.041,-.379,.0052),(.633,.015,.0065),(.643,.082,.0039)]:
    c=pick([rgb('C5A665'),rgb('D2BA79'),rgb('B89A53')]) if x>.095 else rgb('574535')
    for i in range(12):
        rock(x+gauss(0,r/2),y+gauss(0,r/3),r*u(.09,.46),(.0014 if x>.6 else -.0002),tint3(c,u(.72,1.3)))
b.end('Chipped grit and seeds',grit)
