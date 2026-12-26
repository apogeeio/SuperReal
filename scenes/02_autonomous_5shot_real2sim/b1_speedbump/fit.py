import numpy as np
from scipy.optimize import least_squares
def proj(p,x,v,z=0):
 f,tilt,roll,yaw,h,cx,cy=p[:7]
 c,s=np.cos(tilt),np.sin(tilt)
 a,b=np.cos(roll),np.sin(roll)
 u,w=np.cos(yaw),np.sin(yaw)
 xx=(x-.5)*u-v*w+cx
 yy=(x-.5)*w+v*u+cy
 d=yy*c+(h-z)*s
 vv=yy*s-(h-z)*c
 return np.array([720+f*(xx*a-vv*b)/d,540-f*(xx*b+vv*a)/d])
def height(x,p):
 t=np.abs((x-p[8])/np.where(x>p[8],1-p[8],p[8]))
 return p[7]*np.where(t<.24,1-t*t/.48,(1-t)+.12)/1.12
# heights adjusted at bottom
ends=np.array([[220,1065,1502,887],[247,801,1402,639],[258,708,1357,545],[266,598,1294,433],[314,256,1151,144],[340,42,1070,-53]])
inner=[[(350,1049),(750,996),(960,965),(1300,906)],[(565,746),(762,718),(1250,665)],[(560,651),(765,612),(1240,578)],[(455,557),(740,494),(1000,464)],[(518,205),(690,164),(755,155),(1010,151)],[(474,2)]]
def err(p,display=False):
 X=np.linspace(0,1,201)
 out=[]
 for i,v in enumerate([0,*p[9:]]):
  x,y=proj(p,X,v,height(X,p)*(i!=0))
  edge=np.array([x[0],y[0],x[-1],y[-1]])
  out.extend((edge-ends[i])/([6,5,32,9] if i==0 else [5,7,5,7] if i!=5 else [5,7,9,20]))
  pts=np.array(inner[i]); pred=np.interp(pts[:,0],x,y)
  out.extend((pred-pts[:,1])/6)
  if display:print(i,edge.round(1),np.stack([pts[:,0],pts[:,1],pred,pred-pts[:,1]],axis=1).round(1))
 out.extend([(p[0]-1520)/420,p[3]/.05,(p[7]-.07)/.03,(p[8]-.49)/.03])
 return np.array(out)
if __name__=='__main__':
 p0=[1500,.85,.135,.00,1.20,.12,.50,.067,.49,.2,.3,.43,.91,1.34]
 res=least_squares(err,p0)
 print(res.x)
 err(res.x,True)
