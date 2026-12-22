"""从航拍截取已量取的平面片，透视校正后求局部颜色与粗糙度变化。
只保留板面、混凝土和地表的纹理，主体和配件均为独立几何。
重建时直接读取烘好的数组。需重新计算时运行此脚本。
"""
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from PIL import Image, ImageDraw
from pathlib import Path
root=Path(__file__).resolve().parents[1]
samples=root.parent/'reference'/'samples'
rng=np.random.default_rng(9889)
raw=np.asarray(Image.open(samples/'CN_82.jpg').convert('RGB'),dtype='f')
def plane(pts,w,h,exclude=()):
 eq=[];values=[]
 for (x,y),(u,v) in zip(pts,[(0,0),(w-1,0),(w-1,h-1),(0,h-1)]):
  eq.extend([[u,v,1,0,0,0,-x*u,-x*v],[0,0,0,u,v,1,-y*u,-y*v]])
  values.extend([x,y])
 a,b,c,d,e,f,g,k=np.linalg.solve(eq,values)
 v,u=np.mgrid[0:h,0:w]
 s=g*u+k*v+1
 px,py=(a*u+b*v+c)/s,(d*u+e*v+f)/s
 tex=np.stack([map_coordinates(raw[:,:,i],(py,px),order=1) for i in range(3)],axis=2)
 if exclude:
  v=np.zeros((h,w),bool)
  for x,y,a,b in exclude:v|=(((px-x)/a)**2+((py-y)/b)**2<1)
  # 屋面配件的影像从邻板补齐，不重复烘进钢板
  for j,row in enumerate(v):
   ok=np.flatnonzero(row==0)
   if len(ok)>1:
    for c in range(3):
     tex[j,:,c]=np.interp(np.arange(w),ok,tex[j,ok,c])
 return tex
def normalize(t,bias):
 scale=np.percentile(t,50,axis=(0,1))
 rgb=t/scale
 # 保留颜色斑块，不把阳光下的绝对亮度带入材质
 return np.clip(1+(rgb-1)*bias,.42,1.65)
def sample_roofs():
 deck={}
 for name,points,w,h,holes in [
 ('lab',[(1117,189),(1554,220),(1567,302),(1108,263)],768,196,[]),
 ('pump',[(1105,309),(1265,320),(1259,382),(1094,370)],384,224,[(1138,347,16,11)]),
 ('unit',[(850,704),(954,719),(898,1018),(777,1000)],320,752,[(930,841,12,58),(812,820,12,25),(915,940,18,68)]),
 ('hall',[(1215,31),(1641,56),(1655,153),(1206,118)],912,232,[(1480,101,195,24)]),
 ('yard',[(394,216),(707,242),(682,306),(372,282)],600,160,[(572,220,109,23),(438,277,40,30),(615,288,46,28)])]:
  t=plane(points,w,h,holes)
  residual=normalize(t,.9 if name!='unit' else 1.17)
  # 石英露骨料细小起伏由扫描材质另行叠加
  deck[name]=np.uint8(np.clip(144*residual,0,255))
 # 彩钢板每条斜面按半跨宽度展开，去掉出风口和被遮挡区
 samples=[
 (2,89,44,[(254,371),(362,375),(166,678),(50,665)],[(278,431,26,17)]),
 (3,89,33,[(402,384),(521,401),(282,855),(119,841)],[]),
 (4,69,27,[(455,548),(525,562),(327,1014),(185,998)],[(453,657,26,20),(373,811,25,18),(275,998,33,24)]),
 (5,69,26,[(586,569),(689,582),(521,1018),(380,1002)],[])]
 for i,top,base,pts,ex in samples:
  tex=plane(pts,260,1024,ex)
  if i%2==0:tex=tex[:,::-1]
  corrected=np.maximum(tex-9,0)
  strength=np.clip((tex[:,:,2]-tex[:,:,0]-9)/74,0,1)
  # 金属露底区域更偏青，煤尘呈中性暖灰
  corrected=corrected*.83+strength[:,:,None]*np.array([0,13,23])+(1-strength[:,:,None])*np.array([8,3,1])
  deck['s'+str(i)]=np.uint8(np.clip(corrected[::-1],0,255))
  deck['extent'+str(i)]=[base,top]
 return deck
def surveys():
 # 世界坐标 (-180,-150) 至 (200,230)，采样地坪冷缝、轮迹和靠路缘积灰
 size=4096;ratio=size/380
 paper=Image.new('F',(size,size),141)
 draw=ImageDraw.Draw(paper)
 def point(x,y):return round((x+180)*ratio),round((y+150)*ratio)
 def line(pts,m,w):
  draw.line([point(*p) for p in pts],fill=float(m),width=max(1,round(w*ratio)))
 def patch(x,y,w,h,m):
  draw.rectangle([point(x-w*.5,y-h*.5),point(x+w*.5,y+h*.5)],fill=float(m))
 for x,y,w,h in [(-27.8,154,13.5,87),(45,105,128,12),(-95,105,137,11),(100,-86,107,12),(-37.3,-11,11.7,138),(64,134,9,48),(-71,121,35,10),(39,154,111,8),(17,93,107,7),(2,2,57,141),(118,116,10,73),(91,-18,63,123),(-146,0,8,179),(-26,-42,21,84),(147,0,15,236)]:
  pitch=4.52
  for u in np.arange(x-w*.5,x+w*.5-.5,pitch):
   for v in np.arange(y-h*.5,y+h*.5-.6,5.54):
    l=min(pitch,x+w/2-u);d=min(y+h/2-v,5.54)
    patch(u+l*.5,v+d*.5,l,d,rng.uniform(129,148))
    if rng.random()<.21:
     line([(u,v),(u+d*.15,v+.54),(u+l*.33,v+.71),(u+l*.31,v+1.31)],rng.uniform(69,112),.04)
    if rng.random()<.34:line([(u,v),(u+l,v)],rng.uniform(79,119),.065)
 def trace(points):
  for delta in [-.89,.89]:
   cur=[(u+delta,v) for u,v in points]
   line(cur,117,.35)
   for d in [-.09,.102]:line([(u+d,v) for u,v in cur],125,.054)
 for side in (-1,1):
  center=[]
  for y in np.arange(-77,98,.5):
   t=np.clip((y-53)/31,0,1);u=-36.8+min(0,y)*1.2/81+11.5*t*t*(3-2*t)+side*2.21+.21*np.sin(.13*y+.42*side)
   center.append((u,y))
  trace(center)
  trace([(-27.8+side*2.42+.22*np.sin(.1*y),y) for y in range(110,202)])
  for v in [-.86,.86]:
   line([(x,105+v+side*2.1+.21*np.sin(x*.18)) for x in range(-146,148)],125,.33)
 for x,y,w,d in [(-75,118,43,21),(-13,120,16,8),(47,117,89,9),(-35,74,22,19),(-6,55,14,68),(21,5,18,149),(-25,-57,20,120),(36,151,96,8)]:
  for _ in range(118):
   u=x+rng.uniform(-.5,.5)*w;v=y+rng.uniform(-.5,.5)*d
   i,j=point(u,v);q,p=rng.integers(2,19),rng.integers(1,6)
   draw.ellipse([i-q,j-p,i+q,j+p],fill=rng.uniform(85,157))
 a=gaussian_filter(np.asarray(paper),.88)
 for k,amp in [(23,3.2),(124,5.2),(561,4.1),(1024,3.1),(2731,3.2)]:
  n=rng.standard_normal((k,k)).astype('f')
  a+=np.asarray(Image.fromarray(n).resize((size,size),Image.Resampling.BICUBIC))*amp
 from traffic import history
 return history(a)
def cylinder():
 # 将朝向相机的局部圆台展开。用环向分段的平滑增益消除受光差异，只留下色层变化
 import json
 camera=json.loads((root/'src/flight.json').read_text())[78]
 frame=np.asarray(Image.open(samples/'CN_78.jpg'),dtype='f')
 z=np.arange(5120,dtype='f')[:,None]*102.12/5120
 z=z[-180:]
 a=np.arange(1280,dtype='f')[None,:]*(2*np.pi/1280)
 r=2.765+.0198*(102.12-z)+np.maximum(0,z-100.38)*.17
 xyz=np.stack(np.broadcast_arrays(np.cos(a)*r,np.sin(a)*r,z),axis=2)
 p=camera['pose']
 v=(xyz-p[:3])@np.asarray(camera['basis']).T
 px,py=np.moveaxis(v[:,:,:2]*p[-1]*(1920/1152)/v[:,:,2:],2,0)
 # 压顶圈上沿和灯带据原片校准，留出爬梯、避雷针和平台
 px+=960-2.4;py+=540-5.9
 tex=np.stack([map_coordinates(frame[:,:,i],(py,px),order=1) for i in range(3)],axis=2)
 angle=(np.rad2deg(a)-305+180)%360-180
 gain=np.interp(angle,[-65,-35,-12,15,42,64],[.97,1.02,1,.86,.67,.54])
 gain=gaussian_filter(gain,(0,10),mode='wrap')
 rgb=np.clip((tex/255)**2.2/gain[:,:,None]**1.56,0,1)
 # 消除原画面总体曝光，工程中由 Cycles 重新着色
 rgb*=np.array([1.13,1.16,1.12])
 mask=np.clip((60-abs(angle))/12,0,1)*np.clip((z-99.22)/.38,0,1)*np.clip((102.08-z)/.137,0,1)
 mask*=np.clip((abs(px-1249)-4)/6+(z-99.35)*4,0,1)
 return np.uint8(np.clip(np.dstack((rgb,mask))*255,0,255))
if __name__=='__main__':
 (root/'surface').mkdir(exist_ok=True)
 from traffic import history
 np.savez_compressed(root/'surface/onsite.npz',ground=surveys(),district=history(),stack=cylinder(),**sample_roofs())
