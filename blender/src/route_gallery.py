"""生成快速机位检查页面需要的对照帧与可离线读取的数据。"""
from pathlib import Path
from PIL import Image
import sys,json,csv
root=Path(__file__).resolve().parents[1]
out=root/'review'/'route'
out.mkdir(exist_ok=True,parents=True)
flight=json.loads((root/'src/flight.json').read_text())
def references(source):
 import av
 ids={a['frame']-1:i for i,a in enumerate(flight)}
 with av.open(source) as f:
  v=f.streams.video[0];v.thread_count=4;v.thread_type='AUTO'
  done=0
  for k,frame in enumerate(f.decode(v)):
   if k in ids:
    i=ids[k]
    assert abs(frame.time-flight[i]['source_s'])<.001
    frame.to_image().resize((576,324),Image.Resampling.LANCZOS).save(out/f'A_{i:02}.jpg',quality=96,subsampling=0)
    done+=1
    if done==len(ids):break
 assert done==83
if len(sys.argv)>1:
 references(sys.argv[1])
 if 'source' in sys.argv:sys.exit()
with (root/'logs/route.csv').open(encoding='utf-8') as f:
 rows=list(csv.DictReader(f))
assert len(rows)==len(flight)==83
data=[]
for i,a in enumerate(flight):
 row=rows[i]
 assert int(row['index'])==i and int(row['frame'])==a['frame']
 with Image.open(root/'tmp/audit'/f'CN_{i:02}.png') as b:
  assert b.size==(576,324)
  b.save(out/f'B_{i:02}.jpg',quality=96,subsampling=0)
 for side in ('A','B'):
  with Image.open(out/f'{side}_{i:02}.jpg') as f:f.verify()
 data.append([a['frame'],round(a['source_s'],3),round(float(row['source_mean_gray']),2),round(float(row['preview_mean_gray']),2)])
(out/'data.js').write_text('const poses='+json.dumps(data)+'\n',encoding='utf-8')
print('原片与预览',len(data),'组')
