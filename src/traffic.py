"""用米制行车轨迹烘焙反复碾压、带泥、路肩和转弯磨损。仅离线生成纹理时用到 SciPy。"""
from PIL import Image,ImageDraw
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter
import numpy as np
def history(a=None):
 rng=np.random.default_rng(5878)
 outer=a is None
 n,x0,y0,L=(3072,-650,-700,1400) if outer else (4096,-180,-150,380)
 res=n/L
 if outer:a=np.full((n,n),141,dtype='f')
 pad=Image.new('L',(n,n),0)
 d=ImageDraw.Draw(pad)
 def line(curve,value,w):
  pts=np.rint((curve-[x0,y0])*res).astype(int)
  d.line([tuple(p) for p in pts.tolist()],fill=int(value),width=max(1,round(w*res)),joint='curve')
 def sweep(strength,radius):
  nonlocal a
  a+=gaussian_filter(np.asarray(pad,dtype='f'),radius*res)*strength
  pad.paste(0,(0,0,n,n))
 def path(points,offset,power,passes=4,long=True):
  pts=np.asarray(points,dtype=float)
  z=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
  curve=CubicSpline(z,pts,axis=0,bc_type='natural')
  steps=np.arange(0,z[-1],.46 if outer else .24)
  c=curve(steps);normal=curve(steps,1)[:,::-1]*[1,-1]
  normal/=np.maximum(1e-4,np.linalg.norm(normal,axis=1)[:,None])
  if long:
   wav=.249*np.sin(steps*rng.uniform(.085,.187)+offset)+.167*np.sin(steps*.246)
   for s in (-1,1):
    tread=c+(offset+s*.895+wav[:,None])*normal
    for k in range(0,len(tread),25):
     line(tread[k:k+26],power*rng.uniform(.38,1.02),rng.uniform(.68,1.23))
  else:
   for j in range(passes):
    track=offset+rng.uniform(-.36,.36)+rng.uniform(.08,.31)*np.sin(steps*rng.uniform(.048,.156)+rng.uniform(0,6.28))
    if j>0:
     track=track+rng.normal(0,.162)
    for side in (-1,1):
     off=track+side*rng.uniform(.83,1.01)
     stripe=c+off[:,None]*normal
     for k in range(0,len(c),26):
      if rng.random()>.83:continue
      line(stripe[k:k+27],power*rng.uniform(.23,.93),rng.uniform(.087,.334))
     if not outer and j==0:
      line(stripe+side*.154*normal,power*.57,.096)
 paths=[]
 def route(coords,pwr=40,spacing=2.37):
  for lane in (-spacing,spacing):paths.append((coords,lane,pwr))
 if outer:
  for x,y0a,y1 in [(-174,-627,211),(356,-700,223),(388,-700,223),(331,-700,223),(-30,211,530),(222,226,527)]:
   route([(x,y0a),(x,y1)],54,2.84)
  for y in [212,-121,-423]:
   route([(-647 if y==212 else -163,y),(362,y)],51,3.18)
  for xx,yy in [(-174,212),(-174,-121),(356,-121),(356,212)]:
   for s in (-1,1):
    route([(xx,yy-58),(xx,yy-19),(xx+s*4,yy-6),(xx+s*14,yy),(xx+s*46,yy)],45,2.5)
 else:
  route([(-38,-82),(-36.8,0),(-36.8,48),(-35.68,59),(-30.62,69.5),(-25.77,80),(-25.3,91),(-25.3,99.5),(-27.8,114),(-27.8,158),(-27.8,194)],40,2.28)
  route([(-150,105),(-111,104.9),(-58,105.1),(-22,105),(10,105.12),(133,104.91),(151,105)],44,2.25)
  for x,y1,y2,g in [(-151,-83,105,2.16),(150,-85,181,2.65),(107,-82,90,1.33),(54,-74,85,1.21),(-174,-150,203,3.3)]:
   route([(x,y1),(x,y2)],45,g)
  for y,x1,x2,g in [(-87,-148,151,2.4),(94,8,141,1.98),(-121,-164,199,3.4),(212,-179,199,3.3)]:
   route([(x1,y),(x2,y)],46,g)
  for x,y,along,across in [(-25.3,105,-1,-1),(-25.3,105,1,-1),(-27.8,105,1,1),(-27.8,105,-1,1),(-38,-87,1,1),(-38,-87,-1,1),(-151,105,1,-1),(150,105,-1,-1),(-151,-87,1,1),(150,-87,-1,1)]:
   pts=[(x+along*u,y+across*v) for u,v in [(0,23),(.22,14),(2.13,7.1),(6.47,2.73),(13,.52),(21,0),(33,0)]]
   route(pts,53 if along<0 else 36,1.98)
   paths.append((pts,along*across*.62,28))
  for y in [-48,-4,78]:
   x=-36.8+min(0,y)*1.2/81 if y<50 else -26.4
   paths.append(([(x+1, y-21),(x+.3,y-10),(x-3,y-3),(x-9,y+.5),(x-15,y)],-.54,57))
  for y in (121.3,151.1):
   paths.append(([(-27.8,y-14),(-25.8,y-5),(-19.8,y-1),(-3,y),(5,y)],.51,38))
  for y in (-78,-40,-7,34,66):
   paths.append(([(-151,y-20),(-150.4,y-8),(-146,y-3),(-139,y),(-115,y)],.05,39))
  # 补丁、灌缝和车底渗出的机油，偏向停车和减速处
  for x,y,w,h in [(-27.8,105,10,14),(-27.8,145,13.2,54),(-111,105,82,10),(-37.2,-7,10,118),(-150,-2,10,161),(0,-87,260,9),(150,1,10,164),(51,105,125,10)]:
   for i in range(75):
    c=np.array([x,y])+rng.uniform(-.43,.43,2)*[w,h]
    if i<6:
     curve=np.cumsum(rng.normal(0,.119,(36,2))+rng.uniform(-.07,.07,2),axis=0)+c
     line(curve,rng.uniform(39,68),.097)
     line(curve[20]+np.cumsum(rng.normal(0,.089,(14,2)),axis=0),45,.09)
    elif i<10:
     line(np.array([c,c+[.2,rng.uniform(.36,1.93)]]),rng.uniform(19,31),rng.uniform(.57,1.48))
    else:
     line(np.array([c,c+rng.normal(0,.14,2)]),rng.uniform(30,74),rng.uniform(.086,.39))
  sweep(-1,.092)
 for pts,t,p in paths:path(pts,t,p)
 sweep(-.906,.555)
 for pts,t,p in paths:path(pts,t,p,long=False)
 sweep(-.57,.126)
 # 路缘积尘和停车道边的深色溜水
 if not outer:
  for x,y,w,h in [(-27.8,155,13.5,78),(-92,105,115,10.5),(-37.3,-14,11.5,126),(55,105,126,10.4),(-150.9,6,10.1,171),(150.1,6,12.8,155)]:
   for side in (-1,1):
    for step,power in [(.0,60),(.29,24)]:
     c=np.array([x,y]);v=(np.array([w/2,0]) if w>h else np.array([0,h/2]))
     edge=np.array([0,h/2-step]) if w>h else np.array([w/2-step,0])
     line(np.array([c-v,c+v])+side*edge,power,.28)
  sweep(-1,.17)
 for scale,amt in [(31,4.5),(160,3.9),(375,3.65),(834,3.5)]:
  v=rng.normal(0,1,(scale,scale)).astype('f')
  a+=np.asarray(Image.fromarray(v).resize((n,n),Image.Resampling.BICUBIC))*amt
 return np.uint8(np.clip(a,44,202))
