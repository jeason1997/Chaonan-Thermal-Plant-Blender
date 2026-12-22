"""将正式渲染和原片同一位置等幅放置，便于辨认路面、立面和天际线。"""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
rows=[
(82,(602,224,1322,566),'01   重车转弯与路口接缝','02:43.597'),
(82,(1074,26,1794,368),'02   北院白楼与低层泵房','02:43.597'),
(0,(0,25,1750,700),'03   逆光山脊与农田','00:00.000'),
(38,(0,86,1080,573),'04   近海林带与海岬','01:16.076')]
names=['原片','Blender 本版校准']
try:
 caption=ImageFont.truetype('msyh.ttc',20)
 title=ImageFont.truetype('msyhbd.ttc',26)
except OSError:
 names=['SOURCE','BLENDER']
 labels=['Truck tracks','Workshop walls','Distant hills','Seaside woodland']
 rows=[(i,b,labels[j],stamp) for j,(i,b,_,stamp) in enumerate(rows)]
 caption=ImageFont.load_default(size=20);title=ImageFont.load_default(size=24)
width=720;offset=22;gap=12
heights=[round(width*(b[3]-b[1])/(b[2]-b[0])) for _,b,_,_ in rows]
page=Image.new('RGB',(width*2+offset*2+gap,64+sum(heights)+len(rows)*51+offset),'#10181e')
pen=ImageDraw.Draw(page)
for j,label in enumerate(names):
 pen.text((offset+j*(width+gap),18),label,font=title,fill=['#f3f6f5','#a6e0da'][j])
pen.line((offset,64,page.width-offset,64),fill='#456164')
y=64
for (i,b,label,stamp),h in zip(rows,heights):
 pen.text((offset,y+12),label,font=caption,fill='#e7ebed')
 pen.text((page.width-offset,y+12),stamp,font=caption,anchor='ra',fill='#b1c7cd')
 for j,path in enumerate([root/'review/ref'/f'CN_{i:02}.jpg',root/'images'/f'CN_{i:02}.png']):
  with Image.open(path) as im:
   piece=im.crop(b)
   if piece.width!=width:piece=piece.resize((width,h),Image.Resampling.LANCZOS)
   page.paste(piece,(offset+j*(width+gap),y+51))
 y+=h+51
page.save(root/'道路与远山.jpg',quality=97,subsampling=0)
