"""Compact-camera response for the Cycles linear-light integration (display RGB)."""
import sys,cv2 as cv,numpy as np
src,dst=sys.argv[1:3]
rng=np.random.default_rng(5832)
I=cv.imread(src,-1).astype(np.float32)/257
h,w=I.shape[:2]
y,x=np.mgrid[0:h,0:w].astype('float32')/h
def gauss(im,s):return cv.GaussianBlur(im,(0,0),s)
def blend(a,b,t):return a+(b-a)*np.clip(t,0,1)[...,None]
# compact lens and multi-frame image fusion
I=blend(I,gauss(I,.86),1.47-4.5*y)
I=blend(I,gauss(I,.65),.088+.333*y)
I=gauss(I,.31)
I+=(I-gauss(I,1.65))*.308
var=gauss((I[:,:,1]-gauss(I[:,:,1],.84))**2,4)
detail=(I-gauss(I,.72))
sensitivity=np.clip((np.sqrt(var)-1)/7,0,1)*np.clip(y*4.9-.35,0,1)
I+=detail*(.22+.12*sensitivity[...,None])
I+=rng.standard_normal((h,w,1),np.float32)*sensitivity[...,None]*4.65
I=(I-170)*.842+168.6
I=I*(1-.066*((x-.375)**2+(y-.48)**2))[...,None]+np.array((-.34,-.04,.42),np.float32)
I+=rng.normal(0,3.16,(h,w,1)).astype('float32')+rng.normal(0,1.94,(h,w,3)).astype('float32')
_,jpg=cv.imencode('.jpg',np.clip(I+.5,0,255).astype('uint8'),[cv.IMWRITE_JPEG_QUALITY,93])
cv.imwrite(dst,cv.imdecode(jpg,1))
