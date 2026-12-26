label=os.environ.get('LABEL','rebuild')
if os.environ.get('SAVE','1')=='1':
    test=cam.copy()
    test.data=cam.data.copy()
    test.name='Offset view'
    target=cam.matrix_world @ Vector((0,0,-7.6))
    test.location=cam.location+Vector((1.67,-.71,-1.38))
    test.rotation_euler=(target-test.location).to_track_quat('-Z','Y').to_euler()
    test.rotation_euler.rotate_axis('Z',.67)
    lighting.objects.link(test)
    exec((root/'setup_views.py').read_text())
    scene.render.filepath='//'+label+'.png'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(label+'.blend')),compress=True)
scene.render.filepath=str(root/(label+'.png'))
bpy.ops.render.render(write_still=True)
if os.environ.get('SAVE','1')=='1':
    scene.camera=test
    scene.render.filepath=str(root/(label+'_offset.png'))
    bpy.ops.render.render(write_still=True)
