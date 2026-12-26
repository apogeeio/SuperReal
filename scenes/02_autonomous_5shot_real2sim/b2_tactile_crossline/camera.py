"""Numerical camera finish, applied only to the Cycles output."""
from pathlib import Path
import sys
import cv2
import numpy as np
cv2.setNumThreads(1)

def finish(source,dest,seed=3931):
    image=cv2.imread(source).astype(np.float32)
    h,w=image.shape[:2]
    rng=np.random.default_rng(seed)
    def sat(x):return np.clip(x,0,1)
    def blur(x,s):return cv2.GaussianBlur(x,(0,0),s)
    def noise(s=1):
        grid=rng.standard_normal((int(h/s),int(w/s)),dtype='f')
        return cv2.resize(grid,(w,h),interpolation=cv2.INTER_CUBIC)
    u=(np.arange(w,dtype='f')[None,:]-.5*w)/w
    v=np.arange(h,dtype='f')[:,None]/h
    rr=(u**2+(v-.5)**2)*2
    # Broad sky reflection, gentle color shading and lens falloff
    falloff=1-.038*rr+.013*np.cos(u*4.7)+.014*np.sin(4.3*v)
    image*=falloff[:,:,None]
    image[:,:,0]+=2.1*np.cos(4*u+1)*np.sin(v*3.5)-1.05
    image[:,:,2]-=1.2
    image=(image-145)*.945+145
    # Mild focus falloff on the far field
    far=sat((.30-v)/.28)**1.24
    pix=blur(image,.81)
    image+=(pix-image)*(.045+far[:,:,None]*.71)
    luma=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    low=blur(luma,.85)
    med=blur(luma,6.0)
    resolved=sat(blur(np.abs(luma-low),2.2)/9)
    crisp=(.24+.44*resolved)*(luma-low)+.1*(low-med)
    mono=(noise()*(2.6+resolved*3.2)+1.04*noise(1.9)+.58*noise(3.9))*(1-.14*far)
    image+=(crisp+mono)[:,:,None]
    for k in range(3):
        image[:,:,k]+=noise(2.65)*.82+noise(6)*.55
    # 4:2:0 image transfer
    output=cv2.imdecode(cv2.imencode('.jpg',np.clip(image+.5,0,255).astype('uint8'),[cv2.IMWRITE_JPEG_QUALITY,94])[1],cv2.IMREAD_COLOR)
    cv2.imwrite(dest,output)
if __name__=='__main__':
    finish(*sys.argv[1:3])
