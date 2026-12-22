"""离线抽取视频，保留真实时间戳。"""
from pathlib import Path
import av,numpy as np,sys
path=Path('tmp/gray')
path.mkdir(exist_ok=True,parents=True)
v=av.open(sys.argv[1])
s=v.streams.video[0]
s.thread_count=5
s.thread_type='AUTO'
ts=[]
for i,f in enumerate(v.decode(s)):
 if i%6:continue
 a=f.to_image()
 a.resize((1152,648)).convert("L").save(path/f'{i//6:04}.jpg',quality=93)
 if i%150==0 or i>=4860:a.save(path/f'c{i//6:04}.jpg',quality=96)
 ts.append(float(f.time))
np.save("tmp/ts.npy",np.array(ts))
print(len(ts),ts[-1])
