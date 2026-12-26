"""Optical flare and the capture pipeline, stored in the native compositor."""
import bpy,os
def capture(sc):
 nt=bpy.data.node_groups.new('Camera  /  veiling, transfer and acuity','CompositorNodeTree')
 sc.compositing_node_group=nt
 nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
 def n(t,x,y=0,label=''):
  b=nt.nodes.new(t);b.location=x,y;b.label=label
  return b
 def wire(a,b):nt.links.new(a,b)
 def mix(source,other,fac,x,y=0,op='MIX',label=''):
  b=n('ShaderNodeMix',x,y,label);b.data_type='RGBA';b.blend_type=op;b.clamp_factor=False
  wire(source,b.inputs[6]);wire(other,b.inputs[7]);b.inputs[0].default_value=fac
  return b.outputs[2]
 def blur(source,r,x,y):
  b=n('CompositorNodeBlur',x,y)
  b.inputs['Size'].default_value=(r,r)
  if r>=15:b.inputs['Type'].default_value='Fast Gaussian'
  wire(source,b.inputs[0])
  return b.outputs[0]
 def gamma(source,k,x):
  b=n('ShaderNodeGamma',x);wire(source,b.inputs[0]);b.inputs[1].default_value=k
  return b.outputs[0]
 source=n('CompositorNodeRLayers',-1200).outputs[0]
 broad=blur(source,170,-970,-328)
 bleed=blur(source,41,-970,-624)
 a=mix(source,broad,.021,-720,0,label='Diffuse flare')
 a=mix(a,bleed,.009,-510)
 p=gamma(a,.48,-300)
 soft=blur(p,1.85,-40,-370)
 local=blur(p,8,-40,-691)
 sharp=mix(p,soft,-.318,232,0,label='Detail')
 q=mix(sharp,local,-.085,453)
 q=gamma(q,1/.48,673)
 wire(q,n('NodeGroupOutput',938).inputs[0])
def write(sc,path,tag,quality=86):
 sc.render.filepath=os.path.join(path,tag+'.png')
 bpy.ops.render.render(write_still=True)
 if not quality:return
 # Store the camera JPEG as well as a lossless PNG of its decoded RGB.
 frame=bpy.data.images.get('Render Result')
 enc=sc.render.image_settings;enc.file_format='JPEG';enc.quality=quality
 fn=os.path.join(path,tag+'_camera.jpg')
 frame.save_render(fn,scene=sc)
 enc.file_format='PNG'
 still=bpy.data.images.load(fn);still.file_format='PNG'
 still.filepath_raw=sc.render.filepath;still.save()
 bpy.data.images.remove(still)
