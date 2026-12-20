"""同范围对照楼窗与村庄。有旧版时比较两次夜景，否则比较日光与夜景。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
old=root/'review/night';new=root/'images/weather'
dest=root/'夜景细节对照.jpg'
historical=all((old/f'CN_{key}_night.png').is_file() for key in ['D3','69'])
left=old if historical else new
mode='night' if historical else 'day'
w=798
canvas=Image.new('RGB',(2*w+42,1562),'#0e1621')
draw=ImageDraw.Draw(canvas)
try:
 header=ImageFont.truetype('msyhbd.ttc',28);small=ImageFont.truetype('msyh.ttc',22)
 labels=('调整前','调整后') if historical else ('日光','夜班')
 zh=True
except OSError:
 header=ImageFont.load_default(size=28);small=ImageFont.load_default(size=22)
 labels=('BEFORE','AFTER') if historical else ('DAY','NIGHT')
 zh=False
for x,label,stamp in [(14,labels[0],'22:00' if historical else '13:24'),(w+28,labels[1],'22:00')]:
 draw.text((x,12),label+'    /    '+stamp,font=header,fill='#b5d3dc' if x==14 else '#f6d6a2')
y=63
for cam,rect,title in [('D3',(0,0,1920,1080),'园区与沿街灯光'),('D3',(1114,363,1912,828),'窗框、室内明暗与檐下照明'),('69',(0,125,1260,676),'村庄、农田和远处住宅')]:
 height=round(w*(rect[3]-rect[1])/(rect[2]-rect[0]))
 draw.text((14,y),title if zh else cam,font=small,fill='#dce4f4')
 y+=39
 for x,folder,key in [(14,left,mode),(w+28,new,'night')]:
  with Image.open(folder/f'CN_{cam}_{key}.png') as im:
   canvas.paste(im.crop(rect).resize((w,height),Image.Resampling.LANCZOS),(x,y))
 y+=height+19
canvas.crop((0,0,canvas.width,y)).save(dest,quality=97,subsampling=0)
