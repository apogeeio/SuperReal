"""Linear-light camera response. All inputs come from this scene or noise."""
tree=bpy.data.node_groups.new('Daylight capture','CompositorNodeTree')
S.compositing_node_group=tree
tree.interface.new_socket(name="Image",in_out='OUTPUT',socket_type='NodeSocketColor')
def effect(name,params,x,y,tag=''):
    n=tree.nodes.new(name)
    n.label=tag;n.location=(x,y)
    for k,v in params.items():link(v,n.inputs[k])
    return n
def combine(a,b,mode,f,x,y,tag=''):
    m=effect('ShaderNodeMix',{},x,y,tag)
    m.data_type='RGBA';m.blend_type=mode;m.clamp_factor=False
    link(f,m.inputs[0]);link(a,m.inputs[6]);link(b,m.inputs[7])
    return m.outputs[2]
def gaussian(c,size,x,y):
    return effect('CompositorNodeBlur',{0:c,1:(size,size)},x,y).outputs[0]
def mathop(a,b,op,x,y):
    m=effect('ShaderNodeMath',{},x,y);m.operation=op
    link(a,m.inputs[0]);link(b,m.inputs[1])
    return m.outputs[0]
original=effect('CompositorNodeRLayers',{},-1800,300).outputs[0]
pix=effect('CompositorNodeImageCoordinates',{0:original},-1520,-420)
n=effect('ShaderNodeTexWhiteNoise',{0:pix.outputs['Uniform']},-1290,-420)
raw=combine(n.outputs[0],n.outputs[1],'MIX',.11,-1070,-445)
grain=combine(raw,bw(.5),'SUBTRACT',1,-825,-435)
glass=effect('CompositorNodeLensdist',{0:original,'Distortion':.00046,'Dispersion':.00122,'Fit':True},-1550,650).outputs[0]
original=combine(original,glass,'MIX',.27,-1350,1000,'Lens MTF')
small=gaussian(original,1.62,-1490,60)
soft=combine(original,small,'MIX',.33,-1250,450,'Pixel aperture')
local=gaussian(soft,3.6,-1040,94)
sharp=combine(soft,local,'MIX',-.309,-755,594,'Local contrast')
wide=gaussian(original,38,-730,248)
base=combine(sharp,wide,'MIX',.036,-485,568,'Veiling glare')
noisy=combine(base,grain,'ADD',.0066,-248,562,'Read noise')

power=combine(grain,bw(1),'ADD',1,-485,-280)
noisy=combine(noisy,power,'MULTIPLY',.131,238,554,'Shot noise')
effect('NodeGroupOutput',{0:noisy},510,525)
