"""Extrude cold-plastic lines using the metric paving schedule."""
from paving import *
from pathlib import Path
import numpy as np,cv2
cv2.setNumThreads(1)
folder=Path('surfaces')
folder.mkdir(exist_ok=True)
sat=lambda a:np.clip(a,0,1)
# heading, lateral set-out, width, start and end chainage, nominal layer height
lines=[
 (B,.096,.198,-1.79,1.79,.0019),
 (.7425,.959,.099,-1.47,1.94,.00115),
 (-.79325,1.244,.085,-2.28,1.18,.00135)]
def manufacture(index):
    a,offset,width,start,end,depth=lines[index]
    rng=np.random.default_rng(2217+index*853)
    res=1950 if index==0 else 1250
    w,h=round((end-start)*res),round(width*res)
    def noise(s,sy=None):
        if s<1/res and not sy:return rng.standard_normal((h,w),dtype='f')
        ns=rng.standard_normal((max(2,round(width/(sy or s))),round((end-start)/s)),dtype='f')
        return cv2.resize(ns,(w,h),interpolation=cv2.INTER_CUBIC)*1.15
    def edge_noise(s,f=1):
        return cv2.resize(rng.standard_normal((1,round((end-start)/s)),dtype='f'),(w,1),interpolation=cv2.INTER_CUBIC)*f
    def rim():
        return edge_noise(.063,.00145)+edge_noise(.022,.00078)+edge_noise(.006,.00055)+edge_noise(.002,.00054)+edge_noise(.0008,.00046)
    def spot(loc,scale):
        return np.exp(-((u-loc)/scale)**2)
    u=np.linspace(start,end,w,dtype='f')[None,:]
    p=np.linspace(0,1,h,dtype='f')[:,None]
    lo=offset-width/2+rim()
    hi=offset+width/2+rim()
    if index==0:
        lo+=.031*spot(-.209,.026)+.011*spot(-.023,.018)-.005*spot(-.137,.051)+.007*spot(.086,.044)
        hi+=.0037*spot(.155,.08)-.004*spot(-.174,.086)-.013*spot(.111,.019)
        lo+=edge_noise(.007,.0044)*spot(.023,.138)
        hi+=edge_noise(.009,.003)*spot(.144,.169)
    if index==2:
        lo-=.044*spot(-.019,.06)+edge_noise(.012,.008)*spot(.002,.089)
        hi+=.011*spot(-.025,.051)
    v=lo+(hi-lo)*p
    margin=np.minimum(v-lo,hi-v)
    x,y=pt(u,v,a,(0,0))
    # Mechanical clearance over all of the raised pavers intersected by this run
    pressure=np.zeros((h,w),'f')
    hull=np.ones((h,w),'f')
    joint=np.ones((h,w),'f')
    for t in schedule():
        local=[uv(*q,a,(0,0)) for q in t['poly']]
        xl,yl=np.min(local,axis=0);xh,yh=np.max(local,axis=0)
        if xl>end or xh<start or yl>offset+width/2+.1 or yh<offset-width/2-.1:continue
        i=max(0,int((xl-start-.014)*res));j=min(w,int((xh-start+.014)*res))
        if i>=j:continue
        region=np.s_[:,i:j]
        lu,lv=u[:,i:j],v[region]
        ds=1
        for k,(qx,qy) in enumerate(local):
            px,py=local[k-1];dx,dy=qx-px,qy-py
            ds=np.minimum(ds,((lv-py)*dx-(lu-px)*dy)/max(1e-6,hypot(dx,dy)))
        joint[region]=np.minimum(joint[region],np.abs(ds))
        if not t['bumps']:continue
        origin=uv(*O,a,(0,0))
        for xx,yy,r,half,alpha,height in relief(t):
            x0,y0=pt(xx,yy,A-a,origin)
            if abs(y0-offset)>width/2+half+r+.075:continue
            dx,dy=uv(lu,lv,A+alpha-a,(x0,y0))
            d=np.hypot(np.maximum(np.abs(dx)-half,0),dy)-r
            hull[region]=np.minimum(hull[region],d)
            pressure[region]=np.maximum(pressure[region],sat((.0004-d)/.0046)*height)
    sand=noise(.00049);chips=noise(.00125);dirt=noise(.0034);n11=noise(.012)
    n32=noise(.032);n53=noise(.063);n80=noise(.131)
    seam=sat(1-joint/.0042)
    bulge=sat(1-np.maximum(hull,0)/.010)
    micro=.22*sand+.27*chips+.13*dirt+.18*n11+.2*n32
    abrasion=sat(.41+.28*n53+.13*n11+.17*dirt+.19*n32+.5*micro)
    sidewall=sat(1-np.abs(hull-.00056)/.006)
    stress=sat(-hull/.006+micro*.35)
    # Binder pools around raised geometry then wears through at the crowns.
    z=depth+(.00019*n32+.00011*n11+.00011*dirt+.00009*chips)
    z-=seam*(.00043 if index else .00022)
    z+=bulge*(.00057+.00022*n11)+pressure*(.32+.26*n32+.24*n11+.19*dirt+.1*chips)
    z+=.00014*noise(.033,.001)
    z-=.00045*sat(1-margin/.002)
    if index==2:
        s=np.abs(x*-sin(lines[1][0])+y*cos(lines[1][0])-lines[1][1])
        z+=.0010*sat((.064-s)/.018)
    z[0,:]=-.00072;z[-1,:]=-.00072
    # Localized loss at exposed edges and embedded small chips in the traffic band
    ragged=noise(.0018)
    scab=sat(1-margin/.009)*(1+.33*chips+.16*dirt+.18*n11)+.5*sidewall*abrasion
    pits=sat((chips*.57+sand*.82+dirt*.35+.35*n11+.15*n32-2.17)*2)
    thin=sat((scab-1.07)*3)+.59*pits
    z-=.0026*sat((scab-1.15)*4)
    if index==0:
        tint=sat(.32+.14*n80+.14*n53+.1*n32+.2*n11+.11*dirt+.19*noise(.034,.009))
        tint+=.43*spot(.461,.09)+.22*spot(-.312,.085)
    else:tint=sat(.32+.12*n80+.08*n53+.09*n32+.14*n11+.1*dirt)
    tone=3.3*sand+2.1*chips+1.46*dirt+.9*n11+1.3*n32+1.2*n53+.7*n80
    tone+=noise(.034,.0015)*1.4+noise(.088,.004)*1.3
    tone-=.72*seam+11*tint+15*scab+5*thin+9*sidewall+23*stress
    tone-=sat(1-margin/.0014)*12+pits*(13+29*tint)
    # Faint rubber transfers with broken striations
    flake=np.zeros((h,w),'f')
    for i in range(int((end-start)*width*2000)):
        p0=tuple(rng.integers((0,0),(w,h)))
        r=min(.0039,rng.exponential(.00054)+.00018)*res
        cv2.ellipse(flake,p0,(round(r),round(.57*r)),rng.uniform(0,180),0,360,rng.uniform(-77,27),-1)
    for i in range(29):
        q0=rng.integers((0,0),(w,h))
        q1=q0+rng.integers((-100,-28),(100,28))
        cv2.line(flake,tuple(q0),tuple(q1),rng.uniform(-24,14),1)
    tone+=flake*sat(.68+.24*chips+.19*dirt+.22*n11)
    if index==0:
        base=(241,196,142)
    else:base=(234,191,136)
    img=[]
    for k,c in enumerate(base):
        value=c+tone+(1,.2,-1)[k]*(1.6*n53+1.1*n11+1.9*sand-3*tint-11*stress)
        img.append(np.clip(value,0,255).astype('uint8'))
    count=max(1,round(.00135*res))
    yy=np.r_[np.arange(0,h-1,count),h-1]
    xx=np.arange(0,w,count)
    coords=np.stack([q[yy][:,xx] for q in (x,y,z)],axis=-1)
    np.savez(folder/('Mark_%d.npz'%index),coords=coords.astype('f'),u=xx/(w-1),v=yy/(h-1))
    cv2.imwrite(str(folder/('Mark_%d.png'%index)),cv2.merge(img[::-1])[::-1],[cv2.IMWRITE_PNG_COMPRESSION,2])
if __name__=='__main__':
    for i in range(len(lines)):manufacture(i)
