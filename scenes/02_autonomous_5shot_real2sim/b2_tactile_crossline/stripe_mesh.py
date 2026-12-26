import numpy as np
import bpy
def apply_stripes(root,s,make_obj,slab_mat):
    group=bpy.data.collections.new('Traffic paint | Extruded')
    s.collection.children.link(group)
    for i in range(3):
        name='Mark_%d'%i
        data=np.load(root/'surfaces'/(name+'.npz'))
        co=data['coords'];h,w,d=co.shape
        mesh=bpy.data.meshes.new(name)
        mesh.vertices.add(h*w)
        mesh.vertices.foreach_set('co',co.ravel())
        idx=np.arange(h*w,dtype=np.int32).reshape((h,w))[:-1,:-1].reshape(-1,1)
        ids=(idx+np.array((0,1,w+1,w),np.int32)).ravel()
        mesh.loops.add(len(ids))
        mesh.loops.foreach_set('vertex_index',ids)
        mesh.polygons.add(len(idx))
        mesh.polygons.foreach_set('loop_start',np.arange(0,len(ids),4,dtype=np.int32))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(idx),dtype=bool))
        mesh.update(calc_edges=True)
        uvlay=mesh.uv_layers.new(name='Strip chainage')
        u,v=np.meshgrid(data['u'],data['v'])
        uvlay.data.foreach_set('uv',np.column_stack((u.ravel(),v.ravel()))[ids].astype('f').ravel())
        mesh.materials.append(slab_mat(dict(name=name,kind='thermoplastic',albedo=(235,194,142))))
        make_obj(name,mesh,group)
