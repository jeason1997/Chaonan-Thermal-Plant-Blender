"""时序角点跟踪，前后向校验。"""
import numpy as np,cv2
cv2.setNumThreads(4)
ts=np.load('tmp/ts.npy')
tracks=[]
for i in range(len(ts)):
 im=cv2.imread(f'tmp/gray/{i:04}.jpg',0)
 if i:
  cfg=dict(winSize=(21,21),maxLevel=3,criteria=(3,20,.015))
  p1,ok,e=cv2.calcOpticalFlowPyrLK(last,im,p,None,**cfg)
  p0,b,_=cv2.calcOpticalFlowPyrLK(im,last,p1,None,**cfg)
  good=(ok*b).ravel().astype(bool)&(np.linalg.norm(p0-p,axis=1)<.45)&(e.ravel()<20)&(p1[:,1]>106)
  p,ids=p1[good],ids[good]
  for ix,pt in zip(ids,p):tracks[ix].append(pt)
 else:p,ids=np.empty((0,2),np.float32),np.empty((0,),int)
 if i%4==0:
  mask=np.zeros_like(im);mask[125:,:]=255
  for a in p:cv2.circle(mask,tuple(map(int,a)),13,0,-1)
  add=cv2.goodFeaturesToTrack(im,600,.002,15,mask=mask,blockSize=5)
  if add is not None:
   add=add.reshape(-1,2)[:max(0,920-len(p))]
   ids=np.r_[ids,np.arange(len(tracks),len(tracks)+len(add))]
   p=np.vstack([p,add])
   tracks.extend([[i,pt] for pt in add])
 last=im
out=[]
for ix,(t,*pts) in enumerate(tracks):
 if len(pts)<12:continue
 for j,p in enumerate(pts):
  if (t+j)%10==0 or t+j==len(ts)-1:out.append([ix,t+j,*p])
np.save('tmp/track.npy',np.array(out))
print(len(ts),len(out))
