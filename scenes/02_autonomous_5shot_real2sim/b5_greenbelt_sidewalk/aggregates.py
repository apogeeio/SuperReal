"""Deterministic, tileable millimetre-scale aggregate and leaf mould fields."""
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
R=np.random.default_rng(79)
N=2400
yy,xx=np.mgrid[0:N,0:N].astype('f')/N
def rand(m=N):
    return R.standard_normal((m,m),dtype='f')
def field(m):
    if m==N: return rand()
    z=map_coordinates(rand(m),[yy*m,xx*m],order=1,mode='grid-wrap')
    return (z-z.mean())/z.std()
def smooth(a,s=.6):return gaussian_filter(a,s,mode='wrap')
def bits(a):return np.clip(a,0,1)
def save(name,c):
    Image.fromarray(np.clip(c,0,255).astype('uint8')).save(name+'.png',compress_level=2)
def granite():
    w=rand()
    veins=field(7)*2.5+field(27)*2.3+field(89)*1.9
    minerals=.65*field(353)+.67*field(820)+.38*field(1600)+.23*w
    exc=bits((minerals-.96)*4.1)
    quartz=bits((-.16-minerals)*2.9)
    fleck=bits((field(933)+.4*w-1.22)*3.2)
    iron=bits((field(81)+.56*field(570)-2.75)*2.7)
    tone=165+veins+34*quartz-99*exc-48*fleck+8*w+13*field(978)+7*field(206)
    tint=2.2*field(25)+field(278)*2.5
    save('gneiss',np.stack([tone+3+tint-21*iron,tone+1-45*iron,tone-3-tint-56*iron],2))
    save('cleave',134+13*field(215)+20*field(480)+17*w-53*fleck+13*quartz-16*exc)
def earth():
    a=field(14)
    b=field(51)
    c=field(177)
    w=rand()
    d=field(498)+.67*field(1330)+.34*w
    loam=a*15+b*15+c*13+d*12
    gravel=bits((d*.38+.85*field(300)-1.54)*4.5)
    sand=bits((d-.93)*3)
    moss=bits((a*.64+.64*b+.4*c+.27*d-1.10)*3)
    damp=bits((field(8)+c*.25-.84)*1.7)
    tone=86+loam+23*sand+51*gravel-15*damp+11*w
    r=tone+16-31*moss-12*gravel
    g=tone-3+7*moss
    b=tone-20-36*moss+8*gravel
    save('loam',np.stack([r,g,b],2))
    save('granules',117+loam*.76+21*sand+44*gravel+11*w)
granite()
earth()
