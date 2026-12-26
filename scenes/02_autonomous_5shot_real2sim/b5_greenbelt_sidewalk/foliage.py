collection("07 · Evergreen borders")
seed(78122)
grow=random.Random(11258)
blades=material('Daylily | parallel venation','679137',.432,0,.365)
uv=attr('surface',-1440,-540)
stripe=vm(uv,(21,2,3),x=-1150,y=-440)
stria=noise(stripe,1.25,3,.66,.065,x=-890,y=-410)
rib=ramp(stria,[(.21,bw(.719)),(.79,bw(1.35))],-575,-405)
patina=ramp(noise(pos,117,4,.64,.29),[(.25,bw(.32)),(.414,bw(.965)),(.66,bw(1.03)),(.83,bw(1.12))],-500,240)
leafcol=times(times(attr(),rib,x=-224,y=640),patina,x=4,y=643)
paint(leafcol)
bump(stria,.35,.0003)
link(leafcol,bs.inputs['Emission Color'])
bs.inputs['Emission Strength'].default_value=.048
translucent=node('BsdfTranslucent',{0:leafcol},500,610)
link(node('MixShader',{0:.306,1:bs.outputs[0],2:translucent.outputs[0]},844,523).outputs[0],out.inputs[0])
out.location.x=1100
b=Batch(True)
def blend(c,d,f):
    return tuple(a+(b-a)*f for a,b in zip(c,d))
greens=[rgb(c) for c in '487722 58852A 528024 618B2D 62942A 62902A 589023 71982D 548326 58802B 598625 527E28 6C9931 548727 5B9027 6B9630 709931 689B29 689435 537F23'.split()]
yellow=[rgb(c)for c in 'BBAD28 C2A82B ACAC33 94A427 B3B43A A99A31 8BAB29'.split()]
burn=rgb('BA9762');straw=rgb('B79F73')
def leaf(x,y,z,a,L,width,angle,arc,cl,age,levels=17,fine=False):
    # Integrate the centreline in the local bending plane. Orient cross sections
    # about the tangent to preserve blade width on upside-down tips.
    twist=gauss(0,1.26);rot0=gauss(0,.235)
    phase=u(0,6.283)
    veer=gauss(0,.449)
    maturity=u(.88,1.55)
    wind=u(.016,.181)
    tear=rand()<.199
    taper=u(.54,.83)
    fold=u(.18,.568)
    dry=rand()<.124+.175*age
    drylen=u(.763,.996) if dry else 1.12
    tip=u(.082,.91) if tear else .018
    sun=u(.93,1.325)
    brittle=grow.random()<.30
    crease=grow.uniform(.224,.845) if brittle else 2
    kink=grow.uniform(-.63,.57)
    creaseRot=grow.uniform(-1.05,1.06)
    drift=grow.uniform(-.21,.18)
    dust=grow.uniform(.71,.92)
    old=grow.uniform(.35,.87)*age
    blotch=grow.random()<.106
    dull=grow.uniform(.29,.83)
    drylen=drylen if not blotch else grow.uniform(.59,.91)
    dd=grow.uniform(.43,.92)
    var=grow.uniform(.34,1.31)
    speck=u(0,33)
    edge=pick([-1,1])
    leftshade=u(.76,1.13)
    rightshade=u(.79,1.09)
    offsets=(-1,0,1) if fine else (-1,-.24,0,.24,1)
    # Resolve penetrating curves against the round diagonal strut.
    closeToTube=abs(y-.4)<.52 and x>-.995
    n=levels
    firstVertex=len(b.V)
    b.strips(n,len(offsets))
    for j in range(n):
        t=j/(n-1)
        tm=max(0,t-.5/(n-1))
        beta=angle+arc*tm**maturity+wind*sin(tm*9.55+phase)*tm
        bend=max(0,min(1,(tm-crease)*19))
        beta+=bend*kink+tm*drift
        heading=a+veer*tm+wind*sin(7.6*tm+phase)
        ca,sa=cos(heading),sin(heading)
        cb,sb=cos(beta),sin(beta)
        if j:
            ds=L/(n-1)
            x+=ca*sb*ds;y+=sa*sb*ds;z+=cb*ds
        # Anatomical transverse axis and the face normal
        tilt=rot0+bend*creaseRot+twist*(.22*t+.78*t*t)+.11*sin(t*7+phase)
        ct,st=cos(tilt),sin(tilt)
        wx,wy,wz=sa*ct-ca*cb*st,-ca*ct-sa*cb*st,sb*st
        nx,ny,nz=-ca*cb*ct-sa*st,-sa*cb*ct+ca*st,sb*ct
        r=width*.5*(.65+.36*min(1,t*4.7))*(1-(1-tip)*max(0,(t-taper)/(1-taper))**1.45)
        ridge=fold*(1.32-1.14*t)
        clr=tint3(cl,(.42+.58*min(t*3.6,1))*((1-t)+sun*t))
        if age>.91:clr=blend(clr,straw,(age-.91)*max(0,(.36-t))*12)
        for v in offsets:
            scar=v==edge and t>.35 and rand()<.025
            dx=v*r*(u(.55,.88)if scar else u(.97,1.03))
            dz=abs(dx)*ridge-.11*r*(v==0)
            tint=(leftshade if v<0 else rightshade) if v else .89
            col=tint3(clr,tint*(1+.046*sin(13*t+phase+v)))
            if t>drylen-.022*abs(v) or scar:col=blend(col,burn,u(.36,1.0))
            if (abs(v)>.9 and age>.62):
                col=blend(col,straw,max(0,(t-dust)*old))
            if blotch and abs(t-dd)<.082 and v*edge>0:
                col=blend(col,straw,dull)
            if j==0:col=tint3(straw,.43)
            b.point((x+dx*wx+dz*nx,y+dx*wy+dz*ny,z+dx*wz+dz*nz),col,((v+1)*.5,t,speck))
    if closeToTube:
        across=len(offsets)
        clearance=.0294+width*.5
        # Compute the minimum separation in the plane normal to the tube axis.
        local=b.V[firstVertex+across//2::across]
        def dist2(p):
            px,py,pz=p[0]+.18,p[1]-.449,p[2]+.045
            return px*px+py*py+pz*pz-(-1.7*px-.317*py+1.263*pz)**2/(1.7**2+.317**2+1.263**2)
        if min(map(dist2,local))<clearance**2:
            # Discard hidden or intersecting shoots without touching the surrounding fan.
            del b.V[firstVertex:];del b.C[firstVertex:];del b.U[firstVertex:]
            del b.F[-(n-1)*(across-1):]
def clump(x,y,h,spread,count,light=1):
    z=ground(x,y)-.009
    near=min(1.0,max(0,(.94-y)*1.12))
    h*=.932+near*.107
    spread*=1.03+near*.018
    hue=grow.uniform(.78,1.13)
    light*=grow.uniform(.73,1.19)*(1.02-.053*min(1,max(0,y*.51)))
    main=u(0,6.283)
    fan=u(.17,1.396)
    tone=pick(greens)
    width=u(.0102,.0173)*(1+.216*near)*min(1.08,.63+h*1.17)
    orientation=u(-.09,.09)
    for i in range(count):
        age=(i+rand())/count
        a=main+pi*(i%2)+gauss(0,fan)
        r=u(.002,.009)+age*.014
        xx=x+r*cos(a)+gauss(0,.009)
        yy=y+r*sin(a)+gauss(0,.009)
        incline=orientation+age*u(.14,.535)+u(-.14,.17)
        arc=spread*(.15+2.37*age**1.4)*u(.52,1.29)
        size=h*u(.69,1.19)*(.85+.23*sin(age*2.92))
        w=width*u(.69,1.18)
        clr=tint3(blend(tone,pick(greens),u(.27,.96)),light*u(.727,1.41))
        if age>.68 and rand()<.19:clr=blend(clr,pick(yellow),u(.3,1))
        if rand()<.081:arc*=1.55
        clr=(clr[0]*1.54*hue,clr[1]*1.28,clr[2]*1.315)
        if x>-.076 and y<0 and cos(a)>.4 and age>.58:
            a+=1.185;size*=.86
        leaf(xx,yy,z,a,size,w,incline,arc,clr,age)
roots=[]
def plant(x,y,h=.31,spread=.9,count=14,light=1):
    roots.append((x,y));clump(x,y,h,spread,count,light)
# Individual crowns near the path
for args in [
(-.179,-.572,.302,.84,14,1.02),(-.355,-.42,.385,.85,21,1.12),(-.2,-.353,.344,.91,19,1.16),
(-.055,-.192,.309,.704,13),(-.187,-.03,.25,.68,10),(-.327,-.174,.33,.94,15,1.04),
(-.52,-.26,.37,.9,19,1.1),(-.679,-.14,.39,1,19,1.15),(-.493,.089,.378,1.07,19,1.23),
(-.824,.005,.381,1.08,20,1.19),(-.73,.23,.337,1.05,17,1.14),(-.53,.297,.325,.95,18,1.19),
(-.218,.155,.332,1.03,16),(-.066,.135,.226,.7,10),(-.36,.316,.288,.95,13),
(-.067,.419,.241,.76,14),(-.072,.554,.287,.81,13),(-.188,.576,.315,1.05,14),
(-.431,.533,.335,1.05,15),(-.648,.479,.305,.95,14),(-.854,.38,.36,1,19),(-1.02,.20,.345,.92,17),
(-1.14,.455,.315,.82,14),(-.94,.674,.302,.82,12),(-.713,.70,.28,.91,17),(-.506,.694,.275,.81,15),
(-.28,.774,.316,.83,16),(-.14,.834,.271,.75,14),(-.049,1.02,.285,.91,13)
]:plant(*args)
seed(224)
for j in range(-6,30):
    for i in range(11):
        x=-.085-i*.197+u(-.051,.051)
        y=.219*j+u(-.067,.066)
        if (x<-.4 and y<-1.15)or (y<.85 and x>-1.03 and y>-.685):continue
        if x<-2.16 or min((x-px)**2+(y-py)**2 for px,py in roots)<.135**2:continue
        if abs(x+1.52)<.184 and abs(y-1.889)<.214: continue
        if abs(x+1.84)<.158 and abs(y-1.38)<.201:continue
        poor=(x<-1.03 and y<2.34) or (x<-1.38 and y<3.38)
        if rand() < (.21 if poor else .093):continue
        vigor=u(.8,1.15)*(.79 if poor else 1)
        if rand()<.103:vigor*=.52
        plant(x,y,u(.245,.362)*vigor,u(.55,.99),int(u(13,20)*vigor),u(.76,1.23))
# Offsets at denser stands and younger plants between crowns
seed(7206)
for args in [(-.257,-.59,.35,.85,11),(-.525,-.467,.344,.81,15),
(-.632,-.262,.38,1.05,18),(-.449,-.197,.311,1.06,10),(-.309,-.103,.318,.82,11),
(-.583,.025,.377,.88,16),(-.515,.178,.33,.91,9),(-.692,.061,.299,1.08,13),
(-.157,.014,.23,.61,6),(-.229,.353,.291,.87,11),(-.166,.389,.316,.83,10),
(-.083,.288,.272,.59,7),(-.319,.566,.255,.96,9),(-.577,.62,.266,.95,8),
(-.079,.999,.233,.88,7),(-.554,.801,.25,.91,10),(-.468,1.14,.275,.85,7),
(-1.152,1.661,.27,.78,12),(-1.322,1.425,.24,.67,13)]:
    plant(*args)
seed(10821)
for xx,yy in roots.copy():
    if yy<.62 or rand()<.629:continue
    a=u(0,6.28);d=u(.045,.111)
    x,y=xx+d*sin(a),yy+d*cos(a)
    if x>-.042 or x<-2.19 or (abs(x+1.52)<.19 and abs(y-1.89)<.23) or (abs(x+1.84)<.18 and abs(y-1.38)<.21):continue
    plant(x,y,u(.121,.258),u(.51,1.1),rng.randint(4,10),u(.55,1.22))
seed(20458)
for args in [(-.177,-.506,.301,.88,10),(-.073,-.168,.263,.859,6),(-.389,-.304,.35,.91,11),
(-.318,.016,.279,.875,8),(-.135,.451,.235,.916,6),(-.132,.687,.252,.87,8),
(-.114,.848,.297,.92,8),(-.415,.202,.288,.92,7),(-.617,1.118,.305,.94,10)]:
    plant(*args)
seed(236598)
for args in [(-.064,1.409,.294,.94,11),(-.046,1.884,.335,1.03,11),(-.121,1.663,.282,1.03,9),
(-.198,.332,.246,.79,12),(-.185,.48,.233,.89,6),(-.422,.355,.277,.91,10),
(-.091,.218,.231,.84,8),(-.433,1.372,.282,.86,12),(-.185,1.075,.274,.88,9),
(-.352,1.029,.235,.84,8),(-1.842,1.177,.222,.84,10),(-1.4,1.623,.238,.72,9)]:
    plant(*args)
# Fresh growth at the leading edge of the bed
seed(217032)
for par in [(-.223,-.523,.282,.89,10,1.19),(-.294,-.375,.302,.92,10,1.18),
            (-.413,-.132,.316,1.12,9,1.13),(-.638,-.023,.352,1.11,13,1.28),
            (-.706,.188,.349,1.05,13,1.23),(-.566,.109,.306,.99,11,1.115),
            (-.286,.144,.253,1.23,8,1.12),(-.18,.045,.236,.85,7,1.02),
            (-.53,.46,.305,.98,8,1.24),(-1.743,1.157,.194,.81,8,1.09)]:
    plant(*par)
for x,y,z,a,L,w,tilt,arc,col in [
    (-.065,-.153,-.013,.54,.254,.016,.32,1.37,'64863B'),
    (-.052,-.168,-.018,.22,.265,.015,.315,1.74,'709333'),
    (-.193,-.015,-.016,.37,.367,.016,.26,1.31,'659125'),
    (-.177,-.024,-.018,.19,.342,.017,.21,1.46,'6A9230'),
    (-.217,.157,-.011,.87,.28,.018,.17,1.89,'AAB443'),
    (-.197,.144,-.017,1.31,.312,.014,.138,1.68,'63972C')]:
    leaf(x,y,z,a,L,w,tilt,arc,rgb(col),.53)
log('crowns',len(roots))
b.end('Daylilies | folded fans',blades,True)
# Young shoots and grasses growing in the gaps
seed(1071)
for i in range(1264):
    x,y=randomsoil();z=ground(x,y)-.002
    h=u(.031,.121);a=u(0,6.28);tone=pick(greens)
    for j in range(rng.randint(3,9)):
        leaf(x,y,z,a+j*2.397,h*u(.6,1.24),u(.0018,.0056),u(.05,.81),u(.23,1.67),tint3(tone,u(.8,1.63)),rand(),8,True)
b.end('Volunteer grasses',blades,True)
log('shoots')
seed(1159)
for x,y in roots:
    if y>5.2 or rand()<.10:continue
    z=ground(x,y)
    for j in range(rng.randint(4,14)):
        az=u(0,6.28);rad=u(.014,.03)
        le=u(.043,.178)
        stiff=rand()<.22
        color=tint3(pick(drycolors),u(.8,1.53)) if not stiff else blend(pick(greens),pick(yellow),.39)
        leaf(x+rad*cos(az),y+rad*sin(az),z-.009,az,le,u(.0015,.0081),u(.03,.48) if stiff else u(.36,1.41),u(.26,1.67),color,u(.82,1),11,True)
b.end('Dry sheaths and stubble',blades,True)
seed(14598)
for i in range(260):
    x,y=randomsoil();z=ground(x,y)+.002
    for j in range(rng.randint(6,15)):
        leaf(x,y,z,j*2.397,u(.016,.074),u(.005,.017),u(.64,1.25),u(.39,1.12),tint3(pick(greens),u(.61,1.29)),rand(),6,True)
b.end('Broadleaf weeds',blades,True)
