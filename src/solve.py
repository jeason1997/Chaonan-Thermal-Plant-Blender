"""用连续视图及地标约束进行稀疏光束法平差。仅更新相机，不将照片贴回场景。"""
from anchors import *
from scipy.interpolate import CubicSpline
from scipy import sparse as sp
import json
from pathlib import Path
def main():
 if Path('tmp/pre.npz').exists():
  f=np.load('tmp/pre.npz');v,cc=f['v'],f['cc']
 else:
  v,cc=fit();np.savez('tmp/pre.npz',v=v,cc=cc)
 init=np.r_[cc[:-1],[[69,-91,122,315,14,0,875],[52,-62,122,318,17.4,0,875],[26,-31,121,319,30,0,875],[20,-25,121,321,33,0,875],[11,-20,121,310,34,0,875],[3,-16,121,294,39,0,875],[1,-14,121,290,42,0,875]]]
 tt=np.r_[np.arange(82)*10,817]
 c0=CubicSpline(list(data)[:-1]+[720,750,780,790,800,810,817],init)(tt)
 c0[:,6]=875
 # 门限内的角点
 ix,t,u,w=np.load('tmp/track.npy').T
 ok=(np.bincount(ix.astype(int))[ix.astype(int)]>=4)
 ix,counts=np.unique(ix[ok],return_counts=True)
 pi=np.repeat(np.arange(len(ix)),counts)
 ci=np.searchsorted(tt,t[ok]);uv=np.array([u[ok],w[ok]]).T
 N=len(ix);M=len(c0)
 def add(j,pt,xy,s):
  known.append([*pt,*xy,np.searchsorted(tt,j),s])
 known=[]
 for j,(_,_,dic) in data.items():
  for k,p in dic.items():
   if k in ['top','office'] or (j==0 and k=='se') or (j==480 and k[0] in '34') or (j==580 and k[0] in '01'):continue
   add(j,xyz(v)[k],p,2.5 if k!='nw' else 4)
 tips=[(529,197),(522,204),(538,209),(543,212),(560,215),(573,216),(565,217),(552,219),(540,221),(558,222),(588,223),(618,225),(649,227),(642,228),(632,229),(627,229),(632,229),(632,230),(638,232),(645,233),(654,235),(658,238),(671,243),(665,246),(693,273),(697,268),(765,253)]
 manual={0:(529,197),170:(567,220),260:(553,222),380:(644,228),480:(632,229),580:(651,234),690:(665,246),720:(693,273),750:(697,268),780:(765,253),790:(812,313),800:(799,419),810:(803,538),817:(936,685)}
 for j,p in enumerate(tips):
  if j*30 not in manual:add(j*30,(0,0,v[0]),p,3.6)
 for j,p in manual.items():add(j,(0,0,v[0]),p,1.3 if j<=780 else 4)
 known=np.array(known)
 # 射线交会做初值
 c=c0.copy()
 ray=np.c_[(uv-[576,324])/875,np.ones(len(uv))]
 ray=(basis(c)[ci].transpose(0,2,1)@ray[...,None])[:,:,0]
 ray/=np.linalg.norm(ray,axis=1,keepdims=True)
 def reduce(x):return np.add.reduceat(x,np.r_[0,np.cumsum(counts)[:-1]],axis=0)
 A=np.eye(3)-ray[:,:,None]*ray[:,None,:]
 p=(np.linalg.inv(reduce(A))@reduce(A@c[ci,:3,None]))[:,:,0]
 f=np.r_[0,np.cumsum(counts)[:-1]]
 d=np.sum((p-c[ci[f],:3])*ray[f],1)
 adjust=np.clip(d,60,1800)-d
 p+=adjust[:,None]*ray[f]
 # 同时求相机与三维点的增量
 ci=np.r_[ci,known[:,5].astype(int)];uv=np.r_[uv,known[:,3:5]]
 L=len(pi)
 cols=7*M
 rowids=np.arange(len(ci)*2).reshape(-1,2,1)
 def mat(a,j,k):
  n=a.shape[-1]
  return sp.coo_matrix((a.ravel(),(np.broadcast_to(rowids[:len(j)],a.shape).ravel(),np.broadcast_to(j[:,None,None]*n+np.arange(n),a.shape).ravel())),shape=(len(ci)*2,k)).tocsr()
 for it in range(36):
  R=basis(c); q=np.r_[p[pi],known[:,:3]]-c[ci,:3];u=(R[ci]@q[...,None])[:,:,0];z=u[:,2:].clip(6);foc=c[ci,6:7]
  xy=u[:,:2]/z;delta=xy*foc+(576,324)-uv
  scale=max(.51,13*.76**it)
  err=np.linalg.norm(delta,axis=1)
  weight=np.minimum(1,scale/np.maximum(.03,err))
  if it>9: weight*=np.minimum(1,scale*4/np.maximum(.03,err))
  weight[L:]=np.minimum(1,12/np.maximum(.1,err[L:]))*(max(3.2,scale*1.6)/known[:,6])**2
  weight=np.sqrt(weight)[:,None,None]
  J=(np.eye(2,3)-xy[:,:,None]*np.array([0,0,1]))*(foc/z)[:,:,None]*weight
  Q=J@R[ci]
  U=[]
  for i in range(3,6):
   m=c.copy();m[:,i]+=1e-4
   U.append(J@(((basis(m)-R)*1e4)[ci]@q[...,None]))
  B=mat(np.concatenate([-Q,*U,xy[...,None]*weight],2),ci,cols)
  G=mat(Q[:L],pi,N*3)
  inv=np.linalg.inv(reduce(Q[:L].transpose(0,2,1)@Q[:L])+np.eye(3)*(0.0001 if it<7 else 1e-8))
  inv=sp.bsr_matrix((inv,np.arange(N),np.arange(N+1)),shape=(N*3,N*3))
  BtG=B.T@G
  Schur=B.T-BtG@inv@G.T
  H=(Schur@B).toarray()
  b=-Schur@(delta*weight[:,:,0]).ravel()
  def prior(k,target,sigma,D):
   j=np.arange(k,cols,7)
   H[np.ix_(j,j)]+=D.T@D/sigma**2
   b[j]+=D.T@(target-D@c[:,k])/sigma**2
  I=np.eye(M);D=np.diff(I,axis=0)
  for i,s in enumerate([18,18,3,7,3,.65,30]):
   prior(i,c0[:,i],s/3,I)
   prior(i,0,[1.8,1.8,.15,1.6,.24,.12,.04][i]/3,np.diff(D,axis=0)[:65])
  prior(6,0,.01,D)
  prior(2,0,.1,D)
  dc=np.linalg.solve(H+np.eye(cols)*(.08 if it<5 else .0001),b)
  dp=inv@(-G.T@(delta*weight[:,:,0]).ravel()-BtG.T@dc)
  c+=dc.reshape(-1,7)
  p+=dp.reshape(-1,3)
  if it%5==0 or it==35:print(it,np.percentile(err[:L],[50,80,90]).round(2),np.median(err[L:]).round(2),c[0].round(2),flush=True)
 print('末段',c[-6:].round(2))
 good=reduce((err[:L]<2).astype(int))>.72*counts
 np.savez('tmp/solve.npz',c=c,p=p[good],v=v,t=tt)
 print('有效点数',good.sum())
 print('地标残差',[(int(tt[i]),e.round(1).tolist()) for i,e in zip(ci[L:],delta[L:]) if np.linalg.norm(e)>6])
 seconds=np.load("tmp/ts.npy")
 cams=[dict(frame=int(t*6+1),pose=s.tolist(),basis=r.tolist(),source_s=float(seconds[t])) for t,s,r in zip(tt,c,basis(c))]
 Path('src/flight.json').write_text(json.dumps(cams,indent=1))
if __name__=='__main__':main()
