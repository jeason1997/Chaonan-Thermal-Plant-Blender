"""校验每张成片并制作本地对照页缩略图及三机位总览。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageStat
import json
root=Path(__file__).resolve().parents[1]
flight=json.loads((root/'src/flight.json').read_text())
thumb=root/'review/thumb'
thumb.mkdir(exist_ok=True,parents=True)
shots=[0,9,17,26,31,38,48,53,58,64,69,75,78,79,80,82]
def files(i):
 return root/'review/ref'/f'CN_{i:02}.jpg',root/'images'/f'CN_{i:02}.png'
for i in shots:
 ref,p=files(i)
 if not p.exists():raise FileNotFoundError(p)
 assert p.read_bytes()[24:26]==bytes((16,2))
 with Image.open(p) as im:
  assert im.size==(1920,1080)
  im.load()
  if ref.exists():
   with Image.open(ref) as raw:
    assert raw.size==im.size
    raw.load()
  assert min(ImageStat.Stat(im).stddev)>8
  im.resize((280,158),Image.Resampling.LANCZOS).save(thumb/(p.stem+'.jpg'),quality=92)
  print(p.name,flight[i]['source_s'],p.stat().st_size)
for k in range(1,6):
 p=root/'images'/f'Detail_{k:02}.png'
 assert p.read_bytes()[24:26]==bytes([16,2])
 with Image.open(p) as im:
  im.load();assert im.size==(1920,1080) and min(ImageStat.Stat(im).stddev)>8
  im.resize((480,270),Image.Resampling.LANCZOS).save(thumb/(p.stem+'.jpg'),quality=92)
  print(p.name,p.stat().st_size)
selected=[26,58,82]
if all(path.exists() for i in selected for path in files(i)):
 try:
  font=ImageFont.truetype('msyh.ttc',21)
  titles=['航拍原片','Blender 本版校准']
 except OSError:
  font=ImageFont.load_default(size=21)
  titles=['SOURCE','BLENDER']
 bg=Image.new('RGB',(1616,1479),'#111922')
 draw=ImageDraw.Draw(bg)
 for row,i in enumerate(selected):
  y=490*row
  t=flight[i]['source_s']
  for x,p,title in zip([12,814],files(i),titles):
   draw.text((x,y+9),title,font=font,fill='#efefef')
   with Image.open(p) as a:
    bg.paste(a.resize((790,444),Image.Resampling.LANCZOS),(x,y+39))
  draw.text((785,y+9),f'{int(t//60):02d}:{t%60:06.3f}',anchor='ra',font=font,fill='#a5cce4')
  draw.text((1599,y+9),f'F {flight[i]["frame"]:04d}',anchor='ra',font=font,fill='#a5cce4')
 bg.save(root/'同机位对照.jpg',quality=96,subsampling=0)
