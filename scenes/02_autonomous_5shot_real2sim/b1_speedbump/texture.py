"""Generate material maps entirely from geometry, random fields and pigment models."""
import numpy as np,cv2,sys,gc
from scipy.spatial import Voronoi
from shape import band, boundary,end,lin,wave
from math import pi,sin,cos
cv2.setNumThreads(2)
R=np.random.default_rng(1727)
F=np.float32
def sat(v):return np.clip(v,0,1)
def smooth(v):
 t=sat(v);return t*t*(3-2*t)
def normal(dx=0,dy=None):
 if not dx: return R.standard_normal((H,W),dtype=F)
 if dy==None:dy=dx
 return cv2.resize(R.standard_normal((max(2,round(H/dy/P)),max(2,round(W/dx/P))),dtype=F),(W,H),interpolation=cv2.INTER_CUBIC)
def fbm(scale,n=4,damp=.66):
 out=normal(scale)
 for k in range(1,n):out+=normal(scale/2**k)*damp**k
 return out
def layer(value):return np.full((H,W),value,dtype=F)
def start(x0,y0,x1,y1,res):
 global W,H,P,U,V,X,Y,xmin,ymin
 P=res;xmin=x0;ymin=y0;W=round((x1-x0)*P);H=round((y1-y0)*P)
 U=(np.arange(W,dtype=F)[None,:]+.5)/P+x0
 V=(np.arange(H,dtype=F)[:,None]+.5)/P+y0
 X=U;Y=V
 print('Texture resolution',W,H,flush=True)
def save(name,a):
 cv2.imwrite(name+'.png',np.flipud(np.clip(a+.5,0,255).astype(np.uint8))[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,2])
def rgb(color):
 b=np.empty((H,W,3),dtype=F); b[:,:,:]=color
 return b
def mix(a,b,t):
 for i in range(3):
  k=b[:,:,i] if isinstance(b,np.ndarray) and b.ndim==3 else b[i]
  a[:,:,i]+=(k-a[:,:,i])*t
def fade(a,t):
 for i in range(3): a[:,:,i]*=t
def pen(img,pts,c=255,w=1):
 cv2.polylines(img,[np.int32((np.array(pts)-[xmin,ymin])*P*8)],False,int(c),int(w),cv2.LINE_AA,shift=3)
def warp(a,terms):
 dx=layer(0);dy=layer(0)
 for s,r in terms:
  dx+=normal(s)*r*P;dy+=normal(s)*r*P
 dx+=np.arange(W,dtype=F)[None,:]
 dy+=np.arange(H,dtype=F)[:,None]
 return cv2.remap(a,dx,dy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
def crazing():
 print('Aging dark thermoplastic',flush=True)
 # variable shrinkage depending on heat cycles and traffic
 xx=R.uniform(-.12,1.13,56800);yy=R.uniform(-.14,1.78,len(xx))
 density=lin(xx,[(0,.48),(.13,.42),(.29,.27),(.42,.118),(.505,.094),(.59,.215),(.72,.53),(.87,.895),(1,.95)])
 density*=.86+.22*np.sin(xx*37+yy*11)+.127*np.cos(yy*56-xx*13)
 select=R.random(len(xx))<density
 pts=np.column_stack((xx[select],yy[select]))
 def pattern(pts):
  vv=Voronoi(pts)
  lines=np.zeros((H,W),np.uint8)
  for a,b in vv.ridge_vertices:
   if a<0 or b<0:continue
   x,y=vv.vertices[a]
   if .035<y<.32 or .91<y<1.16:continue
   st=R.random()
   if st<.047:continue
   pen(lines,[vv.vertices[a],vv.vertices[b]],min(255,148+st*169),1)
  return lines
 fine=pattern(pts)
 wide=pattern(R.uniform([-.15,-.12],[1.2,1.8],(760,2)))
 # a few contiguous failures along traffic paths
 for path in [[(.153,.514),(.209,.518),(.263,.53),(.324,.531),(.378,.542),(.4,.558),(.437,.538),(.474,.522)],[(.339,.569),(.34,.611),(.36,.641),(.368,.74)],[(.414,.536),(.415,.59),(.445,.651)],[(.374,.485),(.352,.514),(.318,.529),(.297,.578),(.29,.622)],[(.061,.742),(.122,.77),(.156,.804)]]:
  pen(wide,path,255,1)
 cracks=warp(fine,[(.016,.00131),(.0056,.00071),(.0022,.00037),(.0009,.00021),(.00038,.00013)])
 broad=warp(wide,[(.016,.0021),(.0072,.00113),(.0028,.00057),(.0014,.00022),(.00053,.00010)])
 weight=sat(.94+.109*normal(.016)+.19*normal(.003)+.24*normal(.00085)+.166*normal())
 age=lin(U,[(0,.76),(.18,.764),(.32,.803),(.42,.80),(.53,.747),(.68,.831),(.82,.835),(1,.792)])
 weight*=np.clip(age+.081*normal(.031)+.062*normal(.0056),.29,1)
 hair=(cracks.astype(F)/255)**1.35*weight
 wide=sat(1.6*weight-.19)*(broad/255)**1.22
 # lift the fine white edges irregularly where the binder is fully split
 strong=np.zeros_like(fine)
 for path in [[(.12,.534),(.20,.518),(.235,.538),(.282,.538),(.313,.548),(.352,.538),(.363,.539),(.384,.555),(.403,.552),(.429,.527),(.461,.529),(.488,.551)],[(.277,.544),(.266,.557),(.264,.592),(.287,.621),(.278,.651),(.306,.705)],[(.364,.542),(.362,.571),(.339,.60),(.37,.658),(.375,.687),(.394,.727)],[(.434,.53),(.454,.57),(.45,.59),(.435,.62),(.457,.672),(.454,.698),(.443,.721)],[(.073,.601),(.115,.607),(.154,.64),(.178,.646),(.25,.686),(.269,.68),(.298,.712)],[(.215,.523),(.215,.486),(.197,.453),(.218,.427)],[(.077,.728),(.092,.768),(.139,.787),(.206,.788)]]:
  pen(strong,[(x+(.014 if x>.33 else 0),y-.026) for x,y in path],227,2 if path[0][0]==.12 or path[0][0]==.434 else 1)
 path=warp(strong,[(.016,.00323),(.0053,.00142),(.00175,.00047),(.0008,.00026),(.00034,.00011)])
 loss=normal(.010)*.175+normal(.0027)*.23+normal(.00075)*.31+normal()*.27
 hot=sat(.825+loss*.73+.09*normal(.048))
 mat=sat((hair-.083)*1.485)*hot
 mat=np.maximum(mat,sat((wide-.12)*1.47)*sat(.52+loss))
 mat=np.maximum(mat,path.astype(F)/255*sat(.63+.73*loss+.13*normal(.031)))
 return mat
def scuffmarks():
 canvas=np.zeros((H,W),np.uint8)
 def mark(coords,amp=150,width=1):pen(canvas,coords,amp,width)
 # old screed tool prints, skid marks and grooves
 mark([(.508,1.065),(.55,.969),(.57,.952)],180,1)
 mark([(.442,.842),(.49,.927),(.503,.938)],162,1)
 mark([(.558,1.08),(.578,.978)],163,2)
 mark([(.544,.013),(.532,.028),(.527,.055),(.525,.153)],152,2)
 mark([(.569,.035),(.559,.051),(.558,.071),(.563,.098)],117,3)
 mark([(.638,.295),(.652,.319),(.695,.365)])
 mark([(.658,.332),(.651,.383)],135,2)
 mark([(.29,.395),(.309,.351),(.325,.348)],161,2)
 mark([(.189,.382),(.191,.349),(.196,.335)],132,2)
 mark([(.782,.335),(.79,.319),(.788,.29),(.801,.264),(.85,.26)],144,3)
 mark([(.97,.18),(.972,.138),(.962,.114),(.942,.11),(.925,.113)],160,3)
 for i in range(180):
  x=R.uniform(0,1);y=R.uniform(.02,1.61)
  a=R.uniform(-.6,.6)+R.choice([0,pi/2,pi/2,pi/2])
  length=R.uniform(.01,.1)
  mark([(x+t*length*cos(a)+R.normal()*.0005,y+t*length*sin(a)+R.normal()*.00053) for t in np.linspace(0,1,9)],R.uniform(40,120))
 for i in range(65):
  x=R.uniform(.01,.99);y=R.uniform(0,1.44);rad=R.uniform(.002,.019)
  phi=R.uniform(0,6.28)
  for j in range(R.integers(1,5)):
   ta=np.linspace(phi+R.normal()*.2,phi+R.uniform(.1,3.8),21)
   d=rad+R.normal()*.001
   mark([(x+d*cos(t)+R.normal()*.00033,y+.78*d*sin(t)+R.normal()*.0003) for t in ta],R.uniform(60,151))
 for i in range(320):
  x=R.choice([R.uniform(.83,1),R.uniform(.5,.65),R.uniform(.005,.045)]);y=R.choice([R.uniform(.007,.04),R.uniform(.91,1.09),R.uniform(.25,.32)])
  mark([(x,y),(x+.0018*R.normal(),y+.0008*R.normal())],R.uniform(50,225),R.integers(1,6))
 flecks=np.zeros((H,W),np.uint8)
 for i in range(4200):
  x=R.uniform(0,1);y=R.uniform(-.02,1.6)
  r=R.exponential(.00051)
  mark([(x,y),(x+r*R.normal(),y+r*R.normal())],R.uniform(35,255),min(8,1+int(P*r*.8)))
 return warp(canvas,[(.0023,.00031),(.0006,.00018)]).astype(F)/255
def top():
 start(-.05,-.03,1.05,1.61,2600)
 cracks=crazing()
 scuff=scuffmarks()
 print('Tinting pigment layers',flush=True)
 fields=fbm(.048,6,.74)
 grain=normal()
 micro=normal(.001)
 edge=normal(.004)*.00038+grain*.00021+.00028*micro
 t=V+edge
 low=lin(U,[(0,.386),(.15,.387),(.32,.389),(.47,.39),(.55,.394),(.7,.401),(.87,.404),(1,.408)])+.00085*wave(U,.029,4)
 high=lin(U,[(0,.825),(.15,.823),(.37,.82),(.48,.826),(.6,.821),(.82,.815),(1,.819)])+.001*wave(U,.05,49)
 far=1.225-.006*U+.0011*wave(U,.04,685)
 s=np.minimum(t-low,high-t)
 d=np.maximum(s,t-far)
 black=smooth(d/.00039+.5)
 crossing=sat(1-abs(d+.00035)*1490)
 l,r=boundary(V); dist=np.minimum(U-l,r-U)
 a,b=band(U)
 front=V-end(U)
 seam=np.minimum(V-a,b-V)
 line=smooth(.5+(seam+edge*.85)*1400)
 # old, abraded spots along the concrete joint
 lip=front-(.0008*wave(U,.043,343)+ .00186*wave(U,.011,979)+.00088*wave(U,.003,887)+edge+.00075*fields-.00024)
 lip-=.006*sat(1-abs(U-.073)*47)+.005*sat(1-abs(U-.898)*32)
 pin=sat((normal(.0013)+.46*grain+fields*.3-2.6)*1.78)
 speck=sat((micro*.58+grain*.42+normal(.003)*.46-1.95)*1.64)
 scratches=scuff*sat(.54+grain*.42+micro*.27)
 streaks=normal(.0012,.027)*.4+normal(.007,.09)*.32
 yellow=rgb([254.8,191.3,1])
 fade(yellow,1+.0042*fields+.0048*micro+.006*grain+.0085*streaks+.0041*fbm(.19))
 # dry brush finish and interrupted tyre scrapes
 roller=normal(.009,.001)*.81+normal(.015,.004)*.74+grain*.27
 stripe=sat(1.-np.abs(U-.876)*8.4)*sat(1.-np.abs(V-1.005)*10.)
 stripe2=sat(1.-np.abs(U-.78)*13.3)*sat(1.-np.abs(V-.996)*14.)
 stripe+=stripe2*.5
 mix(yellow,[143,100,37],sat(.21+.38*roller+grain*.34)*stripe*.49)
 mix(yellow,[113,82,34],stripe*sat(roller+grain*.56-1.53)*.53)
 # narrow roll marks at outer ends
 grime=sat((1-np.abs(dist-.01)*70+fields*.17+grain*.24+streaks*.5)*.52)*sat((.044-dist)*76)
 grime+=sat(1-np.abs(dist-.015+edge)*1850)*.32
 grime+=sat(1-np.abs(dist-.007+edge)*2200)*.32
 mix(yellow,[111,96,63],sat((.34+.2*U)*grime+pin*.56+speck*.27+scratches*.94))
 rub=sat(1-np.abs(U-.56)*12)*sat((.093-front)*13)+sat(1-np.abs(U-.93)*14)*sat((front-.085)*14)*sat((.172-front)*17)
 mix(yellow,[61,52,42],sat((.55*grain+.89*micro+.32*fields+normal(.002,.009)*.76-1.49)*rub*.33))
 # dark wheel traces and crackle against primer
 dark=rgb([67,64,64])
 fade(dark,1+.029*fbm(.12,5)+.018*fields+.059*grain+.041*micro+.019*streaks)
 # subtle pigment loss in shaded troughs below each raised edge
 troughs=sat(np.roll(cracks,2,axis=1)*.86+np.roll(cracks,3,axis=0)*.45)
 mix(dark,[35,29,28],troughs)
 mix(dark,[118,94,70],sat((.109-d)*9)*.31)
 mix(dark,[56,53,55],sat((.04-dist)*20)*.41)
 mix(dark,[167,156,132],pin*.26+speck*.14+sat((grain-2.62)*.56))
 mix(dark,[160,133,85],sat((normal(.004)+.54*micro-3.38)*1.3))
 # a cool off-white layer is revealed by the brittle film
 mix(dark,[255,254,253],sat(cracks*1.27))
 # spalled primer flecks
 for x,y,rad in [(.756,.468,.0023),(.754,.457,.0026),(.105,.712,.0017),(.34,.633,.00125)]:
  spot=sat((1.-((U-x)/rad)**2-((V-y)/rad)**2)+grain*.18+fields*.17)*sat(2.-np.abs(U-x)/.01)
  mix(dark,[231,221,184],spot*sat(.91+grain*.54+micro*.39))
 mix(yellow,dark,black); del dark
 mix(yellow,[233,230,214],crossing*.64)
 mix(yellow,[230,226,218],sat((.003-dist+edge*1.5)*1153)*sat((V-1.21)*135))
 mix(yellow,[236,236,233],sat((.009-dist+edge)*1460)*sat(1-np.abs(V-high)*220))
 mix(yellow,[118,110,101],sat(.58-lip*1040)*.92)
 oldface=sat(1-abs(front-.0025+edge)*421.)*sat(1.4+fields*.36)*sat(1.15-.21*grain)
 mix(yellow,[243,182,12],oldface*.48)
 rift=sat(1-abs(front-.0047-.0016*wave(U,.017,9)-.0013*wave(U,.0071,11)+edge*.32)*1557)*sat(.68+.39*fields)
 mix(yellow,[63,53,45],rift*.8)
 mix(yellow,[92,77,55],sat(1-np.abs(lip-.0009)*1650)*.52)
 chip=sat(.77-lip*195+fields*.18)
 mix(yellow,[84,79,70],sat(.33*grain+.19*micro+.28*fields-.44)*sat(1-front*61))
 # exposed aggregate in yellow stripe
 wear=sat(.08+.085*fields+.055*normal(.13)+.48*sat(1-abs(U-.79)*4.45)+.17*sat(1-abs(U-.33)*7))
 grit=normal(.00058)
 mix(yellow,[91,72,35],line*sat((.37*grain+.29*grit+.15*micro+.152)*wear))
 mix(yellow,[179,122,21],line*.034)
 stripe2=a-.008*sat(1-abs(U-.48)*2.1)+.0009*wave(U,.012,84)
 for path,k,width in [(a,1,.0019),(b,.75,.0016),(stripe2,.78,.00105),(b+.0045,.74,.0014)]:
  ridge=V-path+edge*.65
  wet=sat(.65+grain*.32+fields*.19+micro*.17)*k*sat((U-.049)*2.21)
  if path is b:wet*=sat(.45+fields*.66)
  if path is not a and path is not b:wet*=sat((U-.25)*4)*sat((.87-U)*10) if path is stripe2 else sat((U-.42)*29)*sat((.85-U)*7)
  mix(yellow,[96,69,31],sat(1-abs(ridge)/width)*wet)
  mix(yellow,[255,230,111],sat(1-abs(ridge+.0015)/.0014)*wet*.74)
 # relief and microsurface response
 rel=128+5.3*micro+3.8*grain+6.4*normal(.002)+4.6*fields+5*streaks-58*pin-19*speck-32*scratches
 rel-=black*(cracks*69+9-13*troughs)+chip*41+grime*14
 rel+=line*(17+12*grit+9*grain)+sat(1-abs(seam)*598)*27
 rough=59+8*fields+7*grain+88*black+line*38+stripe*24+chip*35+grime*46+scratches*72
 save('polychrome',yellow)
 save('film',np.stack((rel,rough,black),-1))
 print('Finished paint',flush=True)
if __name__=='__main__' and 'top' in sys.argv:top()
def road(x0,x1,tag):
 start(x0,-.025,x1,1.615,2100)
 l,r=boundary(V); d=np.maximum(l-U,U-r)
 a,b=band(U)
 brush=fbm(.0035,4,.68)*.00068+.0008*wave(U,.015,255)
 grain=normal();small=normal(.00076);grit=normal(.0016)
 dust=fbm(.054,6,.8)
 fields=normal(.16)
 # binder seams have a tighter grain and worn shiny edges
 glue=smooth(1.36-d*9.4+fields*.083+normal(.026)*.058+dust*.064+small*.056)
 fringe=sat((.029-d)*40+.09*dust)
 smudge=smooth((.53-V)*1.95)
 cd=rgb([67,67,67])
 mix(cd,[89,89,88],sat(U-.15)*.83)
 mix(cd,[82,77,75],glue*.8)
 mix(cd,[115,96,78],smudge*.8)
 # clear irregular aggregate and tiny pits in decaying binder
 deep=sat(-.53*grit-.34*small-.32*normal(.0036)-.43)
 light=sat(.28*grit+.48*small+.39*grain+.22*normal(.0024)-.57)
 scabs=sat(.35*dust+.38*grit+.4*small+.28*grain-1.11)
 gritty=1-.751*glue-.34*smudge
 fade(cd,1+.022*dust+.031*fields+gritty*(.204*grain+.124*small+.061*grit+.042*normal(.0034)-.29*deep))
 mix(cd,[109,109,106],gritty*light*.21)
 mix(cd,[165,157,145],scabs*.22)
 mix(cd,[209,200,193],sat((grain+.55*grit+.55*small-3.29)*1.19))
 mix(cd,[100,97,94],sat(.65+fields*.28+dust*.29+small*.52)*fringe*.64)
 # Patchy streaks of dried slurry and tyre contact discoloration
 spew=sat((.098-d)*19+fields*.175+grit*.21+grain*.26)*sat(d*56)
 cloudy=sat(.45*fbm(.018)+.32*dust+.62*grain+.27*small-.42)
 mix(cd,[146,144,136],spew*cloudy*.6*sat(-U*18))
 oil=sat(.15+normal(.11)*.241+.072*dust)*sat((.39-d)*5)
 mix(cd,[48,45,41],oil*.405)
 dusty=sat(.45+.34*normal(.052)+.28*normal(.026)+.18*grain+.34*small)
 patch=sat(1-np.abs(d-.058)*14)*sat(1.-np.abs(V-.645)*2.2)*sat(-U*65)
 mix(cd,[109,110,109],patch*dusty*.63)
 banding=sat(1-np.abs(d-.023+brush)*39)
 mix(cd,[45,43,41],banding*sat(.39+.18*dust+.12*grain)*.65)
 mix(cd,[132,130,127],sat((.004-d+brush)*500)*sat(.39+.29*dust+.39*grain)*.72)
 mix(cd,[52,53,55],sat(1-abs(d-.259)*6)*sat(1-abs(V-.64)*2)*sat(-U*7)*.35)
 mix(cd,[151,153,159],sat(grain*.52+.54*grit+.3*small+.1*dust-2)*.94)
 mix(cd,[123,120,119],sat((.011-d)*110+dust*.21)*sat(.24*grain+.26*dust+.11*grit))
 # tar repair cuts, chalk spatter, scuffs
 track=np.zeros((H,W),np.uint8)
 pen(track,[(1.098,.79),(1.098,.749),(1.102,.689),(1.102,.652)],251,3)
 pen(track,[(-.17,.38),(-.166,.32),(-.147,.293)],103,3)
 tracks=warp(track,[(.009,.0012),(.0034,.00048),(.0008,.00033)]).astype(F)/255.
 mix(cd,[15,13,15],tracks*sat(.76+.3*grain))
 mix(cd,[139,137,138],sat(np.roll(tracks,6,axis=1))*.63*sat(.59+grain*.37))
 specks=np.zeros((H,W),np.uint8)
 for i in range(670):
  x=R.uniform(x0,x1);y=R.uniform(0,1.61)
  if i<280:x=R.normal(-.139,.003)+.015*np.sin(i/50);y=R.normal(.331,.012)-.027*np.cos(i/50)
  pen(specks,[(x,y),(x+R.normal()*.001,y+.001*R.normal())],R.uniform(23,145),R.integers(1,6))
 mix(cd,[186,185,191],specks/255*sat(.8+.42*grain))
 # buried white line and yellow overspray
 lower=V-a+brush;upper=b-V-brush*.82
 barrier=np.minimum(lower,upper)
 roadmark=smooth(barrier*1250+.45)
 old=sat((barrier+.005*wave(U,.041,67)+.0023)*1135+.6)
 mix(cd,[187,185,188],old*.89)
 ochre=rgb([216,181,66])
 mix(ochre,[225,201,147],sat(.39+fields*.13+dust*.075)*sat((lower-.014)*33))
 fade(ochre,1+.02*small+.007*dust+.039*grain)
 mix(ochre,[242,218,135],sat(1-abs(lower-.016)*131)*.55)
 mix(cd,ochre,roadmark);del ochre
 bleed=sat((.003-d+brush+.002*dust)*830)
 paint=sat(1-sat((V-.383)*475)*sat((.825-V)*480))*sat((1.227-V)*217)
 leak=sat(1-((U+.015)/.0063)**2-((V-.38)/.0041)**2)
 leak+=sat(1-((U+.008)/.006)**2-((V-.378)/.0027)**2)
 leak+=sat(1-((U-1.001)/.013)**2-((V-.311)/.025)**2)
 bleed=sat(bleed*paint+leak*6)
 mix(cd,[236,178,17],bleed*sat(.97+grain*.1))
 rel=116+(20*grain+19*small+12*grit+7*normal(.003)+7*normal(.0062)-34*deep)*gritty-32*tracks+15*scabs
 rel=rel*(1-.88*roadmark)+129*roadmark+5.4*grain
 rough=193+9*fields+10*grain-18*glue-30*roadmark
 save(tag,cd)
 save(tag+'_r',np.stack((rel,rough,roadmark),-1))
def concrete():
 start(-.25,-1,1.25,.02,1900)
 dust=fbm(.044,6,.89)
 grain=normal();grain2=normal(.001)
 cut=normal(.0024,.011)
 grooves=sat((cut+.27*grain-1.3)*.61)
 joint=V-end(U)
 t=rgb([143,143,143])
 fade(t,1+.036*dust+.059*grain+.071*grain2+.019*cut+.033*normal(.004,.007)-grooves*.14)
 mix(t,[76,74,70],sat((joint+.009)*108+dust*.11)*.14)
 mix(t,[193,193,191],sat((joint+.005)*327+dust*.16+grain*.104))
 mix(t,[84,80,73],sat((joint+.0025)*490+dust*.15))
 mix(t,[185,141,27],sat((joint+.0024)*330+dust*.42+grain2*.25)*sat(1+U*30))
 rel=132+4*dust+18*grain+23*grain2+9*cut-33*grooves
 save('cement',t);save('cement_r',np.stack((rel,192+9*grain,layer(0)),-1))
if __name__=='__main__' and 'road' in sys.argv:
 road(-.72,.08,'west');road(.92,1.72,'east');concrete()
