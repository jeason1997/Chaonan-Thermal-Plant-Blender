"""可编辑的重复构件。局部 X 沿墙，负 Y 向街，Z 向上。"""
import bpy,geo
import numpy as np
from math import pi,sin,cos
from mathutils import Matrix
from geo import rod,box,cyl,mat,mesh
from collections import defaultdict
places=defaultdict(list)
def put(tag,p,yaw,size=(1,1,1)):
 places[tag].append((p,yaw,size))

def sample(tag):
 steel=mat('不锈钢 · 沿街扶手','a6a59d',.71,.34,.14,2)
 lime=mat('抹灰 · 窗楣','c7bfb1',rough=.86,weather=.26,scale=.8)
 ceramic=mat('混凝土 · 水磨石','978d80',rough=.77,weather=.24)
 iron=mat('耐候漆 · 老铁件','514e46',.44,.52,.27,2)
 dark='25272a'
 def B(x,y,z,w,d,h,c):box((x,-y,z),(w,d,h),c)
 def R(x,y,z,X,Y,Z,r,c,n=12):rod((x,-y,z),(X,-Y,Z),r,c,n)
 if tag.startswith('窗'):
  from joinery_cn import joinery
  from roomsets import sample as room
  from newhomes import security
  kind=int(tag[1])
  joinery(0 if kind==3 else kind,steel)
  if kind==3:security(B,R,steel)
  room(int(tag[-1]))
 elif tag.startswith('厂窗'):
  from joinery_cn import joinery
  joinery(int(tag[-1]),steel,industrial=True)
 elif tag=='外机':
  # 弧形回管、隔振座、冲孔护网和扇叶
  for f in (-1,1):
   x=f*.31
   B(x,.22,-.025,.045,.47,.044,iron)
   B(x,.23,.015,.076,.27,.047,dark)
   R(x,.035,-.31,x,.393,-.052,.019,iron)
  B(0,.244,.354,.92,.357,.613,lime)
  R(-.098,.42,.357,-.098,.444,.357,.262,dark,48)
  for i in range(5):
   a=i*pi*.4
   def p(t,r):return (-.098+r*cos(a+t),-.45,.357+r*sin(a+t))
   mesh([p(.0,.038),p(.06,.235),p(.67,.242),p(.37,.04)],[(0,1,2,3)],'656564')
  from joinery_cn import condenser_ring
  for k in range(1,10):condenser_ring(-.098,.464,.357,.028*k,.0038,steel)
  for i in range(4):
   a=i*pi*.25
   R(-.098+.26*cos(a),.469,.357+.26*sin(a),-.098-.26*cos(a),.469,.357-.26*sin(a),.004,steel,8)
  R(-.098,.445,.357,-.098,.475,.357,.056,steel,24)
  for j in range(13):B(.318,.426,.152+.026*j,.145,.014,.01,iron)
  for j in (0,1):
   for i in range(12):
    def bend(k):
     a=k*pi/24
     return (.445+(.19+j*.056)*sin(a),.215*cos(a),.205+j*.084+.12*sin(a))
    R(*bend(i),*bend(i+1),.021,'b8ac9a')
 elif tag=='阳台':
  B(0,.535,.006,3.72,1.17,.166,ceramic)
  B(0,1.106,.008,3.78,.105,.215,lime)
  for f in (-1,1):
   B(f*1.42,.23,-.16,.21,.53,.19,lime)
   R(f*1.77,.006,1.11,f*1.77,1.049,1.11,.035,steel)
   for j in range(7):R(f*1.77,.135*j,.07,f*1.77,.135*j,1.1,.013,iron)
  for i in range(25):
   x=(i-12)*.1475
   R(x,1.048,.074,x,1.048,1.105,.024 if i%6==0 else .012,steel)
  for z in (.18,.92,1.111):R(-1.804,1.048,z,1.804,1.048,z,.033 if z>1 else .016,steel)
 elif tag=='表箱':
  shell=mat('耐候漆 · 计量柜','979d97',.23,.55,.25,2)
  from corners import chamfer
  def case(x,y,z,w,d,h,m):
   chamfer((x,-y,z),(w,d,h),m,min(.003,.22*min(w,d,h)),0,mesh)
  porcelain=mat('电表 · 老化树脂','bbbcad',rough=.51,weather=.18,scale=11.)
  bezel=mat('电表 · 挡圈','393b38',.23,.48,.19,5.7)
  case(0,.083,1.688,.323,.173,.467,shell)
  case(0,.169,1.688,.309,.013,.448,bezel)
  case(0,.181,1.688,.302,.02,.438,shell)
  case(0,.198,1.737,.229,.026,.281,bezel)
  case(0,.211,1.737,.205,.014,.256,porcelain)
  case(0,.219,1.786,.151,.005,.049,'4b574a')
  for k in range(6):
   x=(k-2.5)*.021
   # 液晶段码只用于表现显示器尺度，不记录真实户号。
   for u in (-1,1):
    for z in (1.778,1.793):
     if (k+round(z*1000)+u)%5: B(x+u*.006,.223,z,.0018,.002,.012,'262d24')
   for z in (1.77,1.785,1.801):B(x,.223,z,.011,.002,.0016,'262d24')
  case(0,.221,1.661,.19,.009,.059,shell)
  for f in (-1,1):
   R(f*.076,.216,1.728,f*.076,.225,1.728,.008,iron,12)
   R(f*.118,.044,1.934,f*.118,.044,3.115,.013,'d4d3cd',16)
   for z in (2.097,2.747):
    case(f*.118,.031,z,.051,.065,.019,steel)
    R(f*.118,.06,z,f*.118,.068,z,.006,iron,8)
   R(f*.118,.044,3.115,f*.118,.003,3.164,.015,'d4d3cd')
   R(f*.103,.103,1.453,f*.103,.103,1.34,.014,bezel,16)
   R(f*.103,.103,1.34,f*.103,.012,1.292,.014,bezel,16)
  for z in (1.577,1.814):R(-.157,.191,z-.033,-.157,.191,z+.033,.011,steel,16)
  R(.132,.186,1.715,.132,.207,1.715,.011,steel,16)
  for j in range(4):case(0,.19,1.501+j*.022,.23,.021,.009,iron)
  case(0,.106,1.943,.388,.267,.026,steel)
  case(0,.237,1.929,.39,.012,.023,steel)
 elif tag=='草甸':
  from random import Random
  rng=Random(78)
  for i in range(89):
   a=rng.random()*pi*2;r=rng.random()**.62
   x,y=r*cos(a),r*sin(a)
   for j in range(7):
    angle=j*2.4+a
    d=rng.uniform(.052,.181)
    h=rng.uniform(.11,.39)*(1.19-.55*r)
    w=rng.uniform(.005,.019)
    vs=[]
    for k in range(5):
     t=k*.25
     xx=x+d*t*t*cos(angle);yy=y+d*t*t*sin(angle)
     for f in (-1,1):
      vs.append((xx+f*w*(1-t*.96)*sin(angle),yy-f*w*(1-t*.96)*cos(angle),h*(t-.24*t**4)-.009))
    mesh(vs,[(k,k+1,k+3,k+2) for k in range(0,8,2)],rng.choice(['625d30','59602d','495024','858047','6a7027','86803b']),True)
 elif tag.startswith('楼门'):
  from newhomes import lobby
  B(0,.33,.055,2.38,.81,.162,ceramic)
  B(0,.114,.218,2.17,.578,.16,lime)
  lobby(B,R,int(tag[-1]),steel,iron)
 elif tag.startswith('入户'):
  from courtyard import entrance
  B(0,.33,.055,2.38,.81,.22,ceramic)
  B(0,.114,.236,2.17,.578,.16,lime)
  entrance(B,R,iron,ceramic,lime,steel,int(tag[-1]) if tag[-1].isdigit() else 0)
 elif tag=='水塔':
  for i in range(4):
   a=i*pi/2
   cyl((.74*cos(a),.74*sin(a),.225),.046,.45,iron,12)
  cyl((0,0,1.164),1.05,1.64,steel,56)
  cyl((0,0,2.084),1.05,.2,steel,56,.35)
  cyl((0,0,2.21),.38,.077,iron,36)
  from joinery_cn import condenser_ring
  for j in range(7):condenser_ring(0,0,.389+j*.258,1.05,.032,steel,vertical=False)
  R(0,0,.423,1.22,0,.423,.044,steel)
  R(1.22,0,.423,1.22,0,-.03,.044,steel)
 elif tag=='雨管':
  from drainwork import downpipe
  downpipe()
 elif tag=='盆栽':
  from porchplant import planter
  planter()
 elif tag=='棚檐':
  for f in (-1,1):
   R(f*1.29,.006,-.669,f*1.29,.933,-.166,.026,iron)
   R(f*1.29,.006,0,f*1.29,1.022,-.161,.036,iron)
  # 横向波形屋面和下弯的滴水唇
  v=[];faces=[]
  for j in range(145):
   x=(j-72)*.021;z=.025*cos(j*pi/4)
   v.extend([(x,0,z),(x,-1.07,z-.16),(x,-1.085,z-.225)])
   i=j*3
   if i:faces.extend([(i-3,i-2,i+1,i),(i-2,i-1,i+2,i+1)])
  mesh(v,faces,mat('镀锌板 · 民居遮雨棚','69828a',.31,.46,.36,1.7))

def install():
 geo.flush()
 samples=geo.collection('街巷 · 构件原型')
 streets=geo.collection('街巷 · 门窗阳台与外机')
 for j,(tag,pts) in enumerate(places.items()):
    geo.active=samples;geo.label=label='细部 · '+tag
    sample(tag)
    prototype=geo.flush()
    prototype.data.transform(Matrix.Translation(prototype.location.copy()))
    prototype.location=(0,0,-150-j)
    me=bpy.data.meshes.new(label+' · 落点')
    me.from_pydata([p for p,yaw,size in pts],[],[])
    scales=[v for p,yaw,size in pts for v in size]
    rotations=[v for p,yaw,size in pts for v in (0,0,yaw)]
    for key,data in [('开间尺寸',scales),('朝向',rotations)]:
        attr=me.attributes.new(key,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.asarray(data,dtype='f'))
    if tag.startswith('窗'):
        # 由房间落点固定住户作息，窗帘、灯罩和家具共享同一个开灯强度。
        def usage(pt):
            x,y,z=pt
            seed=sin(int(x//8.4)*72.13+int(y//8.4)*46.64+int(z//2.85)*9.333)*45278.9841%1
            unit=sin(x*.653+y*.518+z*1.427)*45278.9841%1
            return (.31+.84*unit) if seed*.52+unit*.48<.545 else 0.
        attr=me.attributes.new('住户灯光','FLOAT','POINT')
        attr.data.foreach_set('value',np.asarray([usage(p) for p,_,_ in pts],dtype='f'))
    ob=bpy.data.objects.new(label+' · 立面',me)
    streets.objects.link(ob)
    t=bpy.data.node_groups.new(label+' · 按开间实例化','GeometryNodeTree')
    t.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    t.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def gn(k,x,y):
        n=t.nodes.new(k);n.location=(x,y);return n
    a=gn('NodeGroupInput',-510,250);z=gn('NodeGroupOutput',390,160)
    ins=gn('GeometryNodeInstanceOnPoints',100,180)
    info=gn('GeometryNodeObjectInfo',-460,0)
    info.inputs['Object'].default_value=prototype
    link=t.links.new
    link(a.outputs[0],ins.inputs[0])
    link(info.outputs['Geometry'],ins.inputs['Instance'])
    link(ins.outputs[0],z.inputs[0])
    for idx,(key,socket) in enumerate((('开间尺寸','Scale'),('朝向','Rotation'))):
        h=gn('GeometryNodeInputNamedAttribute',-240,-210-idx*158)
        h.data_type='FLOAT_VECTOR'
        h.inputs['Name'].default_value=key
        link(h.outputs['Attribute'],ins.inputs[socket])
    ob.modifiers.new('沿街构件','NODES').node_group=t
    print(tag,len(pts),flush=True)
