"""利用多个方位观察到的山脊轮廓估计四层地貌。
单目无法确定山体距离。选定一层的假定半径，按视线反求对应高度。
"""
from pathlib import Path
from math import sin,cos,sqrt,atan2,pi
import json
import numpy as np
cams=json.loads(Path(__file__).with_name('flight.json').read_text())
# 同一原片的多个角度。像素坐标以左上为原点，背光较强的低起伏区采用软约束
marks={
 0:[(0,144),(240,142),(435,158),(615,152),(724,166),(856,186),(1035,204),(1460,209)],
 9:[(122,214),(340,192),(560,173),(804,162),(1025,157),(1218,169),(1322,154),(1486,181),(1791,198)],
 17:[(820,228),(1090,212),(1273,188),(1459,179),(1635,163),(1887,152)],
 58:[(0,199),(180,216),(393,222),(654,205),(755,215),(1120,232)],
 69:[(0,232),(544,235),(1216,232),(1385,215),(1600,239)]}
radius=3940.
def sight(index,xy,d):
 cam=cams[index]
 origin=np.array(cam['pose'][:3])
 f=cam['pose'][-1]*1920/1152
 v=np.r_[(np.array(xy)-[960,540])/f,1]@np.array(cam['basis'])
 v/=np.linalg.norm(v[:2])
 a=origin[:2]@v[:2]
 offset=-a+sqrt(a*a+d*d-origin[:2]@origin[:2])
 x,y,h=origin+v*offset
 return atan2(y,x)%(pi*2),h
samples=np.asarray([sight(index,pt,radius) for index,pts in marks.items() for pt in pts])
def skyline(t):
 # 邻域聚合避免拼接不同镜头时形成突变
 dist=t[:,None]-samples[None,:,0]
 weight=np.exp(-.5*(dist/.047)**2)
 out=(weight@samples[:,1])/np.maximum(1.e-24,weight.sum(axis=1))
 # 跨越长段未标注的方位时，避免两个孤立点导致山脊在中间骤然折断。
 angles=np.sort(samples[:,0])
 for lo,hi in zip(angles,angles[1:]):
  if hi-lo<.34:continue
  inside=(t>lo)&(t<hi)
  start,end=np.interp([lo,hi],t,out)
  u=(t[inside]-lo)/(hi-lo)
  blend=np.clip(np.minimum(u,1-u)*4,0,1)
  interp=start+(end-start)*u*u*(3-2*u)
  out[inside]+=(interp-out[inside])*blend*blend*(3-2*blend)
 return out
def ranges():
 t=1.38+.00274*np.arange(1301)
 direction=np.column_stack((np.cos(t),np.sin(t)))
 ramp=np.minimum(1,np.minimum((t-t[0])/.103,(t[-1]-t)/.078))
 profile=skyline(t)
 rng=np.random.default_rng(60775)
 for i in range(4):
  # 近山缓缓上升，远端主脊通过量取的天际线，背面留一层低对比余脉
  d=(2440,3090,3940,4510)[i]+np.sin(t*10.5+3*i)*109
  # 开场 400–970 像素的水面反投影落在约 3 至 4 公里。
  # 局部后撤山脚留出塘群，在原来的仰角上重算山脊高度。
  flat=np.clip(np.minimum((t-3.47)/.2,(4.37-t)/.2),0,1)
  d+=((5000,5320,5710,6170)[i]-d)*flat*flat*(3-2*flat)
  upper=121+(profile-121)*d/radius
  relief=(np.sin(16*t+i*2.7)*10+np.cos(41*t+3*i)*7)*[1.15,.86,.215,.54][i]
  relief+=np.sin(t*76+i)*3+np.cos(142*t+i)*1.9+np.sin(214*t-i)+rng.uniform(-1.55,1.55,len(t))
  step=(83,43,0,14)[i]
  height=np.maximum(0,upper+relief-step-19*(np.sin(t*9.3+1.6*i)+.12* np.cos(t*32.7))*(i<2))*ramp
  h=np.maximum(height+3*ramp,0)
  arr=[]
  for k in range(9):
   f=k/8
   # 沟谷随坡度起伏，压低山脚
   a=d*(.84+.16*f)
   z=h*f**1.46+(8*np.sin(78*t+5*f)+6*np.sin(182*t+f*2))*sin(pi*f)-4
   arr.append(np.column_stack((a[:,None]*direction,z)))
  yield np.stack(arr,axis=1)
def terrain(geo):
 faces=[(n-10,n-9,n,n-1) for j in range(1,1301) for n in range(9*j+1,9*j+9)]
 for patch in ranges():
  geo.mesh(patch.reshape(-1,3).tolist(),faces,geo.mat('山林 · 远岫','485047',weather=.31,scale=.035),smooth=True)
def check():
 import csv
 rows=[]
 ridge=[patch[:,-1,:] for patch in ranges()]
 for i,pts in marks.items():
  cam=cams[i];origin=np.asarray(cam['pose'][:3]);f=cam['pose'][-1]*1920/1152
  lines=[]
  for patch in ridge:
   v=(patch-origin)@np.asarray(cam['basis']).T
   v=v[v[:,2]>400]
   screen=v[:,:2]/v[:,2:]*f+[960,540]
   screen=screen[np.argsort(screen[:,0])]
   lines.append(np.interp([p[0] for p in pts],screen[:,0],screen[:,1],left=np.nan,right=np.nan))
  for pt,y in zip(pts,np.ma.masked_invalid(lines).min(axis=0).filled(np.nan)):
   if np.isfinite(y):rows.append([i,*pt,round(float(y),2),round(float(y-pt[1]),2)])
 root=Path(__file__).resolve().parents[1]
 with (root/'logs/ridge.csv').open('w',newline='') as f:
  c=csv.writer(f);c.writerow(['view','pixel_x','reference_y','terrain_y','delta_vertical_px']);c.writerows(rows)
 print('可投影轮廓点',len(rows),'垂直残差中值',np.median(np.abs(np.asarray(rows)[:,-1])))
if __name__=='__main__':check()
