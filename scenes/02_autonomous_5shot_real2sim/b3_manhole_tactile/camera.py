"""Forward camera fit from manually assigned stone lattice points. No image input."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
# x y coords in units of one paver
marks=np.array([
[1,0,920,1314],[0,1,311,963],[1,1,728,868],
[0,2,304,667],[1,2,591,619],[0,3,282,486],[1,3,548,454],[0,4,271,354],[1,4,500,334],[0,5,262,263],[1,5,465,247],[0,6,257,199],[1,6,431,181],[0,7,242,146],[1,7,406,129],
[0,8,238,100],[1,8,384,84],[0,9,235,60],[1,9,368,49],[0,10,233,28],[1,10,354,18],[2,7,561,110],[3,7,710,93],[4,7,856,77],[5,7,1001,61],[-1,8,85,118],[-1,6,58,222],[-1,4,10,390]
])
def mat(a):
 f,tilt,pan,roll,x,y,z=a[:7]
 R=Rotation.from_euler('xyz',[tilt,roll,pan],degrees=True).as_matrix()
 return f,R,np.array([x,y,z])
def project(a,xy):
 f,R,pos=mat(a)
 d=(np.column_stack([xy,np.zeros(len(xy))])-pos)@R
 return d[:,:2]*np.array([-f,f])/d[:,2:]+[540,720]
def solve():
 f=lambda a: ((project(a,marks[:,:2])-marks[:,2:])/(1+marks[:,1:2]*.06)).ravel()
 return least_squares(f,[950,50,10,0,0,-.8,2.2],loss='soft_l1',f_scale=4).x
if __name__=='__main__':
 a=solve()
 print(a)
 print(np.column_stack([marks,project(a,marks[:,:2]).round(1)]))
