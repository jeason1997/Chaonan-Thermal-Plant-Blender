"""原片与成片按同一像素区域裁切。有上版时额外显示一栏。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
root=Path(__file__).resolve().parents[1]
flight=json.loads((root/'src/flight.json').read_text())
rows=[
 (82,1055,45,754,'北院 · 化验室、泵房和墙脚'),
 (82,649,223,592,'车道 · 料棚入口和重车转弯处'),
 (0,40,35,1054,'逆光 · 山脊、农田和林缘'),
 (78,115,83,968,'西侧 · 林带、厂界与道路'),
 (58,737,279,982,'远景 · 周边厂房与村镇'),
 (48,583,519,474,'北区 · 两座绿罐和泵房'),
 (38,613,696,510,'中段 · 控制室和折返烟道'),
 (82,17,7,768,'行政院 · 主楼、球场与停车区'),
 (26,481,635,840,'机组 · 吸收塔、烟道和检修平台'),
 (82,0,409,751,'料棚 · 板面褪色、煤灰和补漆'),
 (78,981,315,612,'筒首 · 压顶圈、漆面流挂和检修平台')]
width=545;height=272;pad=16;gap=13;band=46
folders=['review/ref','images']
if all((root/'review/v1'/f'CN_{i:02}.jpg').exists() for i,*_ in rows):
 folders.insert(1,'review/v1')
canvas=Image.new('RGB',(pad*2+width*len(folders)+gap*(len(folders)-1),58+(height+band)*len(rows)+pad),'#101820')
p=ImageDraw.Draw(canvas)
try:
 title=ImageFont.truetype('msyhbd.ttc',26);f=ImageFont.truetype('msyh.ttc',20)
 cols=['航拍原片','上版','本版校准']
except OSError:
 title=ImageFont.load_default(size=25);f=ImageFont.load_default(size=18)
 cols=['VIDEO','PRIOR RENDER','REFINED RENDER']
if len(folders)==2:cols.pop(1)
for j,c in enumerate(cols):
 p.text((pad+j*(width+gap),15),c,font=title,fill='#c9f2e8' if j==len(folders)-1 else '#e6ebef')
p.line((pad,56,canvas.width-pad,56),fill='#40505a')
for k,(i,x,y,w,label) in enumerate(rows):
 top=58+k*(height+band)
 t=flight[i]['source_s'];stamp=f'{int(t//60):02d}:{t%60:06.3f}'
 p.text((pad,top+10),label if cols[0]!='VIDEO' else 'Frame '+str(flight[i]['frame']),font=f,fill='#e6ebef')
 p.text((canvas.width-pad,top+10),stamp,font=f,anchor='ra',fill='#9accc8')
 for j,folder in enumerate(folders):
  path=root/folder/('CN_%02d.'%i+('png' if folder=='images' else 'jpg'))
  with Image.open(path) as im:
   assert im.size==(1920,1080)
   h=round(w*height/width)
   assert 0<=x<=1920-w and 0<=y<=1080-h
   crop=im.crop((x,y,x+w,y+h)).resize((width,height),Image.Resampling.LANCZOS)
   canvas.paste(crop,(pad+j*(width+gap),top+band))
canvas.save(root/'细节对照.jpg',quality=97,subsampling=0)
