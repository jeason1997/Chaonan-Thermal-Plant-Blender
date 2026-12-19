"""画面控制点，坐标以1152×648为基准。"""
import numpy as np
from scipy.optimize import least_squares
# 相机方位角从 x 轴开始递增
def basis(c):
 a,b,r=np.deg2rad(c[...,3:6]).T
 si,co=np.sin(a),np.cos(a)
 t,w=np.sin(b),np.cos(b)
 zero=si*0
 right=np.array([-si,co,zero]);down=np.array([co*t,si*t,-w]);fwd=np.array([-co*w,-si*w,-t])
 return np.stack([right*np.cos(r)-down*np.sin(r),down*np.cos(r)+right*np.sin(r),fwd],axis=0).transpose(2,0,1)
def project(c,p):
 v=(basis(c)@(p-c[:,:3])[...,None])[...,0]
 return v[:,:2]*c[:,6:7]/v[:,2:]+(576,324)
def xyz(v):
 H,h1,h2,h3,a,b,x,y,W,D,x1,y1,w1,d1,dx,dy,mid,sh,sx,sy,ex,ey,tx,ty,th,ox,oy,oz=v
 pts={'top':(0,0,H),'ring':(0,0,H-5.6),'low':(0,0,mid),
 'sw':(sx,sy,sh),'se':(ex,sy,sh),'ne':(ex,ey-20,sh),'nw':(sx,ey,sh),'nn':(ex-W,ey,sh),
 't1':(-133+tx,-152+ty,th),'t2':(-117+tx,-152+ty,th),'t3':(-33+tx,-154+ty,th),'t4':(-17+tx,-154+ty,th),
 'office':(ox,oy,oz),'a':(-20,60,h3),'b':(-20,36,h3)}
 for i in range(5):
  X,Y,U,V,h=(x,y-dx*i,W,D,h1) if i<3 else (x1,y1-(i-3)*dy,w1,d1,h2)
  for k,s,t in [('nw',-1,1),('ne',1,1),('sw',-1,-1),('se',1,-1),('',0,0)]:
   pts[str(i)+k]=(X+s*U/2,Y+t*V/2,h)
 return pts
v0=np.array([100,48,55,36,0,0,90,68,25,19,86,-21,32,26,29,32,49,20,-128,-69,-44,92,0,0,14,-87,145,15.])
sig=np.array([10,7,7,7,1,1,4,5,2,2,4,4,2,2,1,1.8,8,4,3,4,3,4,3,3,4,12,15,5.])
data={
0:(26,223,dict(top=(529,197),low=(528,440),sw=(591,359),se=(515,398),nw=(975,431),ne=(832,502),t1=(464,336),t2=(443,342),t3=(293,383),t4=(263,392),**{'4nw':(223,392),'4sw':(160,375),'4se':(22,410),'4ne':(81,432),'3ne':(168,467),'3se':(96,440),'3nw':(310,420),'3sw':(242,398),'2ne':(265,547),'2se':(202,522),'2nw':(376,496),'1ne':(379,596),'1se':(300,564),'1nw':(485,536),'0se':(429,621),'0nw':(624,584)})),
170:(89,188,dict(top=(567,220),low=(566,507),se=(729,473),sw=(1021,483),t4=(646,393),t3=(681,395),t2=(901,403),t1=(939,404),**{'4ne':(226,358),'4nw':(340,360),'3ne':(164,393),'3nw':(296,396),'3sw':(333,366),'2ne':(97,471),'2nw':(213,473),'2sw':(252,441),'1nw':(138,535),'1sw':(190,492),'0sw':(99,566)})),
260:(128,184,dict(top=(553,222),low=(551,518),t4=(861,433),t3=(903,444),se=(849,538),**{'4nw':(467,338),'4sw':(518,325),'3nw':(386,362),'3ne':(311,344),'3sw':(449,344),'2nw':(285,411),'2sw':(342,392),'1nw':(177,444),'1sw':(249,421),'0nw':(39,484),'0sw':(129,459)})),
380:(181,174,dict(top=(644,228),low=(641,544),**{'0nw':(355,376),'0sw':(418,376),'1nw':(455,375),'1sw':(516,375),'2nw':(548,374),'2sw':(609,374),'3sw':(727,352),'4nw':(751,352),'4sw':(836,352),'4se':(807,326)})),
480:(223,167,dict(top=(632,229),low=(625,559),**{'0nw':(599,361),'1nw':(682,378),'2nw':(769,396),'3nw':(895,399),'4nw':(1046,422),'4sw':(1067,390)})),
580:(269,155,dict(top=(651,234),low=(645,580),ne=(406,511),nw=(99,495),office=(290,430),**{'0sw':(903,393),'1sw':(990,426),'3sw':(1083,511)})),
690:(312,146,dict(top=(665,246),low=(652,635),nw=(482,421),office=(671,415))),
780:(316,39,dict(top=(765,253),nw=(546,277),office=(853,294)))}
def fit():
 cs=[]
 for i,(a,d,obs) in data.items():
  a0=np.deg2rad(a)
  cs.append([np.cos(a0)*d,np.sin(a0)*d,120,a,14 if i<730 else 28,0,815])
 cs=np.array(cs);cam,labels,obs=zip(*[(i,k,p) for i,(_,_,dic) in enumerate(data.values()) for k,p in dic.items()])
 def f(t,detail=0):
  v=t[:len(v0)]
  c=t[len(v0):].reshape(-1,7)
  pts=xyz(v)
  d=project(c[list(cam)],np.array([pts[k] for k in labels]))-obs
  if detail:
   print(np.round(v,2),np.round(c,2),sep='\n')
   for i,k,w in zip(cam,labels,d):
    if np.linalg.norm(w)>8:print(i,k,w.round(1))
  return np.r_[(d/np.array([1 if k=='top' else (15 if k=='office' else 4) for k in labels])[:,None]).ravel(),(v-v0)/sig,((c-cs)/[40,40,12,14,8,2,65]).ravel(),np.diff(c[:,6])/3,np.diff(c[:7,2])/1.8]
 r=least_squares(f,np.r_[v0,cs.ravel()],loss='soft_l1',f_scale=1.75)
 f(r.x,1)
 return r.x[:len(v0)],r.x[len(v0):].reshape(-1,7)
if __name__=='__main__':fit()
