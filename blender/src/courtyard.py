"""潮汕沿海院落的近景构件。门窗、檐口和院内水槽细部均按米制作。"""
from math import sin,cos,pi
from random import Random
from geo import mesh,mat,node,box,cyl,rod,color
from functools import lru_cache

@lru_cache(None)
def timber(tone):
 m=mat('旧木漆 · '+tone,tone,rough=.48,weather=.27,scale=3)
 t=m.node_tree;l=t.links.new
 p=next(a for a in t.nodes if a.type=='BSDF_PRINCIPLED')
 uv=node(t,'TexCoord',-1800,-682)
 v=node(t,'VectorMath',-1493,-685,operation='MULTIPLY')
 l(uv.outputs['Object'],v.inputs[0]);v.inputs[1].default_value=(103,53,2.16)
 grain=node(t,'TexNoise',-1210,-680)
 grain.inputs['Scale'].default_value=1;grain.inputs['Detail'].default_value=4.5
 grain.inputs['Distortion'].default_value=.69;l(v.outputs[0],grain.inputs[0])
 ramp=node(t,'ValToRGB',-970,-624);l(grain.outputs[0],ramp.inputs[0])
 for s,k,c in zip(ramp.color_ramp.elements,[.26,.76],['573727',tone]):
  s.position=k;s.color=color(c)
 # 低反差长木纹上另有细密导管，漆面反射随板材变化。
 fine=node(t,'TexNoise',-960,-978)
 fine.inputs['Scale'].default_value=5.1;fine.inputs['Detail'].default_value=2.3
 l(v.outputs[0],fine.inputs[0])
 stain=node(t,'MixRGB',-624,-421,blend_type='MULTIPLY')
 stain.inputs[0].default_value=.32
 l(ramp.outputs[0],stain.inputs[1]);l(fine.outputs[0],stain.inputs[2])
 l(stain.outputs[0],p.inputs['Base Color'])
 p.inputs['Coat Weight'].default_value=.22
 p.inputs['Coat Roughness'].default_value=.305
 b=node(t,'Bump',-415,-788)
 l(fine.outputs[0],b.inputs['Height'])
 b.inputs['Distance'].default_value=.00031;b.inputs['Strength'].default_value=.27
 l(b.outputs[0],p.inputs['Normal'])
 return m

def entrance(B,R,iron,stone,lime,steel,variant):
 # 逐圈收分的门芯，立梃、抹头、线脚、框槽均有独立截面
 wood=timber(('925b3b','755541','9c6240')[variant])
 dark=timber('754330')
 brass=mat('旧门环 · 铜','aa7944',.77,.39,.19,7)
 def ring(x,z,w,h,profile,m):
  vs=[];ff=[]
  for inset,y in profile:
   i=len(vs)
   vs.extend((x+u*(w/2-inset),-y,z+v*(h/2-inset)) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1)))
   if i:
    for j in range(4):ff.append((i-4+j,i-4+(j+1)%4,i+(j+1)%4,i+j))
  mesh(vs,ff,m)
 def disc(x,z,y,r,c,d=.013):R(x,y,z,x,y+d,z,r,c,32)
 B(0,.125,1.424,1.81,.095,2.32,'211d19')
 for f in (-1,1):
  x=f*.415
  B(x,.191,1.34,.814,.068,2.08,dark)
  for k in range(6):
   B(x+(k-2.5)*.13,.226,1.34,.129,.014,2.025,wood)
  for z,h in ((.613,.527),(1.131,.372),(1.924,.758)):
   ring(x,z,.717,h,[(0,.23),(.009,.243),(.023,.245),(.027,.24),(.035,.24),(.041,.247),(.047,.245),(.055,.235),(.077,.258),(.088,.261)],dark)
   B(x,.246,z,.542,.028,h-.175,wood)
   for dx in (-1,1):
    for dz in (-1,1):disc(x+dx*.31,z+dz*(h/2-.05),.246,.009,brass,.008)
  for z in (.945,1.412,2.348):
   B(x,.244,z,.772,.025,.062,dark)
  B(f*.874,.194,1.362,.076,.13,2.27,wood)
  B(f*.943,.154,1.406,.12,.232,2.63,stone)
  B(f*.95,.165,.305,.247,.352,.53,stone)
  for j in range(3):
   z=.55+j*.79
   B(f*.77,.249,z,.133,.018,.057,iron)
   R(f*.829,.271,z-.066,f*.829,.271,z+.066,.019,steel)
   disc(f*.74,z,.258,.011,brass)
  # 门环与莲瓣座
  x=f*.148
  disc(x,1.422,.249,.092,iron)
  for j in range(10):
   a=j*pi*.2
   disc(x+.072*cos(a),1.422+.072*sin(a),.26,.019,brass)
  disc(x,1.422,.268,.047,brass,.039)
  for j in range(36):
   def q(i):return (x+.074*sin(i*pi/18),.319-.009*cos(i*pi/18),1.35+.074*cos(i*pi/18))
   R(*q(j),*q(j+1),.009,brass)
  disc(x,1.211,.238,.025,brass)
  disc(x,1.211,.25,.008,iron)
  for j in range(3):
   B(f*.969,.183,2.519+.065*j,.198+.072*j,.246+.041*j,.063,stone)
 B(0,.232,1.348,.034,.05,2.044,dark)
 B(0,.153,2.466,1.708,.114,.192,'292420')
 for j in range(9):
  x=(j-4)*.18
  for f in (-1,1):
   R(x-.09,.229,2.472,x,.229,2.472+f*.081,.011,wood)
   R(x,.229,2.472+f*.081,x+.09,.229,2.472,.011,wood)
 for k in range(3):
  B(0,.242,2.581+k*.056,2.202+k*.107,.548+.164*k,.061,stone if k%2==0 else lime)
 # 铺瓦挑檐与两端收边
 for f in (-1,1):
  B(f*1.146,.479,2.696,.098,1.07,.107,stone)
  for i in range(6):
   B(f*.894,.123+i*.06,2.287+i*.05,.144,.285+i*.08,.057,wood)
 B(0,.48,2.76,2.48,1.065,.071,dark)
 roof(0,-.014,2.946,2.56,1.12,-1,.15,variant,True)
 for j in range(11):
  B((j-5)*.228,.61,2.712,.065,.911,.095,dark)
 B(0,1.035,2.711,2.49,.081,.134,wood)

def roof(x,y,z,w,d,sign,fall,tone,short=False):
 # 顺坡搭接的小青瓦、红瓦与筒瓦。底瓦内凹，盖瓦外凸，瓦口带厚度
 rng=Random(round(x*716+y*154+w*3))
 pal=[('7d4432','98523c','864133','713624','915039'),('494847','504e49','635c57','655d55','54504d'),('805343','82513e','965a42','975944','845142')][tone]
 n=max(4,round(w/.209));step=w/n;rows=max(3,round(d/.305))
 for cap in [False,True]:
  for i in range(n+int(cap)):
   dx=x-w/2+step*(i+(.0 if cap else .5))
   radius=.047 if cap else .5*step
   for j in range(rows):
    base=z-j/rows*fall+(.036 if cap else 0)+rng.uniform(-.003,.003)
    vs=[];ff=[]
    for m in range(3):
     dist=d/rows+.022 if m else 0
     for k in range(11):
      a=k*pi/10
      vs.append((dx-radius*cos(a),y+sign*(j*d/rows+dist),base-dist*fall/d+(.049 if cap else -.035)*sin(a)-(.019 if m==2 else 0)))
      if k and m:
       v=len(vs)-1
       ff.append((v-12,v-11,v,v-1)[::sign])
    matid=rng.choice(pal)
    mesh(vs,ff,mat('瓦陶 · '+matid,matid,rough=.79,weather=.28,scale=5))
    if cap and j==rows-1:
     u=y+sign*(d+.022)
     rod((dx,u,base-dist*fall/d),(dx,u+sign*.025,base-dist*fall/d),.049,mat('瓦陶 · '+pal[0],pal[0],rough=.79,weather=.28,scale=5),20)
     rod((dx,u+sign*.025,base-dist*fall/d),(dx,u+sign*.033,base-dist*fall/d),.029,pal[3],20)

def yard(x,y):
 # 窗间电表进户线、屋面雨落管和墙根浅沟
 from streets import put
 from mathutils import Vector
 stone=mat('混凝土 · 池沿灰浆','867964',rough=.89,weather=.37,scale=1.58)
 metal=mat('耐候漆 · 表箱','84928e',.29,.54,.27,2)
 wire='3d3b36'
 def line(points,r,c):
  for p,q in zip(points,points[1:]):rod((x+p[0],y+p[1],p[2]),(x+q[0],y+q[1],q[2]),r,c,16)
 for dx in (-6.421,2.592):
  line([(dx,-4.44,4.01),(dx,-4.44,3.832),(dx,-4.14,3.53),(dx,-4.14,.265),(dx,-4.29,.107)],.056,'a09077')
  for z in (.39,1.434,2.815,3.429):
   cyl((x+dx,y-4.14,z),.071,.057,metal,24)
   box((x+dx,y-4.061,z),(.051,.143,.043),metal)
  box((x+dx,y-4.45,.022),(.41,.45,.019),'322e23')
  for i in range(8):box((x+dx,y-4.641+i*.054,.041),(.39,.021,.019),metal)
 # 压墙石条，墙裙分块，间隙处水泥勾缝
 for j in range(24):
  xx=(j-11.5)*.862
  # 入口按实际门套留空，边砖就地切断，压顶不伸到门扇前面。
  outer=abs(xx)+.427
  start=max(1.51,abs(xx)-.427)
  if outer-start<.03:continue
  mid=x+(.5 if xx>0 else -.5)*(outer+start)
  box((mid,y-4.069,.27),(outer-start,.039,.466),stone)
  box((mid,y-4.063,.53),(outer-start+.002,.089,.042),'a09077')
 for dy in (-.04,-.08):
  line([(-8+i*.5,-4.336+dy,3.671-.273*abs(sin(i*pi/13))+dy) for i in range(24)],.009,wire)
  for dx in (-8,-1.5,3.5):line([(dx,-4,3.582),(dx,-4.476,3.582)],.015,metal)
 line([(-1.714,-4.089,1.798),(-1.714,-4.089,3.276),(-1.493,-4.089,3.55),(-1.493,-4.376,3.55)],.019,metal)
 box((x-1.714,y-4.114,1.636),(.328,.184,.49),metal)
 box((x-1.714,y-4.21,1.693),(.197,.027,.161),'373636')
 for j in range(5):box((x-1.714,y-4.216,1.442+.02*j),(.205,.027,.012),'575b57')
 # 沿窗台摆放不同高度的绿植，不挡门口通道
 for dx,dy,size in [(-2.234,-4.498,.71),(-2.715,-4.572,.9),(-3.219,-4.409,.53),(2.027,-4.552,.63),(-6.062,-4.548,.84)]:
  put('盆栽',(x+dx,y+dy,.019),x+dx,(size,size,size*1.12))
 # 檐下日光灯、接线盒与玻璃灯管
 for f in [-1,1]:
  box((x+f*.508,y-4.508,3.775),(.039,.046,.474),metal)
  box((x+f*.508,y-4.508,3.477),(.045,.063,.073),metal)
 box((x,y-4.508,3.535),(1.14,.103,.074),metal)
 line([(-.532,-4.508,3.474),(.532,-4.508,3.474)],.024,'cec9b3')
 # 水槽的旧砖包边与低位龙头
 for j in range(3):
  xx=-8+3*j
  for k in range(11):
   box((x+xx+(k-5)*.231,y-9.737,1.354),(.225,.171,.044),stone)
  # 铸造水嘴、活接、填料压盖、波瓣手轮与外螺纹
  alloy=mat('水嘴 · 铬层','a4a295',.86,.247,.26,17)
  enamel=mat('耐候漆 · 红手轮','9b3526',.43,.39,.31,6)
  u=x+xx-1;v=y-8.502
  def tube(y0,y1,r,c,n=36):rod((u,v+y0,1.59),(u,v+y1,1.59),r,c,n)
  tube(.08,.113,.031,alloy,6);tube(.03,.076,.025,alloy)
  for k in range(8):tube(.031+k*.005,.033+k*.005,.027,alloy)
  for k,(z,r,h,n) in enumerate([(1.592,.04,.051,32),(1.624,.034,.022,6),(1.642,.026,.019,32),(1.658,.02,.017,6),(1.681,.009,.047,24),(1.708,.019,.026,24),(1.726,.009,.01,6)]):
   cyl((u,v,z),r,h,enamel if k==5 else alloy,n)
  for k in range(5):
   a=k*pi*.4
   rod((u,v,1.706),(u+.062*cos(a),v+.062*sin(a),1.715),.007,enamel,14)
  def grip(k):
   a=k*pi/48;r=.062+.005*sin(5*a)
   return (u+r*cos(a),v+r*sin(a),1.715)
  for k in range(96):rod(grip(k),grip(k+1),.008,enamel,12)
  def arc(k):return (u,v-.03-.069*sin(k*pi/44),1.521+.069*cos(k*pi/44))
  tube(-.031,.026,.023,alloy)
  verts=[];faces=[]
  for k in range(23):
   a=k*pi/44
   X,Y,Z=arc(k)
   for i in range(32):
    ang=i*pi/16
    verts.append((X+.022*cos(ang),Y+.022*sin(a)*sin(ang),Z-.022*cos(a)*sin(ang)))
    if k:
     m=k*32+i;q=k*32+(i+1)%32
     faces.append((m-32,m,q,q-32))
  mesh(verts,faces,alloy,True)
  cyl((u,v-.099,1.513),.026,.023,alloy,32)
  for k in range(6):cyl((u,v-.099,1.506-k*.005),.022,.005,alloy,32,.019)
  cyl((u,v-.099,1.475),.016,.003,'26271f',32)

@lru_cache(None)
def basin_wall(j):
 # 水位以下与阴湿处缓慢变色，避免硬边贴片
 m=mat('混凝土 · 水槽'+str(j),'aa9e8c',rough=.91,weather=.47,scale=1.24)
 t=m.node_tree;l=t.links.new
 p=next(a for a in t.nodes if a.type=='BSDF_PRINCIPLED')
 world=node(t,'NewGeometry',-1700,-1000)
 split=node(t,'SeparateXYZ',-1410,-980);l(world.outputs[0],split.inputs[0])
 n=node(t,'TexNoise',-1420,-1350);l(world.outputs[0],n.inputs[0])
 n.inputs['Scale'].default_value=15;n.inputs['Detail'].default_value=6
 mul=node(t,'Math',-1150,-1010,operation='MULTIPLY_ADD')
 l(n.outputs[0],mul.inputs[0]);mul.inputs[1].default_value=-.176;l(split.outputs[2],mul.inputs[2])
 ramp=node(t,'MapRange',-941,-1060)
 l(mul.outputs[0],ramp.inputs[0]);ramp.inputs[1].default_value=.348+.19*j;ramp.inputs[2].default_value=.514+.19*j
 mix=node(t,'MixRGB',-415,-937,blend_type='MULTIPLY')
 l(ramp.outputs[0],mix.inputs[0]);mix.inputs[1].default_value=color('555837')
 base=p.inputs['Base Color']
 if base.is_linked:l(base.links[0].from_socket,mix.inputs[2])
 else:mix.inputs[2].default_value=base.default_value
 mix.blend_type='MIX'
 l(mix.outputs[0],base)
 return m
