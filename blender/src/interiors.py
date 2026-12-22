"""按窗洞的真实边界生成分间坐标，房内照明和外窗遮挡分开取样。"""
import bpy,numpy as np
from geo import node
from weather import setval
UV='窗洞 · 室内分间'
C,R=20,24
def glass(m):
 return m and not m.name.startswith('背漆玻璃 · 民居') and m.name.startswith(('色样 · 556164','色样 · 4d585c','色样 · 515661','背漆玻璃','车间烟灰玻璃','深色反光面 · 34383f'))
def rooms():
 # 每个房间有近处窗框、遮光帘和另一层内壁。行号决定开间类型及占用率。
 w,h=128,84
 out=np.zeros((R*h,C*w,4),dtype='f');out[:,:,3]=1
 rng=np.random.default_rng(16815)
 y,x=np.mgrid[:h,:w].astype('f');x=(x+.5)/w;y=(y+.5)/h
 for r in range(1,R):
  home=7<=r<=12
  work=r in (13,14,15)
  for c in range(C):
   a=out[r*h:(r+1)*h,c*w:(c+1)*w]
   # 厂房顶灯偏中性，住宅的灯具、窗帘更暖
   palette=([(1.,.52,.196),(1.,.71,.39),(1.,.375,.117),(.62,.8,1.),(1.,.826,.618)] if home else
            [(.83,.93,1.),(1.,.826,.543),(.651,.81,1.),(.771,.942,.93),(1.,.691,.393)])
   tint=np.array(palette[rng.integers(len(palette))],dtype='f')
   room=rng.uniform(.55,.85)
   if r>=16:room=0.
   elif r in (2,4,9,12,14):room*=rng.uniform(.23,.57)
   elif r in (6,8,11,15):room*=rng.uniform(.82,1.2)
   if rng.random()<.09:room*=.07
   nx=2 if home else int(rng.integers(2,5))
   frame=(abs(x-.5)>.476)|(abs(y-.5)>.456)|(abs((x*nx+.5)%1-.5)<.014*nx)
   if not home or rng.random()<.46:frame|=abs(y-rng.uniform(.62,.79))<.019
   # 窗外积尘、百叶投影及垂下的窗帘
   border=np.minimum.reduce((x,1-x,y,1-y))
   mask=(.62+.38*np.clip(border*7.,0,1))*(1-.971*frame)
   if rng.random()<(.76 if home else .37):
    cover=(x<rng.uniform(.02,.38))|(x>rng.uniform(.64,1))
    mask*=np.where(cover,.29+.145*np.cos(x*rng.uniform(80,150)),1)
   if rng.random()<.4:
    mask*=np.where(y>rng.uniform(.19,.84),.28+.135*np.sin(y*105),1)
   # 内壁暖光，灯条及灯下的桌面。每间房的暗部和遮挡独立。
   lx=rng.uniform(.18,.83);ly=rng.uniform(.69,.963)
   halo=np.exp(-((x-lx)**2*5.3+(y-ly)**2*5.8))
   val=.105+.26*y+.399*halo
   val*=np.where((x<.119)|(x>.909),.54,1.)
   if not home:
    for i in range(2 if rng.random()<.66 else 1):
     level=ly-i*.217
     val+=1.36*((abs(x-lx)<(.145+i*.055))&(abs(y-level)<.026))
   else:val+=1.07*np.exp(-((x-lx)**2*242+(y-ly)**2*210))
   val*=np.where(y<.232+.095*abs(x-.5),.43,1)
   for i in range(rng.integers(2,6)):
    left=rng.uniform(-.16,.98)
    val*=np.where((x>left)&(x<left+rng.uniform(.057,.32))&(y<rng.uniform(.136,.55)),rng.uniform(.07,.53),1.)
   if rng.random()<.52:
    val*=np.where(abs(x-rng.uniform(.07,.93))<.041,.13,1)
   a[:,:,:3]=np.clip(tint*val[:,:,None]*room,0,1)
   a[:,:,3]=np.clip(mask*(rng.uniform(.77,1.)+rng.normal(0,.018,(h,w))),0,1)
 im=bpy.data.images.new('室内 · 窗框与分间照明',width=w*C,height=h*R,alpha=True)
 im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED'
 im.pixels.foreach_set(out.ravel());im.update();im.pack();return im
def assign(ob):
 me=ob.data
 slots=np.array([bool(glass(m)) for m in me.materials])
 if not slots.any():return 0
 def read(seq,name,width=1,dtype='f'):
  buf=np.empty(len(seq)*width,dtype=dtype);seq.foreach_get(name,buf)
  return buf.reshape(-1,width) if width>1 else buf
 f=me.polygons;mi=read(f,'material_index',dtype='i');norm=read(f,'normal',3)
 # 玻璃箱体的侧边和上下封口不承担窗光，避免发光腰线绕过转角
 ids=np.where(slots[mi]&(np.abs(norm[:,2])<.42)&(read(f,'loop_total',dtype='i')==4))[0]
 if not len(ids):return 0
 corners=read(f,'loop_start',dtype='i')[ids,None]+np.arange(4)
 loc=read(me.vertices,'co',3)[read(me.loops,'vertex_index',dtype='i')[corners]]
 centre=loc.mean(axis=1)+np.asarray(ob.location)
 dx=loc[:,:,1]*norm[ids,0,None]-loc[:,:,0]*norm[ids,1,None];dz=loc[:,:,2]
 width=np.ptp(dx,axis=1);height=np.ptp(dz,axis=1)
 ok=(width>.31)&(height>.29)&(centre[:,2]>.76)&(height<70)
 home=np.array(['民居' in m.name for m in me.materials])[mi[ids]]
 work=np.array(['烟灰玻璃' in m.name for m in me.materials])[mi[ids]]
 # 同一楼层的部分房间共享照明状态，分栋、分户随机种子均锁定
 def rand(v):
  return np.mod(np.sin(v)*45278.9841,1)
 x,y,z=centre.T
 seed=np.floor(x/8.4)*72.13+np.floor(y/8.4)*46.64+np.floor(z/2.85)*9.333
 unit=x*.653+y*.518+z*1.427
 r=rand(seed)*.52+rand(unit)*.48
 lit=r<np.where(home,.53,np.where(work,.59,.459))
 row=np.where(lit,np.where(work,13+np.floor(rand(seed+18)*3),
               np.where(home,7,1)+np.floor(rand(unit+9)*6)),16+np.floor(rand(unit-9)*8))
 col=np.floor(C*rand(unit*4.6+87))
 count=np.maximum(1,np.round(width/np.where(home,2.7,4.2)))
 floors=np.maximum(1,np.round(height/3.56))
 u=(dx-dx.min(axis=1,keepdims=True))/np.maximum(width[:,None],.05)
 v=(dz-dz.min(axis=1,keepdims=True))/np.maximum(height[:,None],.05)
 # 窗洞和灯光都跟随本体，拉动时间轴或移动相机时图案不会游走
 coords=np.zeros((len(me.loops),2),dtype='f');coords[:,1]=.5/R
 coords[corners[ok],0]=((col[:,None]+.006+u*(count[:,None]-.012))/C)[ok]
 coords[corners[ok],1]=((row[:,None]+.009+v*(floors[:,None]-.018))/R)[ok]
 active=me.uv_layers.active_index
 layer=me.uv_layers.new(name=UV,do_init=False)
 layer.uv.foreach_set('vector',coords.ravel())
 me.uv_layers.active_index=max(active,0)
 return ok.sum()
def apply(m,p,im):
 t=m.node_tree;l=t.links.new
 uv=node(t,'UVMap',-1559,-982);uv.uv_map=UV
 # 玻璃前景遮挡固定，室内透过窗框可见的范围随入射方向变化
 front=node(t,'TexImage',-788,-755,image=im);l(uv.outputs[0],front.inputs[0])
 front.label='固定的外窗、帘幕与蒙尘'
 geometry=node(t,'NewGeometry',-1863,-1311)
 cross=node(t,'VectorMath',-1647,-1311,operation='CROSS_PRODUCT')
 l(geometry.outputs['Incoming'],cross.inputs[0]);l(geometry.outputs['True Normal'],cross.inputs[1])
 sx=node(t,'SeparateXYZ',-1434,-1305);l(cross.outputs[0],sx.inputs[0])
 sy=node(t,'SeparateXYZ',-1434,-1543);l(geometry.outputs['Incoming'],sy.inputs[0])
 offset=node(t,'CombineXYZ',-1233,-1306);l(sx.outputs[2],offset.inputs[0]);l(sy.outputs[2],offset.inputs[1])
 shift=node(t,'VectorMath',-1033,-1304,operation='MULTIPLY');shift.inputs[1].default_value=(.086/C,-.084/R,0)
 l(offset.outputs[0],shift.inputs[0])
 sample=node(t,'VectorMath',-824,-1310,operation='ADD');l(uv.outputs[0],sample.inputs[0]);l(shift.outputs[0],sample.inputs[1])
 back=node(t,'TexImage',-616,-1276,image=im);back.label='内壁、桌椅和照明'
 l(sample.outputs[0],back.inputs[0])
 mask=node(t,'Math',-212,-859,operation='MULTIPLY')
 l(front.outputs[1],mask.inputs[0])
 strength='j*6.7' if '民居' in m.name else 'o*4.57' if '烟灰' in m.name else 'o*3.28'
 setval(mask.inputs[1],f'n*{strength}')
 l(mask.outputs[0],p.inputs['Emission Strength']);l(back.outputs[0],p.inputs['Emission Color'])
 tint=node(t,'MixRGB',47,-445,blend_type='MULTIPLY');tint.inputs[0].default_value=.36
 sock=p.inputs['Base Color']
 if sock.is_linked:l(sock.links[0].from_socket,tint.inputs[1])
 else:tint.inputs[1].default_value=sock.default_value
 l(front.outputs[1],tint.inputs[2])
 # 玻璃背后即使不开灯也可见日照下的帘布、隔墙和窗格
 daylight=node(t,'MixRGB',257,-471,blend_type='ADD')
 daylight.inputs[0].default_value=.162 if '民居' in m.name else .066
 l(tint.outputs[0],daylight.inputs[1]);l(back.outputs[0],daylight.inputs[2])
 l(daylight.outputs[0],sock)
def install():
 total=sum(assign(o) for o in bpy.data.objects if o.type=='MESH')
 im=rooms()
 for m in bpy.data.materials:
  if m.name=='门厅 · 乳白灯罩':
   p=next(a for a in m.node_tree.nodes if a.type=='BSDF_PRINCIPLED')
   p.inputs['Emission Color'].default_value=(1,.665,.391,1)
   setval(p.inputs['Emission Strength'],'n*j*15')
  if m.name=='采光 · 汽机间检修灯':
   p=next(a for a in m.node_tree.nodes if a.type=='BSDF_PRINCIPLED')
   p.inputs['Emission Color'].default_value=(.83,.935,1,1)
   setval(p.inputs['Emission Strength'],'n*o*18')
  if m.name.startswith(('背漆玻璃 · 民居','透射 · 汽机间玻璃')):
   from glazing import thin_pane
   thin_pane(m)
  if m.name.startswith('窗内 · '):
   from glazing import lamplight
   lamplight(m)
  if not glass(m):continue
  p=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
  apply(m,p,im)
 print('独立分间窗面',total,flush=True)
