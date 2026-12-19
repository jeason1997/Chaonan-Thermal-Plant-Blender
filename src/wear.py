"""将局部采样固定在模型表面。地面用厂区米制坐标，屋面用本体坐标。"""
from pathlib import Path
import numpy as np,bpy
from functools import lru_cache
from geo import node
source=np.load(Path(__file__).resolve().parents[1]/'surface/onsite.npz')
def plate(pixels,i):
 if i<2:return pixels
 # 从实测端向另一端延伸时让材质渐变回参数化底层
 y=np.linspace(-65,89,pixels.shape[1])
 s=source['s'+str(i)]
 lo,hi=source['extent'+str(i)]
 u=(y-lo)/(hi-lo)
 valid=np.clip((y-lo)/6,0,1)*np.clip((hi+2-y)/3,0,1)
 v=np.linspace(-.06,1.06,len(pixels))
 sample=s[np.clip(u*(len(s)-1),0,len(s)-1).astype(int)[None,:],np.clip(v*(s.shape[1]-1),0,s.shape[1]-1).astype(int)[:,None]].astype('f')/255
 edge=np.clip((v-.01)*10,0,1)*np.clip((1.08-v)*11,0,1)
 runoff=np.random.default_rng(905+i)
 w=np.interp(v,np.linspace(-.06,1.06,37),runoff.normal(size=37))
 valid=np.clip((y[None,:]-lo+w[:,None]*1.51)/12,0,1)*np.clip((hi+2-y[None,:]+w[:,None]) / 4,0,1)
 amount=(valid*edge[:,None]*.89).astype('f')
 sample*=np.clip(1+.032*w+.039*runoff.normal(size=len(w)),.74,1.22).astype('f')[:,None,None]
 if i>=4:sample*=.858
 d=pixels[:,:,0:3]
 # 高频折边与钉缝来自几何，保留旧钢板的青灰与冲刷分界
 d+=amount[:,:,None]*(sample-d)
 pixels[:,:,3]+=amount*(np.clip(.584-(sample[:,:,2]-sample[:,:,0])*.57,.255,.61)-pixels[:,:,3])
 return pixels
@lru_cache(None)
def patch(name):
 data=source[name]
 if data.ndim==2:
  value=data.astype('f')*(1./255)
  pixels=np.empty((*value.shape,4),dtype='f')
  pixels[:,:,:3]=value[:,:,None];pixels[:,:,3]=1.
 else:
  pixels=np.ones((*data.shape[:2],4),dtype='f')
  pixels[:,:,:3]=data[::-1].astype('f')*(1./255)
 im=bpy.data.images.new('实地 · '+name,width=data.shape[1],height=data.shape[0],alpha=False)
 im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(pixels.ravel())
 im.update();im.pack()
 return im
def mount(m,kind):
 name=m.name
 if name.endswith('777573'):
  add(m,'district',.95);return
 if name.startswith('标线 ·'):
  add(m,'ground',1.);return
 label=next((v for k,v in [('化验室','lab'),('取样间','pump'),('脱硫配套','unit'),('化水车间','hall')] if k in name),None)
 if label and '屋面水泥' in name:
  add(m,label,.93)
 elif kind=='水泥屋面' and '园区' in name:
  add(m,'lab',.4)
 elif name in ['红砖广场','院落铺装','道路砖','停车场','广场铺装','煤车接驳坪'] or ('铺装' in name and '墙' not in name):
  add(m,'ground',.73)
 elif kind in ['铺路沥青','砂砾路面'] or name in ['厂区混凝土','混凝土 · 院落分仓','行政院 · 路面','厂房外围 · 水泥']:
  add(m,'ground',.97)
def add(m,key,factor):
 t=m.node_tree;l=t.links.new
 p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
 base=p.inputs['Base Color']
 if not base.is_linked:return
 old=base.links[0].from_socket
 tc=node(t,'TexCoord',-540,932)
 tex=node(t,'TexImage',-35,986,image=patch(key))
 tex.extension='EXTEND'
 if key in ['ground','district']:
  pos=node(t,'NewGeometry',-846,990)
  shift=node(t,'VectorMath',-574,1045,operation='ADD')
  shift.inputs[1].default_value=(180,150,0) if key=='ground' else (650,700,0)
  l(pos.outputs['Position'],shift.inputs[0])
  scale=node(t,'VectorMath',-345,1089,operation='SCALE')
  scale.inputs['Scale'].default_value=1/(380 if key=='ground' else 1400)
  l(shift.outputs[0],scale.inputs[0]);l(scale.outputs[0],tex.inputs[0])
  mean=141
 else:
  l(tc.outputs['Generated'],tex.inputs[0]);mean=144
 adjust=node(t,'VectorMath',236,1070,operation='SCALE')
 l(tex.outputs[0],adjust.inputs[0]);adjust.inputs['Scale'].default_value=255/mean
 mul=node(t,'MixRGB',339,695,blend_type='MULTIPLY')
 mul.inputs[0].default_value=factor;l(old,mul.inputs[1]);l(adjust.outputs[0],mul.inputs[2]);l(mul.outputs[0],base)
 # 修补砂浆和轮辙有不同的反射宽度
 if key in ['ground','district']:
  rough=p.inputs['Roughness']
  if rough.is_linked:
   bias=node(t,'Math',149,1280,operation='SUBTRACT');l(tex.outputs[0],bias.inputs[0]);bias.inputs[1].default_value=.55
   tune=node(t,'Math',375,1304,operation='MULTIPLY_ADD',use_clamp=True)
   l(bias.outputs[0],tune.inputs[0]);tune.inputs[1].default_value=.52
   l(rough.links[0].from_socket,tune.inputs[2]);l(tune.outputs[0],rough)
