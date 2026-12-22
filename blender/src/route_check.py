"""核对全部机位的试渲亮度。需 frames.py 产生的灰度抽帧和 render.py 的 audit 图。"""
import json,sys,csv
from pathlib import Path
from PIL import Image,ImageStat
import numpy as np
root=Path(__file__).resolve().parents[1]
flight=json.loads((root/'src/flight.json').read_text())
samples=Path(sys.argv[1]) if len(sys.argv)>1 else root/'tmp/gray'
stats=[]
for i,cam in enumerate(flight):
 j=(cam['frame']-1)//6
 assert j*6+1==cam['frame']
 with Image.open(samples/f'{j:04}.jpg') as ref,Image.open(root/'tmp/audit'/f'CN_{i:02}.png') as scene:
  assert ref.size==(1152,648) and scene.size==(576,324)
  gray=scene.convert('L')
  assert ImageStat.Stat(gray).stddev[0]>10
  a,b=(round(ImageStat.Stat(x).mean[0],3) for x in (ref,gray))
  stats.append((i,cam['frame'],round(cam['source_s'],4),a,b,round(b-a,3)))
with (root/'logs/route.csv').open('w',encoding='utf-8',newline='') as f:
 w=csv.writer(f)
 w.writerow(['index','frame','source_seconds','source_mean_gray','preview_mean_gray','difference'])
 w.writerows(stats)
v=np.array(stats)
d=np.abs(v[:,5])
print('抽查机位',len(v),'亮度差绝对值中位数',np.median(d),'最大值',np.max(d),'对应机位',np.argmax(d))
print('临近亮度变化差最大的机位',int(np.argmax(np.abs(np.diff(v[:,5])))))
print('按灰度均值计算，不能用来衡量结构或材质的吻合度。')
