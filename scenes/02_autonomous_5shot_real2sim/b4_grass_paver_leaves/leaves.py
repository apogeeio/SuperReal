# Deciduous leaf litter. The lateral profile is bent into independent arcs at the rib.
leaf_mat=mat('Fallen leaves   •   desiccated lamina and venation')
coords=attr('Coords')['Vector']
ss=node('ShaderNodeSeparateXYZ',Vector=coords)
long,lat=ss.outputs[:2]
absval=lambda a:calc('ABSOLUTE',a,0)
side=absval(lat)
rib=ramp(side,(.008,1),(.049,.08),(.093,0))
a=noise(13,3,.77,dist=.4)
b=noise(72,2,.74)
wave=add(add(mul(long,35),mul(side,-4.1)),add(mul(mul(side,side),1.55),cen(a,.96)))
vein=ramp(calc('SINE',wave,0.),(.825,0),(1,.24))
color=colmul(attr('Tone')['Color'],(1.171,1.311,1.461,1.))
factor=add(1.,add(cen(a,1.84),cen(b,1.16)))
edge_color=ramp(add(side,cen(a,.59)),(.73,1),(.948,.66),(1.,.44))
color=colmul(colmul(color,factor),edge_color)
color=mix(add(mul(rib,.58),mul(vein,.29)),color,srgb((93,59,38)))
color=mix(ramp(add(a,cen(b,.38)),(.18,.81),(.333,0)),color,srgb((66,42,32)))
surface(color,add(add(b,mul(rib,1.13)),add(vein,a)),.0035,.65)
twig_mat=mat('Bark and petioles')
surface(colmul(attr('Tone')['Color'],add(.85,cen(noise(39,3),2.3))),noise(82,1),.007,.49)
leaves=Batch(litter,'Windrows',leaf_mat)
hero=Batch(accents,'Scattered whole leaves',leaf_mat)
stems=Batch(litter,'Stems and twigs',twig_mat)
def stick(path,radius,rgb,target=stems,n=5):
    t=srgb(rgb)[:3]
    last=None
    for j,p in enumerate(path):
        tangent=(Vector(path[min(len(path)-1,j+1)])-Vector(path[max(0,j-1)])).normalized()
        u=tangent.cross(Vector((0.,.03,1.))).normalized()
        v=tangent.cross(u)
        ring=[]
        for i in range(n):
            a=2*pi*i/n
            vec=Vector(p)+radius*(1-.48*j/len(path))*R(.88,1.13)*(u*cos(a)+v*sin(a))
            ring.append(target.pt(vec,t))
        if last:target.strip(last,ring,True)
        last=ring

palette=[(151,117,94),(152,107,81),(163,128,102),(144,110,94),(173,131,103),(175,136,111),(189,152,128),(160,122,99),(156,123,104),(128,96,78),(128,92,77),(166,115,88),(179,141,103),(146,102,78),(181,137,98),(182,147,122),(207,172,134),(139,98,76)]
def leaf(x,y,L,W,angle,rgb,curl=.82,lift=0,batch=leaves,form='dried',stem=False):
    intact=form in ['elliptic','ovate','fresh','long']
    rough=R(.007,.039) if intact else R(.04,.18)
    n=21 if batch==hero else (14 if L>.183 else 9)
    sides=5 if batch==hero else (3 if L>.174 else 2)
    power={'elliptic':.62,'ovate':.39,'fresh':.75,'long':.53,'dried':R(.34,.86),'torn':R(.12,.4)}[form]
    base=R(.15,.31) if form=='torn' else .008
    end=R(.74,1.) if form=='torn' else .995
    tip=R(-.03,.18) if form!='ovate' else .26
    tilt=R(-.78,.78)*curl
    twist=R(-2.3,2.3)*curl
    phase=R(0.,6.28)
    bend=R(-.24,.24)*L*curl
    crown=R(-.04,.21)*L*curl
    crinkle=R(.002,.053)*L*curl
    fold_l=R(-.14,1.48)*curl
    fold_r=R(-.6,1.81)*curl
    if U()<.23:fold_l*=-1;fold_r*=-1
    pt=srgb(rgb)[:3]
    rgb2=R(.4,.96)
    co,si=cos(angle),sin(angle)
    coords=[];levels=[]
    for j in range(n+1):
        t=j/n
        u=base+t*(end-base)
        sz=W*.5*max(.002,sin(pi*u))**power*(1.+tip*(1.-2.*u))
        mid=bend*sin(pi*t)+crinkle*.42*sin(8*t+phase)
        z=crown*(2*t-1)**2+crinkle*sin(6*t+phase)
        theta=tilt+twist*(t-.5)+.29*curl*sin(8*t+phase)
        # Accumulate curvature as arc length, preserving width on tightly rolled edges.
        lf=fold_l+curl*.65*sin(phase+6*t)+R(-rough,rough)
        rt=fold_r+curl*.8*cos(phase+5*t)+R(-rough,rough)
        row=[]
        for i in range(-sides,sides+1):
            side=i/sides
            f=(lf if i<0 else rt)
            phi=theta+f*side
            rip=(.5*sin(t*28+phase)+.35*cos(t*19+phase)+R(-1,1))*rough
            dang=f*side
            if abs(dang)<.001:
                vv=sz*side*cos(theta);hh=sz*side*sin(theta)
            else:
                vv=sz*(sin(phi)-sin(theta))/f;hh=sz*(cos(theta)-cos(phi))/f
            vv*=1+rip*abs(side)**3
            if not intact and abs(i)==sides and U()<.083:vv*=R(.52,.89)
            hh+=sz*rip*side*side+abs(side)**.65*W*.105*curl
            xo=(t-.5)*L+sz*rip*side*.68
            yo=mid+vv
            px=x+co*xo-si*yo;py=y+si*xo+co*yo
            raw=z+hh
            bottom=elev(px,py)
            row.append((px,py,raw,bottom))
            if abs(i)==sides or i==0:levels.append(bottom-raw)
        coords.append(row)
    height=max(sorted(levels)[int(.795*len(levels))],max(levels)-.054)+lift+.003
    prev=None;axis=[]
    for j,row in enumerate(coords):
        ids=[]
        for i,(px,py,raw,bottom) in enumerate(row):
            z=raw+height
            if z<bottom and bottom-z<.035:z+=min((bottom-z)*.5,.012)
            c=(1-(1-rgb2)*((j/n-.45)*1.85)**2)*R(.925,1.09)
            ids.append(batch.pt((px,py,z),tuple(d*c for d in pt),uv=(j/n,(i-sides)/sides)))
            if i==sides:axis.append((px,py,z+.0013))
        if prev:batch.strip(prev,ids)
        prev=ids
    if stem:
        start=axis[0]
        radius=min(.005,W*.034)
        rootpt=(start[0]-.16*L*co,start[1]-.16*L*si,start[2]-.009)
        stick([rootpt]+axis[:int(.86*n)],radius,tuple(x*.79 for x in rgb))
random.seed(78831)
counts={
-6:(-6,[1,1,3,1,2,1,1,1,1]),
-5:(-7,[1,3,2,2,0,1,1,0,2,0]),
-4:(-7,[2,3,3,4,3,3,3,2]),
-3:(-7,[3,2,4,5,2,2,4,3]),
-2:(-6,[4,2,3,2,3,2,1]),
-1:(-5,[2,4,4,2,1,2,2,3]),
0:(-5,[2,3,2,5,1,3,2,1]),
1:(-4,[1,1,3,2,1,3,2]),
2:(-4,[0,3,3,2,2,3,2]),
3:(-3,[0,3,3,3,2,3]),
4:(-2,[0,2,1,4,4]),
5:(-1,[0,3,2,3]),
6:(0,[2,2,3])}
for s,amount in patches:
    x0,y0,rot,mag=s
    c,ct=counts.get(round(y0/V),(0,[]))
    i0=round(x0)-c
    count=ct[i0] if not rot and i0>=0 and i0<len(ct) else I(0,2)
    if x0>=3.63:count=I(0,1)
    direct=R(-1.2,1.2)
    # Fine curled flakes under the broader leaves
    for i in range(I(3,8)):
        x,y=offset(s,R(-.24,.24),R(-.124,.124))
        L=R(.069,.18)
        leaf(x,y,L,R(.022,.057),R(-pi,pi),C(palette+[(115,83,64)]),R(.36,1.24),-.005,form='torn')
    if (rot and (x0>2.8 or x0==.76)) or (y0<-2.94 and x0>-3.5):count=max(0,count-2)
    if not rot and (x0,y0) in [(-1.,0.),(-1.,-V),(1.,0.),(1.,V),(-3.,0.),(-2.,V),(0.,V),(2.,3*V)]:count=0
    for i in range(count):
        x,y=offset(s,R(-.154,.154),R(-.098,.098))
        L=R(.213,.419)*mag
        W=L*R(.29,.59)
        if x0>=3.63: W*=.54
        ang=(rot*pi/2)+direct+R(-1.36,1.36)+C([0,pi])
        leaf(x,y,L,W,ang,C(palette),R(.55,1.43),.003*i,form=C(['dried','torn','dried']),stem=U()<.3)
    for i in range(I(0,4)):
        u,v=R(-.226,.226),R(-.117,.117)
        A=R(0,2*pi)
        L=R(.08,.34)
        path=[]
        for j in range(6):
            t=L*(j/5-.5)
            px,py=offset(s,u+t*cos(A)+R(-.006,.006),v+t*sin(A)+R(-.006,.006))
            path.append((px,py,elev(px,py)+.006))
        z=max(a[2] for a in path)
        path=[(a,b,max(c,z-.025)) for a,b,c in path]
        stick(path,R(.004,.013),C([(84,58,45),(102,76,54),(150,110,77),(119,85,57)]))
# Highlights of the litter bed, in world units
def whole(x,y,L,W,angle,rgb,curl=.5,lift=.01,form='elliptic',stem=True):
    leaf(x,y,L,W,math.radians(angle),rgb,curl,lift,hero,form,stem)
whole(-1.14,1.448,.489,.171,-30,(181,153,118),.27,.026,'long')
whole(-1.015,-1.129,.279,.239,20,(210,164,145),.28,.023,'ovate',False)
whole(-.89,-1.368,.209,.108,-49,(87,106,46),.39,.01,'fresh')
whole(-1.04,-1.51,.393,.18,-21,(181,137,105),.79,.01,'torn')
whole(-2.392,-2.307,.276,.074,-14,(170,75,42),.67,.002,'long')
whole(-4.05,-.054,.29,.126,-48,(126,120,55),.56)
whole(-3.93,-.006,.291,.119,22,(174,103,73),.7,.034)
whole(-3.94,-.79,.354,.125,73,(188,137,81),1.08,.025)
whole(-3.98,-2.306,.405,.167,-19,(163,98,65),.78,.02)
whole(-4.03,-2.33,.292,.142,-21,(179,134,44),.75,.041)
whole(-3.9,-2.301,.404,.182,-13,(147,101,76),.76,.067)
whole(-2.87,-.01,.313,.126,50,(161,104,79),1.3,.016)
whole(-2.,-1.526,.317,.179,2,(183,119,88),.91,.025,'torn')
whole(-.05,.045,.368,.153,-18,(180,103,53),.59,.024)
whole(.04,.04,.335,.113,-11,(185,124,84),.81,.043)
whole(.017,4.63,.29,.219,6,(202,167,96),.45,.016,'ovate')
whole(1.33,4.76,.33,.159,19,(176,124,93),.72,.016,'torn')
whole(2.85,2.116,.435,.148,71,(173,137,110),.63,.023,'long')
whole(2.805,3.,.352,.13,89,(184,148,114),1.,.025)
whole(3.73,2.66,.434,.136,48,(171,135,112),1.,.014,'torn')
whole(3.55,1.04,.275,.078,76,(186,128,66),.73,.023,'long')
whole(.007,-2.32,.376,.217,18,(210,166,133),.68,.027,'torn')
whole(.772,-2.039,.355,.226,69,(204,159,138),.52,.014,'ovate')
whole(1.982,-3.883,.32,.155,41,(195,164,120),.93,.011)
whole(2.02,-3.791,.258,.136,127,(179,140,109),.79,.009,'torn')
for i in range(24):
    x=R(-5.6,3.33)
    y=R(-4.639,-4.56)
    leaf(x,y,R(.07,.297),R(.025,.08),R(-.76,.69),C(palette),.88,form='torn')
for i in range(52):
    x=R(3.49,3.7);y=R(-4.34,3.86)
    leaf(x,y,R(.079,.277),R(.021,.076),R(.91,2.16),C(palette),1.,form='torn')
for i in range(94):
    x,y=R(-6,2),R(-4.62,5.4)
    if U()<.74:y=round(y/V)*V+R(-.038,.042);a=R(-.57,.57)
    else:x=round(x)+R(-.044,.044);a=R(1.02,1.95)
    if not inframe(x,y):continue
    leaf(x,y,R(.045,.267),R(.02,.066),a,C(palette),R(.44,1.1),form='torn')
exec((root/'scatter.py').read_text())
exec((root/'enrichment.py').read_text())
exec((root/'extend.py').read_text())
leaves.emit(True)
hero.emit(True)
stems.emit()
