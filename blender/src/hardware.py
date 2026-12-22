"""人行尺度的门窗五金。坐标为沿墙、离墙和离地距离，单位米。"""
from geo import mat,rod

def entry(tile,at,u,a,b,base,sign,index,factory):
 steel=mat('不锈钢 · 拉丝包边','a7a59c',.68,.34,.12,3)
 seal=mat('门轨 · 密封胶条','232421',0,.79,.16,5)
 paint=mat('耐候漆 · 控制柜','9b9d93',.33,.44,.19,2)
 def disk(x,y,z,r,d,c,n=12):
  rod(at(x,y,z),at(x,y+d,z),r,c,n)
 # 门槛止滑条、导槽螺栓、雨棚下部折边和承托件
 for i in range(3):
  tile(u,.415+i*.046,.211,a+.048,.018,.006,steel)
 for f in (-1,1):
  x=u+f*(a/2-.046)
  tile(x,.55,base+b+.093,.052,1.25,.049,steel)
  tile(x,.037,base+b-.019,.13,.08,.18,steel)
  if not factory:
   tile(x-f*.039,.014,base+b/2,.013,.015,b,seal)
   for j in range(6):
    z=base+.164+j*(b-.33)/5
    disk(x,.012,z,.016,.005,seal)
    disk(x,.017,z,.011,.009,steel,6)
 if not sign:return
 x=u+a/2+.265
 # 户外防雨按钮箱，三组带压圈的按钮和进线管
 tile(x,.046,1.19,.165,.098,.295,paint)
 tile(x,.097,1.19,.155,.009,.281,seal)
 tile(x,.107,1.19,.15,.014,.276,paint)
 tile(x,.067,1.35,.205,.157,.015,steel)
 tile(x,.143,1.34,.205,.012,.025,steel)
 for f in (-1,1):
  for g in (-1,1):disk(x+f*.063,.114,1.19+g*.124,.005,.004,steel,6)
 for i,c in enumerate(('238755','b71e11','292c31')):
  z=1.27-.08*i
  disk(x,.113,z,.028,.009,seal,20)
  disk(x,.122,z,.023,.005,steel,20)
  disk(x,.127,z,.019,.017,c,20)
 rod(at(x,.052,1.326),at(x,.052,base+b+.116),.014,steel,12)
 for z in (1.38,1.65,2.47,3.03):
  if z<base+b:tile(x,.037,z,.054,.077,.028,paint)
 # 推定设备编号，按正面方向排字，不占用系统字体
 direction=1 if at(1,1,0)[0]-at(0,0,0)[0]==1 and at(0,1,0)[1]<at(0,0,0)[1] else -1
 if at(0,1,0)[0]>at(0,0,0)[0]:direction=1
 tile(x,.052,2.1,.42,.033,.234,steel)
 tile(x,.07,2.1,.405,.008,.219,'204369')
 for f in (-1,1):
  for g in (-1,1):disk(x+.186*f,.074,2.1+g*.091,.006,.005,steel,8)
 for j,num in enumerate(f'{index%1000:03d}'):
  for k in ('012345','12','01643','01623','5612','05623','056234','012','0123456','012356')[int(num)]:
   dx,dz=[(0,2),(1,1),(1,-1),(0,-2),(-1,-1),(-1,1),(0,0)][int(k)]
   tile(x+direction*((j-1)*.103+dx*.031),.075,2.1+dz*.034,.012 if dx else .059,.003,.058 if dx else .012,'efefe1')

def skin(at,x,z,width,height,metal,vertical=False):
 # 辊压镀锌板的连续截面。两边收口，横向板条之间保留卷边和搭扣。
 from geo import mesh
 from math import sin,pi
 vs=[];fs=[]
 ticks=max(1,round((width if vertical else height)/(.146 if vertical else .101)))
 profile=[(0,0),(.12,.002),(.19,.006),(.25,.029),(.29,.033),(.49,.033),(.54,.029),(.59,.005),(.66,.002),(.9,0)] if vertical else [(0,0),(.025,.006),(.074,.011),(.13,.01),(.162,.006),(.23,.008),(.51,.011),(.79,.008),(.92,.005),(.967,.001)]
 for i in range(ticks+1):
  for t,r in (profile if i<ticks else [(0,0)]):
   a=(i+t)/ticks
   k=len(vs)
   for j in range(9):
    b=j/8
    sag=.0035*sin(pi*b)*sin(i*1.91)
    u,v=(a,b) if vertical else (b,a)
    vs.append(at(x+width*(u-.5),(.109 if vertical else -.103)+r+sag,z+height*v))
    if k and j:
     q=k+j
     f=(q-10,q-9,q,q-1)
     fs.append(f if not vertical else f[::-1])
 # 保持外法线
 p=at(0,0,0);q=at(1,0,0);v=at(0,1,0)
 if (q[1]-p[1])*(v[0]-p[0])-(q[0]-p[0])*(v[1]-p[1])<0:fs=[f[::-1] for f in fs]
 mesh(vs,fs,metal)

def pull(at,x):
 from math import pi,cos,sin
 metal=mat('不锈钢 · 拉手','92938d',.75,.32,.16,2.)
 def tube(u,v):rod(at(x,*u),at(x,*v),.017,metal,16)
 for f in (-1,1):
  z=1.43+f*.23
  rod(at(x,.105,z),at(x,.158,z),.052,metal,24)
  for t in (-1,1):rod(at(x+t*.034,.155,z),at(x+t*.034,.166,z),.007,'484540',6)
  arc=[(.158, z)]+[(.192+.056*sin(i*pi/20),z-f*.056*(1-cos(i*pi/20))) for i in range(11)]
  for a,b in zip(arc,arc[1:]):tube(a,b)
 tube((.248,1.256),(.248,1.604))

def luminaire(x,y,z,s,vert):
 from geo import cyl
 from math import pi,sin,cos
 body=mat('镀锌罩 · 防水灯','737979',.46,.34,.23,1.8)
 def pt(d,h):return (x if vert else x+d*s,y+d*s if vert else y,z+h)
 rod(pt(-.13,0),pt(-.072,0),.108,body,24)
 rod(pt(-.08,0),pt(.156,0),.031,body,16)
 for dz,r,h,r2,col in [(-.051,.117,.077,.064,body),(-.112,.197,.066,.095,body),(-.151,.202,.016,.203,body),(-.217,.092,.121,.12,'d7d5bc'),(-.296,.044,.038,.092,'bcbba9')]:
  cyl(pt(.156,dz),r,h,col,32,r2)
 a,b,c=pt(.156,0)
 for k in range(10):
  dx=cos(.2*pi*k);dy=sin(.2*pi*k)
  rod((a+dx*.149,b+dy*.149,z-.153),(a+dx*.072,b+dy*.072,z-.32),.005,body,8)
 cyl(pt(.156,-.32),.078,.013,body,24)
