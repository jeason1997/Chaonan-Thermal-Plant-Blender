"""厂区米制几何工具。按功能分组，材质共用，保留局部枢轴。"""
import bpy, math, random, numpy as np
from math import pi,sin,cos,exp
from mathutils import Vector
from functools import lru_cache
sc=bpy.context.scene
def collection(name):
 c=bpy.data.collections.get(name)
 if c is None:
  c=bpy.data.collections.new(name)
  sc.collection.children.link(c)
 return c
def node(t,kind,x,y,**props):
 n=t.nodes.new('ShaderNode'+kind);n.location=(x,y)
 for k,v in props.items():setattr(n,k,v)
 return n
def color(hexv):
 return tuple(((int(hexv[k:k+2],16)/255+.055)/1.055)**2.4 for k in (0,2,4))+(1,)
def mathnode(t,op,a,b,x,y):
 m=node(t,'Math',x,y,operation=op)
 for i,v in enumerate([a,b]):
  if isinstance(v,(float,int)):m.inputs[i].default_value=v
  else:t.links.new(v,m.inputs[i])
 return m.outputs[0]
# 统一采用距离衰减，天际线颜色在全部视角保持连续
def atmosphere():
 global fog
 t=fog=bpy.data.node_groups.new('潮湿空气 · 距离衰减','ShaderNodeTree')
 t.interface.new_socket(name='地物',in_out='INPUT',socket_type='NodeSocketShader')
 t.interface.new_socket(name='出射',in_out='OUTPUT',socket_type='NodeSocketShader')
 a=t.nodes.new('NodeGroupInput');a.location=(160,300)
 z=t.nodes.new('NodeGroupOutput');z.location=(720,150)
 path=node(t,'LightPath',-740,-130)
 d=node(t,'CameraData',-760,200).outputs['View Distance']
 rho=mathnode(t,'SUBTRACT',d,93,-735,540)
 rho=mathnode(t,'MAXIMUM',rho,0,-532,540)
 rho=mathnode(t,'MULTIPLY',rho,.74,-382,540)
 near=mathnode(t,'MULTIPLY',d,.26,-734,719)
 column=mathnode(t,'ADD',rho,near,-530,710)
 q=node(t,'NewGeometry',-1520,-440)
 sun=node(t,'VectorMath',-1300,-420,operation='DOT_PRODUCT')
 sun.inputs[1].default_value=(.425,.90,.06)
 t.links.new(q.outputs['Incoming'],sun.inputs[0])
 forward=mathnode(t,'MAXIMUM',sun.outputs['Value'],0,-1110,-285)
 beam=mathnode(t,'POWER',forward,2.25,-939,-256)
 gain=mathnode(t,'MULTIPLY',beam,.798,-767,-209)
 deep=mathnode(t,'MULTIPLY',mathnode(t,'MAXIMUM',mathnode(t,'SUBTRACT',d,530,-1310,419),0,-1111,511),.126,-910,375)
 column=mathnode(t,'ADD',column,deep,-620,912)
 column=mathnode(t,'MULTIPLY',column,mathnode(t,'ADD',gain,1,-773,88),-365,711)
 # 沿海低空湿度大，越过雾层的山脊仍能被辨认。用高度调节远景的有效光程
 altitude=node(t,'SeparateXYZ',-1433,932);t.links.new(q.outputs['Position'],altitude.inputs[0])
 def fraction(u,start,span,x,y):
  m=node(t,'Math',x,y,operation='MULTIPLY',use_clamp=True)
  t.links.new(mathnode(t,'SUBTRACT',u,start,x-230,y),m.inputs[0]);m.inputs[1].default_value=1/span
  return m.outputs[0]
 high=fraction(altitude.outputs[2],9,101,-1035,1146)
 away=fraction(d,1350,1130,-1020,1374)
 relief=mathnode(t,'MULTIPLY',high,away,-788,1231)
 # 海雾主要积聚在低处。对后撤到塘群背后的逆光山脊，按高出雾层的比例修正有效光程
 remote=fraction(d,3850,1230,-1020,1649)
 offset=mathnode(t,'MULTIPLY',remote,.45,-812,1653)
 strength=mathnode(t,'ADD',offset,.218,-595,1575)
 factor=mathnode(t,'SUBTRACT',1,mathnode(t,'MULTIPLY',relief,strength,-598,1301),-408,1301)
 column=mathnode(t,'MULTIPLY',column,factor,-219,912)
 f=mathnode(t,'MULTIPLY',column,-.000435,-550,245)
 f.node.name='空气密度';sun.name='向光'
 e=mathnode(t,'POWER',math.e,f,-380,240)
 k=mathnode(t,'SUBTRACT',1.,e,-210,230)
 k=mathnode(t,'MULTIPLY',k,path.outputs['Is Camera Ray'],-10,225)
 m=node(t,'MixShader',480,180);l=t.links.new
 s=node(t,'Emission',185,0);s.name='空气散射'
 # 逆光时空气中的散射光更强，使山脊、海平线与天空在远端衔接
 weight=mathnode(t,'SUBTRACT',d,510,-667,-543)
 ramp=node(t,'Math',-485,-435,operation='MULTIPLY',use_clamp=True)
 l(weight,ramp.inputs[0]);ramp.inputs[1].default_value=1/4080
 mix=node(t,'Math',-318,-393,operation='MULTIPLY',use_clamp=True)
 mix.inputs[0].default_value=.93;l(forward,mix.inputs[1])
 tc=node(t,'MixRGB',-52,-319);tc.inputs[1].default_value=(.164,.218,.33,1)
 tc.inputs[2].default_value=(.48,.55,.699,1)
 l(mix.outputs[0],tc.inputs[0])
 mist=node(t,'MixRGB',194,-372)
 mist.inputs[1].default_value=(.182,.218,.294,1)
 l(ramp.outputs[0],mist.inputs[0]);l(tc.outputs[0],mist.inputs[2]);l(mist.outputs[0],s.inputs[0])
 l(k,m.inputs[0]);l(a.outputs[0],m.inputs[1]);l(s.outputs[0],m.inputs[2]);l(m.outputs[0],z.inputs[0])
def surface(t,socket):
 g=node(t,'Group',780,0,node_tree=fog);out=node(t,'OutputMaterial',1030,0)
 t.links.new(socket,g.inputs[0]);t.links.new(g.outputs[0],out.inputs[0])
@lru_cache(None)
def mat(name,hexv,metal=0,rough=.65,weather=.18,scale=.32):
 if name=='近岸海面':
  metal,rough,hexv=.047,.45,'31889f'
 m=bpy.data.materials.new(name);m.use_nodes=True
 rgba=color(hexv)
 m.diffuse_color=rgba;m.roughness=rough;m.metallic=metal
 t=m.node_tree;t.nodes.clear();l=t.links.new
 p=node(t,'BsdfPrincipled',480,0)
 p.inputs['Base Color'].default_value=rgba;p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if name in ('锅炉四 · 烤漆钢板','锅炉五 · 旧漆面','锅炉浅灰铝皮屋面'):
  p.inputs['Coat Weight'].default_value=.54
  p.inputs['Coat Roughness'].default_value=.27
  p.inputs['Coat IOR'].default_value=1.69
 if name=='向阳鱼塘':
  light=node(t,'Emission',279,318)
  light.inputs[0].default_value=(3.32,3.66,3.97,1)
  k=node(t,'MixShader',580,264);k.inputs[0].default_value=.85
  l(p.outputs[0],k.inputs[1]);l(light.outputs[0],k.inputs[2]);surface(t,k.outputs[0])
 elif name=='山林 · 远岫':
  # 远处受到大气散射，保留山体低频色彩
  s=node(t,'Emission',247,247);s.inputs[0].default_value=(.099,.126,.195,1)
  layer=node(t,'MixShader',570,313);layer.inputs[0].default_value=.89
  l(p.outputs[0],layer.inputs[1]);l(s.outputs[0],layer.inputs[2]);surface(t,layer.outputs[0])
 else:surface(t,p.outputs[0])
 if name=='近岸海面':
  # 海面波纹在低掠角下保留蓝绿色
  p.inputs['Specular IOR Level'].default_value=.09
 if name.startswith('田垄 '):
  tc=node(t,'TexCoord',-1550,558)
  v=node(t,'VectorMath',-1280,532,operation='MULTIPLY')
  v.inputs[1].default_value=(.06,2.8,.11)
  l(tc.outputs['Object'],v.inputs[0])
  grain=node(t,'TexNoise',-1020,493)
  l(v.outputs[0],grain.inputs[0]);grain.inputs['Scale'].default_value=1;grain.inputs['Detail'].default_value=3.2
  shift=node(t,'ValToRGB',-750,570)
  shift.color_ramp.elements[0].color=(.56,.51,.44,1);shift.color_ramp.elements[0].position=.276
  shift.color_ramp.elements[1].color=(1.39,1.43,1.22,1);shift.color_ramp.elements[1].position=.691
  l(grain.outputs[0],shift.inputs[0])
 if weather>0:
  tc=node(t,'TexCoord',-790,80)
  n=node(t,'TexNoise',-470,80);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=5;n.inputs['Roughness'].default_value=.69
  l(tc.outputs['Object'],n.inputs[0])
  r=node(t,'ValToRGB',-130,120);l(n.outputs[0],r.inputs[0]);l(r.outputs[0],p.inputs[0])
  for i,j in enumerate((-.92,.75)):
   a=r.color_ramp.elements[i];a.position=(.25,.75)[i];a.color=tuple(x*(1+weather*j) for x in rgba[:3])+(1,)
  if name.startswith('田垄 '):
   crop=node(t,'MixRGB',150,611,blend_type='MULTIPLY')
   crop.inputs[0].default_value=.76;l(r.outputs[0],crop.inputs[1]);l(shift.outputs[0],crop.inputs[2]);l(crop.outputs[0],p.inputs[0])
  if weather>.28:
   b=node(t,'Bump',210,-180);b.inputs['Strength'].default_value=.23;b.inputs['Distance'].default_value=.034
   l(n.outputs[0],b.inputs['Height']);l(b.outputs[0],p.inputs['Normal'])
 return m
def getmat(c):
 if not isinstance(c,str):return c
 m=c.strip('#')
 if m in ('999692','737578','afafb0','c8c9c9','99999d','b4b2ab','737475','a7a6a6','adabaa','a9a9a9','b1ada7','92989d','a3a2a0','9b9c9b','929496','aaaeb2','596271','b1ada7'):
  return mat('结构钢 · '+m,m,.42,.43,.27,1.1)
 if m in ('38393b','424952','34383f','3f444a','272f3b','353f40','233536','8599aa'):
  return mat('深色反光面 · '+m,m,.27,.245,.09,.42)
 if m in ('d2cdc9','d3cfc8','e2c79f','ddd9d2','b4b1ab','757475','84807e','a09077','aea59a','777573'):
  return mat('风化外墙与铺面 · '+m,m,.0,.79,.41,.68)
 return mat('色样 · '+m,m)
sill_coords={}
V=[];F=[];M=[];S=[];slots={};active=None;label=''
def group(name):
 global active,label
 flush();label=name;active=collection(name)
def mesh(v,f,c,smooth=False):
 if len(V)>90000 and not label.startswith(('乔木 · ','灌木 · ')):flush()
 idx=len(V);slot=slots.setdefault(c,len(slots))
 V.extend(v);F.extend(tuple(idx+j for j in face) for face in f)
 M.extend([slot]*len(f))
 S.extend(smooth if isinstance(smooth,list) else [smooth]*len(f))
def flush():
 if not V:return None
 me=bpy.data.meshes.new(label)
 v=np.asarray(V,dtype='f')
 origin=np.mean(v,axis=0,dtype='d');v-=origin
 if not np.isfinite(v).all():raise ValueError(label)
 for c in slots:me.materials.append(getmat(c))
 me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel())
 count=np.fromiter(map(len,F),dtype='i')
 me.loops.add(int(sum(map(len,F))))
 import itertools
 me.loops.foreach_set('vertex_index',np.fromiter(itertools.chain.from_iterable(F),dtype='i'))
 me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.cumsum(count,dtype='i')-count)
 me.polygons.foreach_set('material_index',np.array(M,dtype='i'))
 me.polygons.foreach_set('use_smooth',np.array(S,dtype='?'))
 if sill_coords:
  data=np.zeros((len(V),3),dtype='f')
  for index,h in sill_coords.items():
   data[index:index+4]=[(-1,h,1),(1,h,1),(1,0,1),(-1,0,1)]
  attr=me.attributes.new('窗台排水','FLOAT_VECTOR','POINT')
  attr.data.foreach_set('vector',data.ravel())
  sill_coords.clear()
 me.update(calc_edges=True)
 ob=bpy.data.objects.new(label,me);active.objects.link(ob);ob.location=origin
 V.clear();F.clear();M.clear();S.clear();slots.clear()
 return ob
cube=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
from corners import chamfer
def box(p,d,c,rot=0):
 small=min(d)
 # 连续砌体相接处没有倒角，避免墙体拼接出现厘米宽的假凹槽
 if label.startswith('辅房 · ') and p[2]<12 and .012<=small<=.3 and max(d)>.09:
  return chamfer(p,d,c,min(small*.105,.0028),rot,mesh)
 if small>=.147 and max(d)>1.12 and p[2]>.54 and abs(p[0])<185 and abs(p[1])<202:
  # 门洞、承台、栏板、灰库和机房边缘保留倒角反光
  rad=min(small*.107,.045)
  return chamfer(p,d,c,rad,rot,mesh)
 x,y,z=p;a,b,h=[u*.5 for u in d];co,si=cos(rot),sin(rot)
 mesh([(x+co*i-si*j,y+si*i+co*j,z+k) for k in (-h,h) for i,j in ((-a,-b),(a,-b),(a,b),(-a,b))],cube,c)
@lru_cache(None)
def sides(n):
 f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 return f+[tuple(reversed(range(n))),tuple(range(n,n*2))],[i<n and n>=10 for i in range(n+2)]
@lru_cache(None)
def circle(n):
 return [(cos(i*2*pi/n),sin(i*2*pi/n)) for i in range(n)]
def cyl(p,r,h,c,n=24,r2=None):
 if r2 is None:r2=r
 x,y,z=p;f,s=sides(n)
 mesh([(x+a*d,y+b*d,z+k) for k,d in ((-h/2,r),(h/2,r2)) for a,b in circle(n)],f,c,s)
def rod(p,q,r,c,n=8):
 a,b=Vector(p),Vector(q);z=(b-a).normalized()
 if z.length<1e-7:return
 u=z.orthogonal().normalized();v=z.cross(u)
 vs=[(u*i+v*j)*r for i,j in circle(n)]
 f,s=sides(n);mesh([tuple(p+w) for p in (a,b) for w in vs],f,c,s)
# 四种树形与四套树冠色。实例只保留位置、冠幅、高度及绕主干的转角。
lamps=[]
plants=[[] for i in range(16)]
def tree(x,y,h,seed=0):
 selector=sin(x*41.137+y*6.97+seed*.863+1)*42725.12
 i=int((selector-math.floor(selector))*len(plants))
 plants[i].append((x,y,h))
