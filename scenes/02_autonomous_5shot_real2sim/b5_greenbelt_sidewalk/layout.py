import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
# Positions hand estimated at paving joints. World origin near bottom of frame.
data=[]
for j,(x,y,u,v) in enumerate([(498,1024,710,1103),(658,713,832,765),(762,513,915,539),(839,365,966,386),(891,257,994,268),(936,171,1025,178),(971,97,1049,105)]):
    data.extend([(0,j,x,y),(1,j,u,v)])
for j,(x,y,u,v) in enumerate([(623,1348,0,0),(779,914,1001,981),(876,643,1062,684),(940,461,0,0),(985,326,0,0),(1020,224,0,0),(1044,142,0,0)]):
    data.append((1,j-.5,x,y))
    if u:data.append((2,j-.5,u,v))
data=np.array(data)
def trans(param):
    cx,cy,cz,yaw,tilt,roll,f,L=param
    M=Rotation.from_euler('ZXY',[yaw,90-tilt,roll],degrees=True).as_matrix()
    return np.array([cx,cy,cz]), M, f,L
def proj(world,p):
    pos,M,f,L=trans(p)
    vx,vy,vz=((np.array(world)-pos)@M).T
    return np.array([540-f*vx/vz,720+f*vy/vz]).T
def err(p):
    pos,M,f,L=trans(p)
    points=proj([(x*.3,j*L,0) for x,j,u,v in data],p)
    return (points-data[:,2:]).flatten()
if __name__=='__main__':
    p=least_squares(err,[.65,-1.1,1.5,25,40,0,1100,.6]).x
    print(p,err(p).round(1).reshape(-1,2))
    pos,M,f,L=trans(p)
    for v in np.eye(3):
        print(proj(v+pos,p))
    print('top',proj([[0,7*L,0],[1*.3,7*L,0]],p))

p=np.array([.4264,-.63455,1.37286,20.6555,46.3275,4.6362,1119.63,.61662])
def table():
 for x in [0,-.5,-1,-1.5,-2,-2.5,-3]:
    print('x',x)
    for y in np.arange(-.5,6,.5):
        print(y,*proj([[x,y,z] for z in [0,.35]],p).round().astype(int))
def residual(a):
 p0=err(a)
 p1=[]
 for x,pts in [(0,[(306,1440),(495,1022),(654,713),(757,513),(839,365),(1014,0)]),(.3,[(593,1440),(711,1104),(833,765),(913,540),(962,386),(996,265),(1045,106)]),(.6,[(900,1440),(971,1128),(1001,981),(1062,684),(1080,566)])]:
    (x1,y1),(x2,y2)=proj([[x,-.6,0],[x,7,0]],a)
    for c,d in pts: p1.append((x1+(x2-x1)*(d-y1)/(y2-y1)-c)*1.8)
 return np.r_[p0,p1,(proj([-1.52,1.89,.66],a)-[249,0])*.5,(a[6]-1120)/10]
if __name__=='__main__':
 r=least_squares(residual,p)
 print(r.x,r.fun.round())
