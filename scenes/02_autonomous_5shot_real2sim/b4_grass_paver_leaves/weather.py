def coordinate(idx):
    return node('ShaderNodeSeparateXYZ',Vector=pos()).outputs[idx]
def patch(x,y,size):
    a=node('ShaderNodeVectorMath')
    a.operation='DISTANCE'
    attach(pos(),a.inputs[0]);a.inputs[1].default_value=(x,-y,0.)
    return mul(a.outputs['Value'],1./size)
def hotspot(coords):
    a=patch(*coords[0])
    for c in coords[1:]:
        a=calc('MINIMUM',a,patch(*c))
    return a
def weather(color,kind,grains,grit,rim,broad,mittel,patina):
    x=coordinate(0);y=coordinate(1)
    blotch=add(cen(grains,.85),add(cen(mittel,1.49),cen(patina,1.1)))
    fine=add(cen(grit,1.41),cen(grains,1.55))
    if kind==0:
        # Larger damp stains alongside the drainage channels
        moss=hotspot([(-2.86,1.132,.206),(-3.0,1.24,.145),(-1.04,-2.06,.19),(-2.1,-.805,.243),(-2.81,.46,.126),(-3.56,.84,.08),(-3.05,-.74,.169),(-1.56,.79,.116),(-1.31,-3.24,.149),(-1.86,.62,.082)])
        lichen=hotspot([(-1.55,.61,1.32),(-2.88,.61,.705),(-.67,.12,.644),(-2.1,-.634,.81),(-1.33,-2.218,.8),(-3.,-.829,.37),(-.7,1.51,.68),(-.87,3.28,.37)])
        zone=add(lichen,add(mul(blotch,.87),mul(fine,.42)))
        spots=ramp(zone,(.26,.88),(.71,.46),(1.096,0))
        # Small islands of ochre lichen and spalled aggregate.
        pigment=ramp(add(add(.5,blotch),mul(fine,.89)),(.24,(54,53,46)),(.42,(114,111,102)),(.63,(193,193,184)),(.82,(235,230,219)))
        color=mix(mul(spots,ramp(add(.5,blotch),(.23,.95),(.46,.29),(.81,.55))),color,pigment)
        color=mix(ramp(add(moss,add(blotch,mul(fine,.51))),(.31,.86),(.87,.43),(1.31,0)),color,srgb((43,46,33)))
        # Irregular moss ridges and embedded dirt darken the wet joints.
        joint=ramp(add(add(.5,cen(broad,2.56)),blotch),(.24,.86),(.632,.16),(.76,0))
        color=mix(mul(joint,calc('POWER',rim,.62)),color,srgb((53,58,30)))
    if kind==1:
        color=mix(ramp(add(patch(.37,-7.07,.19),mul(blotch,1.14)),(.21,.91),(.98,.18),(1.3,0)),color,srgb((55,53,46)))
        color=mix(ramp(add(grit,cen(grains,.84)),(.61,0),(.84,.42)),color,srgb((231,232,224)))
    if kind==2:
        grime=hotspot([(3.726,-1.12,.39),(3.793,-1.612,.24),(4.38,-1.03,.39),(4.392,.183,.253),(3.816,2.63,.418),(4.17,2.923,.217),(3.66,.393,.164)])
        color=mix(ramp(add(grime,mul(blotch,.94)),(.08,.86),(.93,.22),(1.48,0)),color,srgb((76,71,66)))
        side=calc('ABSOLUTE',add(x,-4.067),0.)
        color=mix(ramp(add(side,mul(blotch,.064)),(.29,0),(.345,.285),(.394,.52)),color,srgb((109,110,101)))
    color=colmul(color,ramp(add(add(x,mul(y,-.19)),cen(broad,2.1)),(0.,.97),(1.,1.021))) if kind==0 else color
    return color
