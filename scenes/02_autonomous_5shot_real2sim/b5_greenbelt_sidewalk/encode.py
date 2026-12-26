"""Blender JPEG camera codec, decoded into a lossless PNG container."""
import bpy
from pathlib import Path
def decode_camera(jpg,path):
    take=bpy.data.images.load(str(jpg),check_existing=False)
    assert take.size[0]>0 and take.size[1]>0
    scene=bpy.data.scenes.new("sRGB transfer")
    scene.view_settings.view_transform='Standard'
    scene.view_settings.use_curve_mapping=False
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.image_settings.color_depth='8'
    scene.render.dither_intensity=0
    take.save_render(str(path),scene=scene)
    bpy.data.images.remove(take)
    bpy.data.scenes.remove(scene)
def encode_camera(S,base,quality,keep=False):
    S.render.image_settings.file_format='JPEG'
    S.render.image_settings.quality=quality
    jpg=base.with_name(base.stem+'_camera.jpg')
    bpy.data.images['Render Result'].save_render(filepath=str(jpg),scene=S)
    S.render.image_settings.file_format='PNG'
    decode_camera(jpg,base.with_name(base.stem+'_mobile.png') if keep else base)
