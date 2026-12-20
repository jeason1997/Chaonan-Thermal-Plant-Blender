"""航拍镜头的轻微像差、亮部扩散和传感器色彩。通过场景合成节点保留可调整性。"""
import bpy
def apply(sc):
 t=bpy.data.node_groups.new('航拍 · 光学响应','CompositorNodeTree')
 sc.compositing_node_group=t
 t.interface.new_socket(name='成片',in_out='OUTPUT',socket_type='NodeSocketColor')
 def create(key,x,y,label):
  n=t.nodes.new(key);n.location=(x,y);n.label=label
  return n
 link=t.links.new
 def mix(a,b,factor,blend,x,y,label):
  n=create('ShaderNodeMixRGB',x,y,label);n.blend_type=blend
  n.inputs[0].default_value=factor
  link(a,n.inputs[1])
  if isinstance(b,tuple):n.inputs[2].default_value=b
  else:link(b,n.inputs[2])
  return n.outputs[0]
 src=create('CompositorNodeRLayers',-1140,380,'Cycles · 线性光')
 src.scene=sc
 original=src.outputs['Image']
 # 保留边缘微对比，同时让高光从金属边缘往外少量扩散
 def spread(a,r,x,y,label):
  n=create('CompositorNodeBlur',x,y,label)
  link(a,n.inputs[0]);n.inputs['Size'].default_value=(r,r)
  return n.outputs[0]
 inner=spread(original,1.68,-878,95,'镜头点扩散')
 base=mix(original,inner,.401,'MIX',-606,360,'光学低通')
 outer=spread(original,19.6,-594,-45,'逆光散射')
 base=mix(base,outer,.051,'MIX',-357,360,'镜片间杂散光')
 correct=create('CompositorNodeHueSat',-131,360,'传感器色彩')
 link(base,correct.inputs[0])
 correct.inputs['Saturation'].default_value=1.034
 base=mix(correct.outputs[0],(1.013,.978,1.023,1),1.,'MULTIPLY',90,360,'日光白平衡')
 # 宽半径的反差补偿，避免抗锯齿后的暗部失去结构
 details=spread(base,5.75,329,-81,'中频')
 detail=mix(base,details,1.,'SUBTRACT',573,8,'局部反差')
 result=mix(base,detail,.085,'ADD',830,345,'相机锐度')
 # 轻微的周边衰减与感光颗粒。主输入决定合成的实际尺寸
 import numpy as np
 height,width=1080,1920
 y,x=np.mgrid[-1:1:complex(height),-1:1:complex(width)]
 grain=np.random.default_rng(63487).normal(.5,.108,(height,width))-.075*(x*x+.59*y*y)**2
 pixels=np.ones((height,width,4),dtype='f')
 pixels[:,:,:3]=np.clip(grain[:,:,None],.03,.97)
 im=bpy.data.images.new('航拍 · 感光层',width=width,height=height,alpha=False)
 im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(pixels.ravel());im.update();im.pack()
 film=create('CompositorNodeImage',829,87,'感光颗粒与周边光量');film.image=im
 result=mix(result,film.outputs[0],.063,'OVERLAY',1050,345,'感光层')
 end=create('NodeGroupOutput',1277,351,'成片')
 link(result,end.inputs[0])
