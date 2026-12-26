"""Camera views offset in world coordinates for geometric validation."""
import math
import bpy
from mathutils import Matrix
def add_views(main):
    def r(axis,a):
        return Matrix.Rotation(math.radians(a),3,axis)
    main.name='01 | Sidewalk'
    for name,delta,yaw,pitch,roll in [
        ('02 | From the planting edge',(-.31,.20,.15),14.3,44.5,2.05),
        ('03 | From the tactile strip',(.36,-.10,.11),30.4,46.9,3.85)]:
        c=bpy.data.objects.new(name,main.data.copy())
        main.users_collection[0].objects.link(c)
        c.location=[m+s for m,s in zip(main.location,delta)]
        c.rotation_euler=(r('Z',yaw)@r('X',90-pitch)@r('Y',roll)).to_euler()
        c.data.dof.focus_distance=2.27
        c.hide_render=True
        c.data.display_size=.14
    main.data.display_size=.14
