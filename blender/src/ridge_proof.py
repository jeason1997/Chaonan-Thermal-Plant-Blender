"""读取同一镜头的两组 4K PQ 文件，统一映射到 SDR 以便快速核对山脊细节。"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from flight_render import CACHE,JOB,FRAMES,ROOT,TEST,SIZE
from flight_check import inspect
from encode_hdr10 import read_frames,LIGHT
from save_proof_hdr import save

OUT=ROOT/'山海修订对照'
OLD=CACHE/'production/frames'
FRAME='2191.png'

def display(path):
    rgb,_=next(read_frames([path],SIZE))
    im=Image.new('RGB',SIZE)
    for y in range(0,2160,90):
        area=LIGHT[rgb[y:y+90]]@np.array([[1.6605,-.5876,-.0729],[-.1246,1.1329,-.0083],[-.0182,-.1006,1.1187]]).T
        area=np.maximum(0.,area)
        pixels=np.clip((area/(area+110.))**(1/2.2)*1.09,0.,1.)
        im.paste(Image.fromarray(np.rint(pixels*255).astype('u1')),(0,y))
    return im

def compare():
    OUT.mkdir(exist_ok=True)
    board=Image.new('RGB',(1600,904),'#101924')
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('msyh.ttc',24)
    for j,(folder,name) in enumerate([(OLD,'原版'),(FRAMES,'修订版')]):
        src=folder/FRAME
        frame=display(src)
        frame.save(OUT/f'阵雨_{name}_4K.png',compress_level=2)
        draw.text((18,j*452+8),name+'     /     01:13     ·     14:42     ·     阵雨',fill='#e3ebf1',font=font)
        board.paste(frame.crop((120,90,3320,890)).resize((1600,400),Image.Resampling.LANCZOS),(0,j*452+52))
        if j:save(src,OUT/'阵雨_修订版_4K_HDR.png')
    board.save(OUT/'阵雨山脊_上下对照.jpg',quality=96,subsampling=0)

def shots():
    for i in sorted(TEST):
        if (FRAMES/f'{i:04}.png').is_file():
            print(inspect(i,False),flush=True)
    if not (OUT/'阵雨_修订版_4K.png').exists():return
    page="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>潮南 · 雨中山脊</title>
<style>
body{max-width:1450px;margin:auto;background:#111921;color:#edf2f4;font:16px/1.6 system-ui;padding:3vw}
h1{margin:0;font-size:clamp(25px,4vw,35px)}p,figcaption{color:#b7cad8}strong{color:#92d9cd}
main{position:relative;width:100%;aspect-ratio:16/9;overflow:hidden;background:#1c2832;touch-action:none;cursor:ew-resize;--s:45%}
main img{position:absolute;width:100%;top:0;left:0}main.zoom{aspect-ratio:3.8}
main.zoom img{width:120%;top:-15%;left:-4%}main img+img{clip-path:inset(0 0 0 var(--s))}
main.zoom img+img{clip-path:inset(0 0 0 calc((var(--s) + 4%) / 1.2))}
main i{position:absolute;left:var(--s);height:100%;border-left:2px solid white;box-shadow:0 0 8px #0008}
nav{display:flex;align-items:center;gap:13px;margin:13px 0;flex-wrap:wrap}
input{flex:1;min-width:90px;accent-color:#92d9cd}button{cursor:pointer;color:white;background:#324854;border:none;border-radius:6px;padding:7px 13px}
a{color:#99d9f4;text-decoration:none}aside{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr));gap:20px}
figure{margin:0}aside img{width:100%}
</style>
<h1>雨中的山脊</h1><p>01:13　·　第 2191 帧　·　场景时间 14:42　·　4K　·　8 次采样</p>
<main class="zoom"><img src="阵雨_原版_4K.png" alt="原版"><img src="阵雨_修订版_4K.png" alt="修订版"><i></i></main>
<nav><strong>原版</strong><input type="range" min="0" max="100" value="45" aria-label="原版占比"><strong>修订版</strong><button>切换全景和局部</button></nav>
<p>左右拖动分界线查看同一位置。两侧相机、时刻、天气、曝光、采样与 SDR 映射均相同。</p>
<nav><a href="阵雨_原版_4K.png">原版 4K</a><a href="阵雨_修订版_4K.png">修订版 4K</a><a href="阵雨_修订版_4K_HDR.png">修订版 4K HDR</a></nav>
<h2>航线检查</h2><aside>"""
    for i in sorted(TEST):
        img=JOB/f'view_{i:04}.jpg'
        if not img.is_file():continue
        src='../'+img.relative_to(ROOT).as_posix()
        t=(i-1)//30
        page+=f'<figure><a href="{src}"><img src="{src}" alt="第 {i} 帧"></a><figcaption>{t//60:02}:{t%60:02}　·　第 {i} 帧</figcaption></figure>'
    page+="""</aside><script>
let m=document.querySelector('main'),r=document.querySelector('input');
r.oninput=()=>m.style.setProperty('--s',r.value+'%');
function show(e){let b=m.getBoundingClientRect();r.value=(e.clientX-b.left)/b.width*100;r.oninput()}
m.onpointerdown=e=>{m.setPointerCapture(e.pointerId);show(e)};
m.onpointermove=e=>{if(m.hasPointerCapture(e.pointerId))show(e)};
document.querySelector('button').onclick=()=>m.classList.toggle('zoom');
</script></html>"""
    (OUT/'山脊对照.html').write_text(page,'utf8')

if __name__=='__main__':
    if '--views' not in sys.argv:compare()
    shots()
