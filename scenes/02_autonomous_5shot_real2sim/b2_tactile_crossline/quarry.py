"""Synthetic cut stone, fines, traffic wear and cold-plastic paint.
Each paver gets its own surface in local metric coordinates. No source image inputs.
"""
from paving import *
from pathlib import Path
import numpy as np
import cv2,sys,time
cv2.setNumThreads(1)
folder=Path('surfaces')
folder.mkdir(exist_ok=True)
def sat(x):return np.clip(x,0,1)
def periodic(t):
    return np.sin(t*29)*.0012+np.sin(t*53)*.0008+np.sin(t*92)*.00047+np.sin(t*193)*.00038
def surface(t):
    kind=t['kind'];a=t['rot']
    x0,y0,x1,y1=t['bbox']
    cx,cy=pt((x0+x1)/2,(y0+y1)/2,a,(0,0))
    density=2200
    if cy>.90:density=1600
    if cy>1.62:density=1200
    if abs(cx)>1.36 or cy>2.21 or cy<-1.06:density=550
    if abs(cx)>1.15 and cy<.7:density=750
    if kind=='basalt':density=min(density,1000)
    w,h=round((x1-x0)*density),round((y1-y0)*density)
    u=x0+(np.arange(w,dtype='f')+.5)*((x1-x0)/w)
    v=y1-(np.arange(h,dtype='f')[:,None]+.5)*((y1-y0)/h)
    x,y=pt(u,v,a,(0,0))
    rng=np.random.default_rng(t["seed"])
    def noise(s,sy=None):
        if s*density<=1 and sy==None:return rng.standard_normal((h,w),dtype='f')
        grid=rng.standard_normal((max(2,round((y1-y0)/(sy or s))),max(2,round((x1-x0)/s))),dtype='f')
        return cv2.resize(grid,(w,h),interpolation=cv2.INTER_CUBIC)*1.15
    def stain(px,py,rx,ry):
        return np.exp(-((x-px)/rx)**2-((y-py)/ry)**2)
    edge=100
    for i,(qx,qy) in enumerate(t['poly']):
        px,py=t['poly'][i-1]
        dx,dy=qx-px,qy-py
        edge=np.minimum(edge,((y-py)*dx-(x-px)*dy)/max(.00001,hypot(dx,dy)))
    # Fines collect in the porous rim alongside each joint
    grit=noise(.00042)
    grain=noise(.00083)
    micro=noise(.00168)
    dust=noise(.004)
    scale=noise(.0125)
    cloud=noise(.038)
    blotch=noise(.086)
    flank=sat(1-(edge-.0015+.0005*grit+.0006*dust)/(.009+sat(cloud)*.012))**2
    border=sat((.0033+.00055*dust+.0003*grit-edge)/.0019)
    sediment=sat(.17+.16*cloud+.15*blotch+.084*scale+.075*dust)
    mineral=grain*.32+micro*.20+grit*.95
    peat=sat((-.87-mineral)*2.0)
    quartz=sat((mineral-.56)*1.7)
    sandy=sat((-1.05-.6*micro-.7*dust-.4*scale)*1.4)
    stainmap=stain(.483,.008,.15,.16)+stain(-.42,.025,.072,.024)+stain(-.305,-.444,.063,.034)
    bump=0;tactile=t['bumps']!=None
    if tactile:
        ux,vy=uv(x,y)
        dist=20
        for px,py,radius,half,angle,height in relief(t):
            dx,dy=ux-px,vy-py
            if angle:dx,dy=dy,dx
            dist=np.minimum(dist,np.sqrt(np.maximum(np.abs(dx)-half,0)**2+dy**2)-radius)
        bump=sat((-dist+.00053*micro+.00048*grain+.001)/.0043)
        shoulder=sat(.94-np.abs(dist+.0005*micro)/.004)
        base=.3+4.0*cloud+2.8*blotch+2.0*scale+1.45*dust
        base+=grit*12+grain*5+micro*2.7-peat*9+quartz*7
        base-=7*sediment+12*flank+28*border+3*sandy
        base+=(-10+2*cloud+4*scale-6*sediment)*bump-5*shoulder
        base+=14*sat((grit*.75+micro*.55+dust*.5-1.5)*1.5)
        warmth=noise(.016)*2+3*sediment+2*cloud
        if kind=='corduroy':warmth+=3*bump
    elif kind=='granite':
        # Flamed salt-and-pepper granite. Dark mica, pale feldspar and quartz.
        macro=2.7*cloud+2*blotch+1.4*scale+.8*dust
        mica=sat((-.71-mineral-.05*scale)*1.95)
        base=macro+2.8+grit*15+grain*3+micro*1.1+dust*1.2+27*quartz-62*mica-3*sandy
        base-=sediment*4+flank*(17+15*cloud)+border*19
        warmth=noise(.025)*1.15+.70*dust+grain*.8+3.1*sediment+2.5*flank-1.7
    elif kind=='basalt':
        base=grit*2.7+grain*1.6+micro*1.3+dust*1.3+scale*1.1+1.5*cloud+blotch*1.7-5*flank-19*border
        warmth=cloud*.5+.3*dust
    else:
        base=grit*10+grain*5+micro*3+dust*1.6+scale*2+cloud*2+1.9*blotch+quartz*4-peat*7-7*flank-17*border
        warmth=scale*1.1+.94*grain
    base-=stainmap*(6+5*sediment+1.2*scale)
    # Calcium deposits, tar and street grit; coarse chips have irregular edges.
    crumbs=np.zeros((h,w),np.float32)
    for i in range(int((x1-x0)*(y1-y0)*210)):
        p=rng.integers((0,0),(w,h))
        r=min(.006,rng.exponential(.0011)+.00032)*density
        cv2.ellipse(crumbs,tuple(p),(max(1,round(r)),max(1,round(r*rng.uniform(.25,.82)))),rng.uniform(0,180),0,360,float(rng.choice([-1,1]))*rng.uniform(15,82),-1)
    crumbs=cv2.GaussianBlur(crumbs,(5,5),max(.39,.00024*density))
    base+=crumbs*(.78+.24*micro)
    # Differential darkening on traffic-polished areas
    if tactile:
        broad=np.abs(x*-sin(B)+y*cos(B)-.096)
        inlay=sat((.102-broad+.0015*cloud+.0022*scale+.001*dust)*250)
        base+=inlay*bump*(11+2.7*dust+4*cloud)
        warmth-=inlay*(1.5+sat(.6+cloud*.39)*9)*bump
        # Powdery edge spalls on the worn ribs and truncated domes
        base+=sat((dust*.54+scale*.48+micro*.66+grain*.49-1.05)*2.5)*shoulder*23
        base-=bump*(sat(.37+.49*noise(.024)+.18*dust)*8.5)
        if kind=='studs':
            base-=stain(-.229,-.327,.06,.112)*(17+9*cloud)
            base-=stain(.586,.545,.09,.087)*(14+7*cloud)
        if kind=='corduroy':
            warmth+=bump*(1.3+1.8*scale)
            base-=10*stain(.015,.007,.134,.081)
    worn=noise(.005)
    scale2=noise(.072)
    spill=sat(.17+.38*scale2+.12*cloud+.14*scale+.05*dust)**2
    base-=spill*(5.3+2.8*worn+3.9*grit)
    warmth+=2.1*spill
    rgb=[]
    for i,c in enumerate(t['albedo']):
        col=c+base+warmth*(.55,.03,-.88)[i]
        rgb.append(np.clip(col,6,255).astype('uint8'))
    file=str(folder/(t['name']+'.png'))
    cv2.imwrite(file,cv2.merge(rgb[::-1]),[cv2.IMWRITE_PNG_COMPRESSION,2])
if __name__=='__main__':
    start=time.time()
    for i,t in enumerate(schedule()):
        if len(sys.argv)>1 and not any(j in t['name'] for j in sys.argv[1:]):continue
        surface(t)
        if i%10==0: print(i,t['name'],round(time.time()-start,2),flush=True)
