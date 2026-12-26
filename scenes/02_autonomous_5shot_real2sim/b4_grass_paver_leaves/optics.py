# Camera response in the scene compositor. All sensor samples are synthesized from a seeded RNG.
nt=bpy.data.node_groups.new('Wide camera   •   lens and sensor','CompositorNodeTree')
scene.compositing_node_group=nt
nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
def comp(kind,x,y,caption):
    n=nt.nodes.new(kind)
    n.location=(x,y)
    n.label=caption
    return n
def cmix(x,y,a,b,mode='MIX',f=1.,caption=''):
    n=comp('ShaderNodeMix',x,y,caption);n.data_type='RGBA';n.blend_type=mode
    n.clamp_result=False
    attach(a,n.inputs[6]);attach(b,n.inputs[7]);attach(f,n.inputs[0])
    return n.outputs[2]
def gamma(x,y,a,g):
    n=comp('ShaderNodeGamma',x,y,'Transfer')
    attach(a,n.inputs[0]);n.inputs[1].default_value=g
    return n.outputs[0]
def blur(x,y,img,size):
    b=comp('CompositorNodeBlur',x,y,'Lens spread')
    attach(img,b.inputs[0]);b.inputs[1].default_value=(size,size)
    return b.outputs[0]
w,h=int(1080*scene.render.resolution_percentage/100),int(1440*scene.render.resolution_percentage/100)
def sensor_map(name,rgb):
    im=bpy.data.images.new(name,width=w,height=h,alpha=False)
    im.colorspace_settings.name='Non-Color'
    pixels=np.ones((h,w,4),dtype='f')
    pixels[:,:,:3]=np.clip(rgb,0.,1.)
    im.pixels.foreach_set(pixels.ravel())
    im.pack()
    sample=comp('CompositorNodeImage',-30,-490 if 'Grain' in name else -830,name)
    sample.image=im
    return sample.outputs[0]
rng=np.random.default_rng(1221)
u,v=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h))
lightfall=sensor_map('Lens shading',(1.-.038*(u*u+.79*v*v)-.074*np.maximum(v-u-.56,0.)**1.88)[:,:,None])
raw=comp('CompositorNodeRLayers',-1140,210,'Cycles radiance').outputs[0]
raw=cmix(-927,250,raw,(1.142,1.151,1.134,1),'MULTIPLY',caption='White balance')
raw=cmix(-713,250,raw,(.023,.022,.022,1),'ADD',caption='Shadow toe')
spread=blur(-510,0,raw,1.87)
raw=cmix(-284,250,raw,spread,'MIX',.405,'Sampling')
raw=cmix(-55,250,raw,lightfall,'MULTIPLY',caption='Cosine falloff')
raw=gamma(168,250,raw,.45455)
# Restrained local sharpening in the sensor's nonlinear range
low=blur(370,530,raw,3.05)
high=cmix(581,533,raw,low,'SUBTRACT',caption='Microcontrast')
raw=cmix(806,188,raw,high,'ADD',.71,'Detail')
g=rng.normal(0.,.128,(h,w,1))+rng.normal(0.,.053,(h,w,3))
noise_image=sensor_map('Grain   •   RGB response',.5+g)
noise_image=cmix(641,-335,noise_image,(.5,.5,.5,1),'SUBTRACT')
raw=cmix(1010,250,raw,noise_image,'ADD',.091,'Sensor noise')
raw=gamma(1212,250,raw,2.2)
output=comp('NodeGroupOutput',1420,250,'Developed image')
attach(raw,output.inputs[0])
