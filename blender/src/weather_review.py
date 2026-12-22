"""核对两组昼夜与天气图，生成可直接打开的天气总览。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import ast,struct
root=Path(__file__).resolve().parents[1]
tree=ast.parse((root/'src/weather_panel.py').read_text(encoding='utf8'))
# 只取预设字面值，普通 Python 无需导入 Blender
states=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='STATES')
assert len(states)==13
for camera in [38,58]:
 for key in states:
  path=root/f'images/weather/CN_{camera}_{key}.png'
  with path.open('rb') as f:
   data=f.read(26)
   assert struct.unpack('>IIBB',data[16:26])==(1920,1080,16,2),path
  with Image.open(path) as im:
   im.load();assert im.convert('L').getextrema()[1]>70,path
print('26 张时间与天气图通过 1080p、RGB 16 位与解码检查')
try:
 head=ImageFont.truetype('msyhbd.ttc',31);body=ImageFont.truetype('msyh.ttc',22)
 zh=True
except OSError:
 head=ImageFont.load_default(size=31);body=ImageFont.load_default(size=22)
 zh=False
w,h=620,349
out=Image.new('RGB',(3*w+4*17,5*(h+57)+91),'#111922')
pen=ImageDraw.Draw(out)
pen.text((17,15),'潮南热电厂　/　时间与天气' if zh else 'CHAONAN   /   TIME & WEATHER',font=head,fill='#edf4fa')
pen.text((out.width-17,25),'向海与行政院　·　Cycles　/　环境模拟' if zh else 'CYCLES   /   SIMULATED LIGHTING',font=body,anchor='ra',fill='#b8c7d0')
for i,key in enumerate(('dawn','morning','day','evening','sunny','sunset','blue','cloud','mist','rain','after','night','rainnight')):
 camera=38 if i<7 else 58
 x=17+(i%3)*(w+17);y=83+i//3*(h+57)
 with Image.open(root/f'images/weather/CN_{camera}_{key}.png') as photo:
  out.paste(photo.resize((w,h),Image.Resampling.LANCZOS),(x,y))
 label,hour,*_=states[key];minutes=round(hour*60)
 pen.text((x,y+h+9),label if zh else key.upper(),font=body,fill='#f4e5ca')
 pen.text((x+w,y+h+9),f'{minutes//60:02d}:{minutes%60:02d}',font=body,fill='#a9ccde',anchor='ra')
out.save(root/'天气预览.jpg',quality=96,subsampling=0)
