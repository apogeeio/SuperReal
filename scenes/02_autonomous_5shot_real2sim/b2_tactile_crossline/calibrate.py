# Optical fit to a nominal 300 mm tile and manually estimated joint positions
from scipy.optimize import least_squares
import numpy as np
from math import *
def model(params):
 x,y,theta,a,roll,d,f,L1,L2,phi,w,wd,u3,dd = params
 def proj(X,Y,z=0):
  depth=d+Y*sin(a)-z*cos(a)
  u=f*X/depth
  v=-f*(Y*cos(a)+z*sin(a))/depth
  return np.array([540+u*cos(roll)-v*sin(roll),720+u*sin(roll)+v*cos(roll)])
 def grid(u,v):
  return proj(x+u*cos(theta)-v*sin(theta),y+u*sin(theta)+v*cos(theta))
 return proj,grid
def run(p, verbose=False):
 x,y,theta,a,roll,d,f,L1,L2,phi,w,wd,u3,dd=p
 proj,grid=model(p)
 errors=[]
 for u,top,bottom in [
 (-dd,(-28,985),(154,1201)),(0,(207,814),(385,1005)),(L1,(355,706),(535,866)),(L1+L2,(539,568),(721,704)),(L1+L2+.3,(705,450),(891,556)),(L1+L2+.6,(841,348),(1024,439)),(L1+L2+.9,(959,264),None)]:
  if verbose:print(round(u,4),grid(u,w),grid(u,0))
  errors.extend(grid(u,w)-top)
  if bottom: errors.extend(grid(u,0)-bottom)
 # first parallel row
 for u,v,pt in [(L1+L2,w+wd,(389,458)),(L1+L2+.6,w+wd,(684,269)),(L1+L2-u3,w+2*wd,(80,462)),(L1+L2+.6-u3,w+2*wd,(415,276)),(L1+L2+1.2-u3,w+2*wd,(674,137))]:
  if verbose:print('row',grid(u,v),pt)
  errors.extend((grid(u,v)-pt)*.75)
 # constant horizontal vanishing direction from scene joints
 for u1,v1,u2,v2 in [(0,1420,1080,1417),(356,1034,1080,1024),(670,756,1080,748),(900,549,1080,544),(0,108,401,96),(0,280,366,273),(0,402,200,399)]:
  c=cos(roll);s=sin(roll)
  a1=proj(20*cos(phi),20*sin(phi))-proj(0,0)
  van=np.array([540,720])+a1*((d+20*sin(phi)*sin(a))/(20*sin(phi)*sin(a)))
  errors.append((v2-v1)-(u2-u1)*(van[1]-v1)/(van[0]-u1))
 errors.extend([(wd-.3)*300,(w-.3)*150,(dd-.3)*100])
 errors.append((roll)/0.015)
 return errors
p=least_squares(run,[-.14,-.3,.78,.65,.003,1.5,1300,.22,.26,.02,.31,.3,.24,.3]).x
print(p)
print(np.round(run(p,True),1))
proj,grid=model(p)
def line(ang,h,tg):
 xx,yy=np.array(tg).T
 aa=proj(-.5*cos(ang)-h*sin(ang),-.5*sin(ang)+h*cos(ang))
 bb=proj(.5*cos(ang)-h*sin(ang),.5*sin(ang)+h*cos(ang))
 return ((xx-aa[0])*(bb[1]-aa[1])-(yy-aa[1])*(bb[0]-aa[0]))/np.linalg.norm(bb-aa)
def fitLine(tg,init):
 opt=least_squares(lambda q:line(*q,tg),init)
 print(opt.x,np.round(opt.fun,1))
for pts,guess in [
 ([(0,665),(540,657),(1080,644)],(-.03,.09)),
 ([(0,397),(383,195),(780,0)],(.74,.62)),
 ([(457,0),(746,112),(1080,242)],(-.74,.91)),
 ([(0,1420),(1080,1417)],(-.04,-.6)),
 ([(356,1034),(1080,1024)],(-.04,-.4)),
 ([(670,756),(1080,748)],(-.04,0)),
 ([(900,549),(1080,544)],(-.04,.3)),
 ([(0,108),(401,96)],(-.04,1.2)),
 ([(0,280),(366,273)],(-.04,.9)),
 ([(0,402),(200,399)],(-.04,.6)),
 ([(212,1418),(257,1114)],(1.5,.23)),
 ([(928,1025),(980,1417)],(1.5,-.37)),
 ([(601,1030),(595,823)],(1.5,-.05)),
 ([(0,731),(119,871)],(1.5,.55)),
 ([(420,0),(361,306)],(1.5,.27)),
 ([(146,0),(0,280)],(1.5,.8)),
 ([(562,0),(557,196)],(1.5,0)),
 ([(702,0),(718,112)],(1.5,-.3)),
 ([(844,0),(858,38)],(1.5,-.6))]:
 fitLine(pts,guess)
print('offset e2 @ .9',-p[0]*sin(p[2])+p[1]*cos(p[2])+.876)
for ang,h,w in [(-.034,.093,.186),(.742,.958,.073),(-.793,1.235,.066)]:
 for hh in [h-w/2,h+w/2]:
  print('paint',ang,hh,'a',proj(-hh*sin(ang),hh*cos(ang)),'b',proj(cos(ang)-hh*sin(ang),sin(ang)+hh*cos(ang)))
for v in [0,.29,.583,.876]:
 print('row',v)
 for u in [-.6,-.3,0,.2,.495,.795,1.095,1.395,1.695,1.995,2.295]:
  print(round(u,2),np.round(grid(u,v)).astype(int),end=' ')
 print()
for ang,h,w in [(-.034,.093,.2),(.742,.958,.102),(-.793,1.235,.08)]:
 for hh in [h-w/2,h+w/2]:
  aa=proj(-hh*sin(ang),hh*cos(ang))
  bb=proj(cos(ang)-hh*sin(ang),sin(ang)+hh*cos(ang))
  print('edges',np.round(aa[1]+(bb[1]-aa[1])/(bb[0]-aa[0])*(np.array([0,380,540,780,1080])-aa[0]),1))
for l,r in [(.199,.495),(.495,.795)]:
 for v in [.255,.182,.109,.036]:
  print([np.round(grid(u,v),1) for u in [l+.036,r-.036]])
