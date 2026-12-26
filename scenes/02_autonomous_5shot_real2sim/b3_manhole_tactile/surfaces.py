"""Millimetre-scale aggregate, stone weathering and enamel maps. No photo inputs."""
import cv2 as cv, numpy as np
from math import sin,cos,pi
from pathlib import Path
cv.setNumThreads(3)
rng=np.random.default_rng(814175)
U=rng.uniform
def save(name,a):
    cv.imwrite(name+'.png',np.uint8(np.clip(a,0,255))[::-1,...] if a.ndim==2 else np.uint8(np.clip(a,0,255))[::-1,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,2])
def noise(h,w,s,sy=None,mode=cv.INTER_CUBIC):
    return cv.resize(rng.standard_normal((max(2,round(h/(sy or s))),max(2,round(w/s))),dtype=np.float32),(w,h),interpolation=mode)
def clamp(a):
    return np.clip(a,0,1)
def mix(c,d,m):
    c+= (np.asarray(d,np.float32)-c)*m[...,None]
def rock(warm):
    n=3072; N=lambda a:noise(n,n,a)
    def flecks(size,tone,span):
        a=N(size)+N(.52*size)*.37+N(1)*.19
        return clamp((a-tone)*span)
    # Crystals in flame-finished granite, from fines up to a few millimetres.
    if warm:
        base=[205,178,148]; b=1.99
    else:
        base=[176,175,171]; b=2.34
    dark=flecks(b,.96,1.45)
    quartz=flecks(b*1.23,.57,1.9)
    mica=flecks(b*.59,1.15,2.4)
    pits=flecks(1.45,1.89,2.7)
    veins=N(65)*.6+N(310)*.3+N(20)*.3
    cloud=N(12)*3.6+N(5)*3+N(100)*2.1+N(478)*3.4+veins*4
    dull=N(1)*12+N(1.48)*14+N(2.6)*7
    grain=(quartz*.65-dark*1.31-mica*.91-pits*.99+.105)*(53 if warm else 77)
    col=np.array(base,np.float32)+(cloud+dull+grain)[...,None]
    col+=(N(4.75)*1.5+N(12)*1.6+N(132)*1.5)[...,None]*np.array([1,0,-1],np.float32)
    H=136+N(1)*17+N(1.9)*21+N(3.5)*15-pits*77-mica*20-dark*19+quartz*18+cloud
    if warm:
        spall=clamp(((N(30)*.53+N(13)*.5+N(4)*.27+N(2)*.21+N(80)*.36)-1.77)*4)
        mix(col,np.array([165,162,162],np.float32)+(grain*.6+dull*.6+cloud)[...,None],spall*.87)
        H-=spall*57
    skin='sand' if warm else 'salt'
    save(skin,col); save(skin+'Relief',H)
def sheet():
    # 4 coated access panels, coordinate range x=[0,5.5], y=[1.2,7.2]
    r=672; w,h=int(r*5.5),6*r
    N=lambda a:noise(h,w,a)
    grains=N(1)*4+N(2)*2+N(5)*1.13
    macro=N(85)*1.07+N(248)*2+N(38)*1.5+N(19)*.94
    erosion=N(12)*.48+N(4)*.33+N(2)*.42+N(36)*.51+N(88)*.19
    x=np.arange(w,dtype=np.float32)[None,:]/r
    y=np.arange(h,dtype=np.float32)[:,None]/r+1.2
    ledge=np.exp(-(y-1.36)*14)+np.exp(-(6.94-y)*13)+np.exp(-(x-1)*14).clip(0,1)
    blur=clamp(erosion+.16*N(130)-1.07+ledge*.52)
    patina=clamp(.78+erosion*.5+macro*.05)
    pock=clamp((erosion+N(2)*.46-1.94+ledge*.36)*3.5)
    base=np.array([149,159,169],np.float32)
    col=base+(grains+macro+3.0*(y-3)/2-ledge*5-3*patina-blur*6.2-pock*32)[...,None]
    col+=N(98)[...,None]*np.array([1.32,.26,-.76],np.float32)
    H=124+grains*4+macro*2-35*pock
    mask=np.zeros((h,w),np.float32)
    # scattered abrasion, white grit and embedded tar, grouped along handling seams
    def spot(xo,yo,dx,dy,v=1):
        cv.ellipse(mask,(int(xo*r),int((yo-1.2)*r)),(max(1,int(dx*r)),max(1,int(dy*r))),float(U(-13,13)),0,360,float(v),-1)
    def trail(xo,yo,dx,dy,s,k):
        for _ in range(k):
            t=U(.05,1)**2
            spot(xo+rng.normal()*dx,yo+rng.normal()*dy,s*t,s*t*U(.39,1.41),U(.27,1.))
    for j in range(1160):
        xo=U(1,5.25);yo=U(1.34,6.95);s=U(.001,.0066)
        trail(xo,yo,s,s,s,4)
    for j in range(1,6):
        for k in range(13):
            trail(1.02*j,U(1.38,6.97),.018,.044,.008,11)
    for point in [(1.99,2.87,.041,.041,.009,44),(2.1,6.28,.05,.06,.018,25),(1.86,6.21,.026,.01,.012,6),(1.68,1.58,.009,.007,.008,12),(1.77,4.12,.002,.024,.008,5),(2.82,4.9,.037,.032,.008,9),(1.945,1.548,.038,.059,.009,37)]:trail(*point)
    for j in range(1,6):
        for k in range(8): trail(j+U(-.2,.2),6.90,.045,.05,.018,23)
    for px,py,s in [(1.51,2.97,.011),(1.61,2.96,.02),(1.645,2.92,.019),(1.632,2.94,.025),(1.531,3.016,.006),(1.592,2.98,.016),(2.1,6.34,.015),(1.17,4.11,.013)]:
        trail(px+.37 if px<1.7 and py<3.1 else px,py-.12 if py<3.1 else py,s*.73,s*.76,s*.77,14)
    mix(col,np.array([217,212,204],np.float32)+(grains+macro)[...,None],clamp(mask*(1+erosion*.59))*.84)
    H-=mask*26;mask*=0
    for j in range(74):
        xo=U(1,5.35);yo=U(1.4,6.94);s=U(.002,.013);trail(xo,yo,s,s,s,6)
    for pt in [(2.12,1.72,.026,.031,.008,24),(2.62,3.42,.044,.016,.012,24),(1.11,3.1,.045,.012,.01,10),(1.08,3.99,.018,.05,.017,30),(1.15,1.52,.15,.014,.016,19)]:trail(*pt)
    mix(col,[52,56,59],mask*clamp(.5+erosion*.24))
    mask*=0
    for pt in [(1.49,2.72,.004,.004,.01,6),(2.61,3.39,.003,.004,.012,4),(2.33,4.62,.004,.004,.006,3)]:trail(*pt)
    mix(col,[242,196,85],mask)
    mask*=0
    # thin parallel drag marks
    for j in range(114):
        xo=int(U(1.05,5.2)*r);yo=int(U(.17,5.7)*r);ang=U(0,6.28);d=U(.02,.23)*r
        for _ in range(int(U(1,6))):
            xo+=int(U(-6,6));yo+=int(U(-5,5));cv.line(mask,(xo,yo),(int(xo+d*cos(ang)),int(yo+d*sin(ang))),float(U(.07,.28)),int(U(1,3)))
    mix(col,[220,219,216],mask*clamp(.39+erosion*.55))
    # patchy paint loss along joints
    for j in range(1,6):
        e=clamp(1-np.abs(x-(j*1.02))/((.008 if j!=2 else .019)))
        k=clamp((erosion+.6*N(8)-.55)*1.25)*e
        mix(col,[193,195,190],k*.65)
    save('coat',col);save('coatRelief',H)
def warning():
    n=1536; N=lambda s:noise(n,n,s)
    k=N(2.6)+N(6)*.66+N(14)*.86+N(35)*.65+N(80)*.55
    pits=clamp((k-3.3)*2)
    grit=N(1)*7+N(3)*4+N(18)*3+N(46)*3
    col=np.array([253,202,88],np.float32)+(grit+5)[...,None]
    mix(col,np.array([133,128,126],np.float32)+grit[...,None]*2,pits)
    save('signal',col); save('signalRelief',120+grit*2.2-pits*67)
if __name__=='__main__':
    rock(False);rock(True);warning();sheet()
