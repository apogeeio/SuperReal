# Fill the surrounding verge, beyond the central study area.
random.seed(762211)
fringe=Batch(blocks,'Continuation of field',cement)
pavers_old,pavers=pavers,fringe
for j in range(-6,10):
    for i in range(-16,-10):paver(i,j*V,1,V)
for j in range(10,16):
    for i in range(-16,2):paver(i,j*V,1,V)
for i in range(2):
    for j in range(9,13):paver(2+i*.815,-.018+j*1.014,.815,1.014,False)
fringe.emit()
pavers=pavers_old
extension=Batch(edge,'Outer granite courses',granite)
for j in range(3,6):
    y=-4.78-j*2.5
    for i in range(-5,6):
        x=-4+i*2.48
        slab(extension,rect(x+.007,y-2.486,x+2.472,y-.009),.041,.28,.012,.021,rough=.002,rim=.38,step=.1)
for j in range(3):
    y=-4.78-j*2.5
    for i in [-5,-4]:
        x=-4+i*2.48
        slab(extension,rect(x+.007,y-2.48,x+2.472,y-.009),.041,.28,.012,.021,rough=.002,rim=.38,step=.1)
extension.emit()
simple('Footing extension',base,soil,(-25,-24,24,24),-.072)
remote=Batch(aggregate,'Verge aggregate',peb)
for j in range(-6,14):
    for i in range(-13,4):
        x=i;y=j*V
        if (i>=-9 and j<=8 and inframe(x,y)) or (i>2 and j<6):continue
        for k in range(I(6,16)):
            px=x+R(-.22,.22);py=y+R(-.131,.131)
            r=R(.031,.103)
            rock(remote,px,py,-.052,r,r*R(.55,1.),min(.047,r*.7),grey() if U()<.53 else humus(),5)
        for k in range(I(1,5)):
            leaf(x+R(-.188,.188),y+R(-.12,.12),R(.113,.425),R(.049,.181),R(0,6.28),C(palette),R(.43,1.24),.002,form=C(['long','torn','dried']))
remote.emit()
