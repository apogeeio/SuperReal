"""Display the main camera in the Layout workspace and record the measured secondary angle."""
import bpy
from mathutils import Vector
from math import degrees
scene=bpy.context.scene
main=scene.camera
secondary=next(o for o in scene.objects if o.type=='CAMERA' and o!=main)
bpy.context.view_layer.update()
axis=Vector((0,0,-1))
angle=degrees((main.matrix_world.to_quaternion()@axis).angle(secondary.matrix_world.to_quaternion()@axis))
secondary.name=f'Offset view   •   {angle:.1f} degrees'
main.data.name='Wide angle   •   Main'
secondary.data.name='Wide angle   •   Offset'
for screen in bpy.data.screens:
    if not screen.name.startswith('Layout'):continue
    for area in screen.areas:
        if area.type!='VIEW_3D':continue
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=0
        space.overlay.show_overlays=False
        space.shading.color_type='MATERIAL'
