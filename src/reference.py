"""从原片按帧号提取对照用图片，局部表面纹理由 recover.py 在建模前独立取样。"""
from pathlib import Path
import av,sys,json
from PIL import Image
root=Path(__file__).resolve().parents[1]
out=root/'review'/'ref'
out.mkdir(parents=True,exist_ok=True)
flight=json.loads((root/'src/flight.json').read_text())
v=av.open(sys.argv[1])
s=v.streams.video[0]
for i in ([int(x) for x in sys.argv[2:]] or [0,9,17,26,31,38,48,53,58,64,69,75,78,79,80,82]):
 # 默认保留生成贴图所需的采样。显式指定帧号时仍允许重新提取。
 if len(sys.argv)==2 and i in (78,82) and (out/f'CN_{i:02}.jpg').is_file():continue
 frame=flight[i]['frame']-1
 time=flight[i]['source_s']
 v.seek(int(time/s.time_base),stream=s)
 for f in v.decode(s):
  if f.time+0.0005>=float(time):break
 if abs(float(time)-f.time)>.001:raise ValueError(f.time)
 a=f.to_image()
 a.save(out/f'CN_{i:02}.jpg',quality=97,subsampling=0)
 print(i,frame,f.time)
