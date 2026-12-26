collection('02 · Split granite paving')
granite=material('Flamed granite | quartz, mica & feldspar','ADA8A6',.84,0,.13)
info=node('ObjectInfo',{},-1270,660)
vec=vm(pos,(4.34,4.34,4.34))
vec=vm(vec,info.outputs['Random'],'ADD',-870,750)
pav=image('gneiss',vec,False,-640,710)
tint=ramp(info.outputs['Random'],[(0,(.715,.716,.711,1)),(1,(.904,.88,.867,1))],-650,1020)
cloud=ramp(noise(pos,4.5,5,.67,.35),[(.29,bw(.84)),(.477,bw(1.003)),(.68,bw(1.049))],-310,150)
stone=times(pav,tint,x=-190,y=760)
stone=times(stone,cloud,x=10,y=480)
grime=ramp(noise(pos,7.6,6,.77,1.16,x=-820,y=-610),[(.21,(.51,.46,.418,1)),(.377,(.97,.961,.959,1)),(.51,bw(1.02))],-450,-600)
balanced=node('HueSaturation',{'Color':stone,'Saturation':.24},82,935).outputs[0]
mottle=times(balanced,grime,x=210,y=643)
grain=noise(pos,730,1,.56,.14,x=-346,y=-1083)
fines=ramp(grain,[(.28,bw(.378)),(.445,bw(.898)),(.68,bw(1.457))],-72,-900)
edge=node('TexCoord',{},-1500,-1150).outputs['Generated']
xside=node('SeparateXYZ',{0:edge},-1300,-1120).outputs[0]
yend=node('SeparateXYZ',{0:edge},-1300,-1410).outputs[1]
def sides(coord,w,x,y):
    return ramp(coord,[(.0,bw(.7)),(.004*w,bw(.89)),(.058*w,bw(1)),(1-.047*w,bw(1)),(1-.007*w,bw(.79)),(1,bw(.67))],x,y)
edges=times(sides(xside,1,-1070,-1120),sides(yend,.47,-1070,-1410),x=-765,y=-1260)
paving=times(times(mottle,edges,x=16,y=-70),fines,x=275,y=286)
discol=noise(pos,5.22,6,.786,.9,x=-714,y=1705)
patches=ramp(discol,[(.28,(.52,.504,.47,1)),(.436,(.99,.979,.971,1)),(.56,bw(1.035)),(.69,(.99,.984,.979,1))],-411,1620)
staining=noise(pos,25,6,.77,.62,x=-734,y=2045)
pits=ramp(staining,[(.23,bw(.42)),(.34,bw(.968)),(.45,bw(1.01)),(.72,bw(1.034))],-235,2131)
paint(times(paving,times(patches,pits,x=62,y=1700),x=341,y=1045))
bump(image('cleave',vec,True),.31,.00088)
gap=weather('Silt in joints','2B2723','807675',117)
metal=weather('Weathered stainless | edging','777474','D2CCCD',23,1200,.00012,.32,.87)
dark=material('Rubber gasket','3A312A',.9)
box('Bedding layer',(.72,2,-.049),(1.45,9,.087),gap)
L=.61662
for i in [0,1,3,4]:
    for j in range(-3,13):
        x=i*.3+.15+(.021 if i>=3 else 0)
        y=(j+.5-(i%2)*.5)*L
        z=u(-.001,.00025)
        o=box('Paver %i / %02d'%(i,j),(x+u(-.00082,.00082),y+u(-.00112,.00112),z-.032),(.29876,L-u(.00076,.00558),.064),granite,u(.00051,.00104),u(-.0026,.0026))
        o.rotation_euler.x=u(-.0026,.0026);o.rotation_euler.y=u(-.002,.002)
for x in [-.005,.602]:
    for j in range(-2,5):
        y=.63+j*1.55
        box("Bed restraint",(x,y-.775,-.022),(.010 if x<0 else .005,1.546,.05),metal,.0025)
        box("Edge seal",(x-.0075,y-.775,-.008),(.003,1.548,.017),gap,.00045)
collection('03 · Tactile strip & utility cover')
beige=weather('Ochre concrete','886F53','C6A689',73,880,.0024)
tread=weather('Walking surface','916B47','C7A884',40,730,.0020)
steel=weather('Oxidised seam','3C2D28','87726A',75,900,.0006,.5,.6)
safety=weather('Warm yellow paint','E39927','FFDE76',81)
for j in range(-7,25):
    cy=.128+j*.301
    box("Directional flag",(.762,cy,-.027),(.296,.298,.056),beige,.0033)
    for k in range(4):
        x=.643+k*.076
        # racetrack cross-section for raised guide ribs
        verts=[]
        for r,z in [(.015,.0005),(.013,.0033),(.009,.0046)]:
            for sgn in [1,-1]:
                for l in range(9):
                    a=pi*l/8
                    verts.append((x+sgn*r*cos(a),cy+sgn*(.09+r*sin(a)),z))
        f=[(j*18+i,j*18+(i+1)%18,j*18+(i+1)%18+18,j*18+i+18) for j in range(2)for i in range(18)]
        mesh('Raised guide',verts,f+[tuple(range(36,54))],tread,smooth=True)
box('Hatch lintel',(.763,.09,.004),(.316,.010,.015),steel,.002)
box('Hatch trim',(.762,.098,.009),(.313,.003,.009),metal,.001)
box('Hatch trim',(.609,.583,.001),(.003,.97,.009),steel,.001)
box('Hatch trim',(.612,.583,.002),(.006,.97,.008),steel,.001)
box('Hatch return',(.916,.582,.002),(.009,.99,.011),steel,.001)
box('Hatch bright edge',(.918,.582,.005),(.003,.99,.008),metal,.001)
box('Hatch end',(.762,1.078,.003),(.316,.009,.010),steel,.001)
box('Tactile curb',(.916,2,-.021),(.009,9,.043),gap,.001)
mesh('Yellow corner plate',[(.617,.101,.013),(.706,.101,.013),(.617,.182,.013)],[(0,1,2)],safety)
for x,y,r in [(.643,.122,.0075),(.635,.129,.0045),(.652,.116,.0046)]:
    tube('Keyhole',(x,y,.0128),(x,y,.0139),r,dark,16)
collection('04 · Cycle lane and curb')
cycle=weather('Grey roadway slabs','8E969E','BCC1CB',7,900,.0018)
bitumen=weather('Asphalt','282828','535357',103,820,.0045)
mark=weather('Thermoplastic paint','C98C49','FDC883',60,370,.001)
box('Subbase',(-4.189,2,-.047),(4,11,.089),gap)
for j in range(-3,11):
    for i in range(4):
        box('Side lane slab',(-2.19-(i+.5)*.61,j*.61,-.024),(.6085,.607,.048),cycle,.0008)
box('Road marking',(-2.661,2,.0009),(.148,11,.0016),mark,.00035)
def patch(name,a,b,w,z,m):
    dx,dy=b[0]-a[0],b[1]-a[1]
    return box(name,((a[0]+b[0])*.5,(a[1]+b[1])*.5,z-.004),(math.hypot(dx,dy),w,.008),m,.0003,math.atan2(dy,dx))
patch('Lane fork',(-2.623,3.296),(-4.1,4.892),.136,.0021,mark)
patch('Asphalt edge',(-6.5,2.149),(-2.73,7.045),2.45,.0028,bitumen)
patch('Edge paint',(-5.75,.946),(-3.04,4.74),.057,.004,mark)
# cabinet, hinges & fasteners
collection('05 · Electrical cabinet and signpost')
def patinate(m,height,amount,c='8C775A',fleck=120):
    global tree
    tree=m.node_tree
    shader=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
    target=shader.inputs['Base Color']
    colour=target.links[0].from_socket
    p=next(n for n in tree.nodes if n.type=='NEW_GEOMETRY').outputs[0]
    Z=node('SeparateXYZ',{0:p},-940,810).outputs[2]
    mask=ramp(Z,[(0,bw(1)),(height*.55,bw(.86)),(height,bw(0))],-723,940)
    stain=ramp(noise(p,34,6,.81,1.15,x=-970,y=1360),[(.395,bw(.015*amount)),(.53,bw(amount)),(.61,bw(.49*amount))],-680,1300)
    crust=ramp(noise(p,142,4,.68,.48,x=-980,y=1900),[(.385,bw(0)),(.517,bw(.88)),(.644,bw(1.2))],-679,1840)
    darken=times(mask,times(crust,stain,x=-427,y=1490),x=-291,y=920)
    chips=noise(p,fleck,4,.74,2,x=-810,y=-680)
    scuff=ramp(chips,[(.219,bw(.66)),(.284,bw(0)),(.719,bw(0)),(.767,bw(.58))],-370,-613)
    base=mix(darken,colour,rgb(c),x=71,y=787)
    link(mix(scuff,base,rgb('ADA18A'),x=276,y=673),target)
mint=weather('Teal powder coat','05945E','20A36D',15,950,.000035,.49,.11)
lid=weather('Enclosure cap','0AB99E','1DC8AB',21,930,.00004,.48,.11)
foot=weather('Concrete with dusty corners','7B6952','C7B898',35,421,.0026)
rust=weather('Corrosion','603420','975B36',80,520,.0008)
al=weather('Brushed latch','787976','A8ABA2',33,460,.0005,.47,.5)
patinate(mint,.079,.86,'B6A067',67)
patinate(lid,.093,.45,'827855')
patinate(foot,.055,.56,'907355')
x,y=-1.84,1.375
cabinet_items=len(group.objects)
box('Plinth',(x,y,-.007),(.258,.381,.076),foot,.005)
box('Cabinet',(x,y,.195),(.174,.284,.347),mint,.0024)
box('Cabinet lid',(x,y,.372),(.19,.319,.024),lid,.0022)
box('Panel',(x+.089,y,.192),(.007,.281,.329),mint,.0016)
for dy in [-.121,.121]:
    box('Tab',(x+.093,y+dy,.333),(.005,.024,.033),al,.0018)
    tube('Latch pin',(x+.093,y+dy-.009,.346),(x+.093,y+dy+.009,.346),.0054,al)
    tube('Panel screw',(x+.096,y+dy,.334),(x+.099,y+dy,.334),.003,rust,8)
for part in list(group.objects)[cabinet_items:]:
    pivot=Vector((x,y,0))
    part.location=pivot+rot('Z',-2.6)@(part.location-pivot)
    part.rotation_euler=(rot('Z',-2.6)@part.rotation_euler.to_matrix()).to_euler()
post=weather('Galvanised pole','8F9394','B1B5B7',6,530,.00015,.53,.26)
iron=weather('Zinc plate','51412F','AD957B',21,850,.001)
patinate(post,.129,.74,'835536',38)
x,y=-1.49,1.905
box('Concrete post footing',(x,y,-.006),(.305,.364,.088),foot,.005,.02)
box('Base plate',(x,y,.042),(.216,.241,.013),iron,.0018)
tube('Sign standard',(x,y,.047),(x,y,3.8),.065,post,64,.0008,.057)
for dx in [-1,1]:
    for dy in [-1,1]:
        for r,z,h,m in [(.018,.048,.003,iron),(.012,.051,.015,iron),(.007,.066,.015,rust)]:
            tube('Anchor bolt',(x+dx*.086,y+dy*.089,z),(x+dx*.086,y+dy*.089,z+h),r,m,6 if r==.012 else 24,.0004)
for i in range(4):
    a=pi*i*.5
    def stiff(l,w,h):return (x+l*cos(a)-w*sin(a),y+l*sin(a)+w*cos(a),.047+h)
    mesh('Stiffener',[stiff(l,w,h)for w in [-.004,.004]for l,h in [(.064,0),(.141,0),(.064,.078)]],[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(0,3,5,2)],post)
brace=weather('Support tube | charcoal','3E474B','505960',12,730,.00014,.63,.24)
patinate(brace,.094,.74,'715B49',64)
tube('Inclined tree brace',(-.18,.449,-.045),(-1.88,.132,1.218),.0274,brace,48,.0007)
