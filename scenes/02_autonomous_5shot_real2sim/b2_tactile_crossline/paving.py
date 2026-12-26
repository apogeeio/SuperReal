"""Paving schedule. All construction units are metres, Z up."""
from math import *
import random
A=.74593
B=-.0345
C=-.055
O=(-.15582,-.31894)
W=.291
V=.584
E=.876

def pt(u,v,a=A,o=O):
    return (o[0]+cos(a)*u-sin(a)*v,o[1]+sin(a)*u+cos(a)*v)
def uv(x,y,a=A,o=O):
    return (cos(a)*(x-o[0])+sin(a)*(y-o[1]),-sin(a)*(x-o[0])+cos(a)*(y-o[1]))
def rect(l,b,r,t,a=A,o=O):
    return [pt(l,b,a,o),pt(r,b,a,o),pt(r,t,a,o),pt(l,t,a,o)]
def clip(poly,f):
    result=[]
    for i,q in enumerate(poly):
        p=poly[i-1]
        a,b=f(*p),f(*q)
        if a*b<0:
            t=a/(a-b)
            result.append((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t))
        if b>=0:result.append(q)
    return result
def crop(poly):
    for f in [lambda x,y:1.82-x,lambda x,y:1.82+x,lambda x,y:2.86-y,lambda x,y:1.48+y]:
        poly=clip(poly,f)
    return poly
def schedule():
    rng=random.Random(835)
    tiles=[]
    def add(name,kind,poly,rot,albedo,width,height=0,bumps=None):
        poly=crop(poly)
        if len(poly)<3:return
        area=sum(x*poly[i-1][1]-y*poly[i-1][0] for i,(x,y) in enumerate(poly))
        if abs(area)<.003: return
        us,vs=zip(*[uv(x,y,rot,(0,0)) for x,y in poly])
        xmin,xmax=min(us)-.002,max(us)+.002
        ymin,ymax=min(vs)-.002,max(vs)+.002
        tiles.append(dict(name=name,kind=kind,poly=poly,rot=rot,bbox=(xmin,ymin,xmax,ymax),albedo=albedo,gap=width*.0005,z=height+rng.uniform(-.00042,.00042),bumps=bumps,seed=rng.randrange(9999999)))
    widths=[-1.76,-1.46,-1.16,-.86,-.56,-.258,0,.199,.495,.795,1.095,1.395,1.695,1.995,2.295,2.595,2.895,3.195,3.495,3.795]
    for i,(l,r) in enumerate(zip(widths,widths[1:])):
        k=i-6
        shape='corduroy' if k in [0,1,2] or k<-2 else 'studs'
        col={-2:(194,171,145),-1:(197,175,148),0:(207,185,160),1:(197,175,149),2:(210,181,155),3:(206,184,159),4:(202,179,149),5:(188,166,140)}.get(k,(199,177,152))
        add('Walk_%02d'%i,shape,rect(l,0,r,W),A,col,3.6 if k in [-2,-1,0] else 2.5,-.0004 if k==-1 else 0,(l,0,r,W))
    for k in range(8):
        l=1.095
        r=1.395
        add('Return_%02d'%k,'studs' if k==0 else 'rib_return',rect(l,-W*(1+k),r,-W*k),A,(197,170,140),2.5,0,(l,-W*(k+1),r,-W*k))
    # Running bond, two courses of silver granite
    for row,(low,high,base) in enumerate([(W,V,.495),(V,E,.205)]):
        for i in range(-5,6):
            l=base+.6*i
            neutral={(0,-1):181,(0,0):187,(0,1):179,(1,0):184,(1,-1):181,(1,1):186}.get((row,i),rng.randint(173,189))
            add('Curb_%d_%02d'%(row,i+5),'granite',rect(l,low,l+.6,high),A,(neutral-1,neutral-1,neutral+1),rng.uniform(2.1,3.4))
    # Main apron. Cut the slab ends along the diagonal.
    for row in range(-6,14):
        b=-.357+.305*row
        base=.056 if not row%2 else -.25
        if row==1: base=.343
        for i in range(-5,5):
            l=base+.597*i
            p=rect(l,b,l+.597,b+.305,B,(0,0))
            if row==-1 and i in [0,1]:
                k=1 if i==0 else 0
                p[k]=(p[k][0]-.019,p[k][1])
            p=clip(p,lambda x,y:-uv(x,y)[1])
            if not p:continue
            for half in [0,1]:
                cut=clip(p,(lambda x,y:1.095-uv(x,y)[0]) if not half else (lambda x,y:uv(x,y)[0]-1.395))
                g=rng.uniform(175,185)
                if row==-1 and i==0:g=181
                if row==0 and i==0:g=185
                if row==0 and i==-1:g=182
                add('Apron_%02d_%02d_%d'%(row+6,i+5,half),'granite',cut,B,(g-1,g,g-1),rng.uniform(2.7,4.2))
    # Fine-cut outdoor flagstones, split into a light and a dark field
    def far(l,b,r,t):
        return clip(rect(l,b,r,t,C,(0,0)),lambda x,y:uv(x,y)[1]-E)
    for j in range(-5,5):
        for i in range(-4,0):
            l=-.285+i*.579
            b=.869+.578*j
            if j==-1:
                add('Ash_low_%d'%(-i),'ash',far(l,b,l+.579,b+.282),C,(164,165,169),1.9)
                b+=.282
                add('Ash_mid_%d'%(-i),'ash',far(l,b,l+.579,.869),C,(173,174,179),1.8)
            else:
                g=rng.uniform(165,174)
                add('Ash_%d_%d'%(j+5,-i),'ash',far(l,b,l+.579,b+.578),C,(g,g+1,g+5),1.4)
        for i in range(8):
            l=-.285+i*.287
            b=1.169+.762*j
            g=rng.uniform(134,144)
            add('Basalt_%d_%d'%(j+5,i),'basalt',far(l,b,l+.287,b+.762),C,(g-1,g,g+3),1.3)
    return tiles
if __name__=='__main__':
    print(len(schedule()))

def relief(t):
    if t["bumps"] is None:return
    l,b,r,h=t['bumps']
    rng=random.Random(t['seed'])
    if t['kind']=='studs':
        n=round((r-l)/.05)
        for i in range(n):
            for j in range(6):
                u=l+(i+.5)*(r-l)/n;v=b+(j+.5)*(h-b)/6
                if abs(pt(u,v)[0])>1.79 or pt(u,v)[1]<-1.45:continue
                yield u,v,.0154+rng.uniform(-.0007,.0007),.0,0,rng.uniform(.0033,.00445)
    else:
        angle=pi*.5 if t['kind']=='rib_return' else 0
        for i in range(4):
            u,v=(l+r)/2,(b+h)/2
            if angle:
                u=l+(i+.5)*(r-l)/4
                size=h-b
            else:
                v=b+(i+.5)*(h-b)/4
                size=r-l
            yield u,v,.0166+rng.uniform(-.0006,.0006),size/2-.038,angle,rng.uniform(.0035,.0045)
