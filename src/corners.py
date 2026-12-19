"""构造有切角的立方体。面片直接共享顶点，保持构件原始包围盒。"""
from math import cos,sin
from itertools import product
from functools import lru_cache

signs=list(product([-1,1],repeat=3))
keys=[(p,i) for p in signs for i in range(3)]
def hull():
 # 每个原始角沿三个正交方向拆出三个切点
 import numpy as np
 points=np.array([[p[k]*(1 if k==i else .8) for k in range(3)] for p,i in keys])
 faces=[]
 def facet(ids):
  center=points[ids].mean(axis=0)
  u=points[ids[0]]-center
  v=np.cross(center,u);v*=np.linalg.norm(u)/np.linalg.norm(v)
  ids.sort(key=lambda k:np.arctan2(v@(points[k]-center),u@(points[k]-center)))
  faces.append(tuple(ids))
 for p in signs:facet([keys.index((p,i)) for i in range(3)])
 for i in range(3):
  a,b=(i+1)%3,(i+2)%3
  for sign in (-1,1):
   facet([j for j,(p,t) in enumerate(keys) if t==i and p[i]==sign])
  for u,v in product([-1,1],repeat=2):
   facet([j for j,(p,t) in enumerate(keys) if t!=i and p[a]==u and p[b]==v])
 return tuple(faces)
facets=hull()
profile=tuple((*p,*(0 if i==k else p[k] for k in range(3))) for p,i in keys)
def chamfer(p,size,c,r,a,add):
 co,si=cos(a),sin(a)
 x,y,z=p;dx,dy,dz=[i*.5 for i in size]
 v=[]
 for i,j,k,q,t,u in profile:
  vx=i*dx-r*q;vy=j*dy-r*t;vz=k*dz-r*u
  v.append((x+co*vx-si*vy,y+si*vx+co*vy,z+vz))
 add(v,facets,c)
