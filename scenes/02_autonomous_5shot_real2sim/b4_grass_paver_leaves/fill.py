# Pack loose gravel into the residual voids around cut blocks, avoiding larger embedded pieces.
from mathutils.bvhtree import BVHTree
bb=BVHTree.FromPolygons(pavers.v+border.v,pavers.f+[tuple(i+len(pavers.v) for i in f) for f in border.f])
def void(x,y):
    return bb.ray_cast((x,-y,.08),(0,0,-1),.113)[0] is None
def fill_void(x,y,rad):
    if void(x,y):
        r=R(.055,rad)
        rock(stones,x,y,-.05+R(-.012,.002),r,r*R(.53,.96),min(r*.82,R(.042,.069)),grey() if U()<.74 else humus(),I(5,7))
random.seed(9373)
for i in range(320):
    fill_void(2+R(-.19,.19),R(-4.56,5.3),.109)
for i in range(170):
    fill_void(R(-.18,2.056),C([-3.084,-1.024])+R(-.171,.171),.107)
for i in range(360):
    fill_void(R(3.488,3.67),R(-4.2,4.26),.097)
for i in range(260):
    fill_void(R(-5.46,2.528),R(-4.646,-4.52),.071)
for s,amount in patches:
    x,y,rot,mag=s
    if (rot and x<3.4) or (y>=-.85 and x>=-.5) or (x in [-.0,-1.0,-3.0] and y>=-2.32):
        for i in range(I(1,7)):
            fill_void(*offset(s,R(-.226,.226),R(-.118,.118)),R(.079,.147))
# Keep the tops of large chips within openings where two courses meet.
stones.v=[(x,y,z if z<-.031 or void(x,-y) else -.031) for x,y,z in stones.v]
