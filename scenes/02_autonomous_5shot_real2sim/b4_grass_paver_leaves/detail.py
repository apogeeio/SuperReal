# A few plants emerging between the returns
grass=mat('Young grass   •   variegated')
surface(colmul(attr('Tone')['Color'],add(1.,cen(noise(59,2),1.2))),noise(85,1),.002,.5)
tufts=Batch(accents,'Crevice grass',grass)
def tuft(x,y,scale,count):
    for i in range(count):
        theta=R(0,6.28)
        dx,dy=cos(theta),sin(theta)
        length=R(.056,.22)*scale
        height=R(.046,.214)*scale
        px=x+R(-.047,.047)*scale;py=y+R(-.067,.067)*scale
        start=elev(px,py)-.019
        w0=R(.003,.013)*scale
        previous=None
        rgb=srgb(C([(95,115,38),(151,163,83),(110,138,40),(69,100,31),(156,166,62),(120,131,45)]))[:3]
        for j in range(11):
            t=j*.1
            w=w0*(1-t*t)
            tx=px+dx*length*t**1.55
            ty=py+dy*length*t**1.55
            z=start+height*1.73*t*(1.46-t)
            ids=[]
            for side in (-1,0,1):
                ids.append(tufts.pt((tx+dy*w*side,ty-dx*w*side,z+abs(side)*w*.5),[c*(.44+.7*t+.2*side) for c in rgb]))
            if previous:tufts.strip(previous,ids)
            previous=ids
tuft(1.578,-2.951,.876,27)
tuft(1.93,-3.752,.33,8)
tuft(-3.08,-4.61,.23,6)
tuft(3.61,-2.21,.31,3)
tufts.emit(True)
# Folded scrap, a couple of fibres
scrap=flat('Uncoated paper',(237,245,255))
def scrap_mesh(x,y,z,l,b,ang):
    paper=Batch(accents,'Torn corner',scrap)
    last=None
    for i in range(15):
        t=i/14;row=[]
        for j in range(6):
            u=(t-.5)*l+R(-.002,.002);v=(j/5-.5)*b+R(-.008,.008)
            row.append(paper.pt((x+u*cos(ang)-v*sin(ang),y+u*sin(ang)+v*cos(ang),z+R(-.003,.003)+.017*abs(j/5-.4)+.013*sin(6*t))))
        if last:paper.strip(last,row)
        last=row
    paper.emit()
scrap_mesh(1.904,-.113,.042,.201,.109,-.26)
scrap_mesh(1.95,3.87,.017,.06,.024,.47)
filament=Batch(accents,'Fibres',twig_mat)
stick([(1.92+.034*i,.902+.008*sin(i),.029+.005*cos(i)) for i in range(7)],.007,(248,241,235),filament)
stick([(2.06+.002*sin(i),.897+.022*i,.028+.005*cos(i)) for i in range(8)],.006,(245,240,231),filament)
filament.emit()
# Edge of a steel loop
wire=mat('Dull nickel')
bs.inputs['Metallic'].default_value=.82
bs.inputs['Roughness'].default_value=.247
surface(ramp(add(noise(7),cen(noise(4),.44)),(.21,(72,60,45)),(.43,(137,121,96)),(.59,(255,246,232))),noise(71),.001,.15)
ring=Batch(accents,'Steel loop',wire)
ox,oy=-1.459,3.166
for i in range(65):
    a=2*pi*i/64;ids=[]
    for j in range(10):
        b=pi*j/5;r=.212+.019*cos(b)
        ids.append(ring.pt((ox+cos(a)*r,oy+sin(a)*r,.064+.021*sin(b)+.021*sin(a))))
    if i:ring.strip(last,ids,True)
    last=ids
ring.emit(True)
# Continuous displacement of the bedding from gradual settlement
for col in [blocks,litter,aggregate,accents]:
    for item in col.objects:
        data=item.data
        pts=np.empty(len(data.vertices)*3,dtype='f')
        data.vertices.foreach_get('co',pts)
        xyz=pts.reshape((-1,3))
        x,y,z=xyz.copy().T
        mask=np.clip((3.65-x)*2.1,0.,1.)*np.clip((4.67-y)*1.5,0.,1.)
        xyz[:,0]+=mask*(.019*np.sin(2*y+.9*x)+.025*np.cos(1.46*x-.6*y)+.017*np.sin(3*x+.47*y))
        xyz[:,1]+=mask*(.014*np.sin(1.92*y-1.5*x)+.017*np.sin(1.24*x-.2*y)+.01*np.sin(3.9*y+.72*x))
        xyz[:,2]+=mask*(.008*np.cos(2*x-y)+.008*np.sin(4.3*y+1.63*x))
        data.vertices.foreach_set('co',pts)
        data.update()
