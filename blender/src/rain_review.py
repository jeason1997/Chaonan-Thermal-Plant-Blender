"""验证同机位控制参数，输出离线审片页与原像素对照条。"""
from pathlib import Path
import json
import struct
from PIL import Image

OUT=Path(__file__).resolve().parents[1]/'雨后实拍机位'
KEYS=('清晨厂道','蓝调内街')
PAIRS=('原版','只改湿路')
def compare():
    for name in KEYS:
        info=[json.loads((OUT/f'{name}_{ver}.json').read_text('utf8')) for ver in PAIRS]
        assert info[0]==info[1],f'{name} 的对照条件不一致'
        for version in PAIRS:
            for suffix in ['','_HDR']:
                file=OUT/f'{name}_{version}{suffix}.png'
                with file.open('rb') as fp:
                    head=fp.read(200)
                    assert struct.unpack('>IIBB',head[16:26])==(3840,2160,16,2),file
                    if suffix:assert b'cICP'+bytes([9,16,0,1]) in head and b'cLLI' in head and b'mDCV' in head
                with Image.open(file) as im:im.verify()
        print(name,'相机、时间、天气、曝光、光线反弹和采样设置一致，4K PNG 校验通过')
    # 审片条中每个点都取自原尺寸渲染像素，不作缩放、插帧、锐化或色调修改。
    for name,label,x,y,w,h in (
        ('清晨厂道','厂道反光',2920,1420,920,730),
        ('蓝调内街','路灯',1840,451,586,364),
        ('蓝调内街','路面倒影',2070,1376,968,652)):
        board=Image.new('RGB',(2*w+8,h),'#16202b')
        for i,ver in enumerate(PAIRS):
            with Image.open(OUT/f'{name}_{ver}.png') as im:
                board.paste(im.crop((x,y,x+w,y+h)),(i*(w+8),0))
        board.save(OUT/(label+'_左右对比.png'))
        board.save(OUT/(label+'_仅改地面对比.png'))
    (OUT/'同机位对照.html').write_text(PAGE,'utf8')
    (OUT/'原灯光与湿路对照.html').write_text(PAGE,'utf8')

PAGE="""<!doctype html><html lang="zh-CN"><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>雨后厂区 · 4K 对照</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1960px;padding:32px 4vw 52px;background:#0e141b;color:#f2f3f1;font:16px/1.6 system-ui,'Microsoft YaHei',sans-serif}header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:.4rem 2rem;margin:0 0 24px}
h1{font-size:clamp(22px,3vw,38px);letter-spacing:.04em;margin:0}small{color:#a2c9c6;font-variant-numeric:tabular-nums}section{margin:20px 0 38px;border-top:1px solid #34404a}
nav,.controls,footer{display:flex;align-items:center;gap:10px 20px;flex-wrap:wrap}nav{margin:18px 0;justify-content:space-between}h2{margin:0;font-size:20px}a{color:#a2e7dd;text-underline-offset:4px}
button{border:1px solid #384551;border-radius:5px;padding:7px 14px;background:#1c252f;color:inherit;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#c0eae3;color:#0b2526}
.stage{position:relative;aspect-ratio:16/9;isolation:isolate;background:#202a36;overflow:hidden;user-select:none;cursor:ew-resize;touch-action:pan-y}
.stage img{display:block;position:absolute;left:0;top:0;width:100%;max-width:none;pointer-events:none}
.after{position:absolute;inset:0;clip-path:inset(0 0 0 var(--split))}
.rule{position:absolute;background:white;top:0;bottom:0;left:var(--split);width:2px;box-shadow:0 0 4px #0009;transform:translateX(-50%)}
.rule:after{content:'‹  ›';position:absolute;width:45px;text-align:center;top:50%;left:1px;transform:translate(-50%,-50%);color:#0b2228;border-radius:25px;background:white;font-weight:bold;font-size:18px;line-height:38px}
.controls{margin:12px 0;font-size:14px}input{flex:1;min-width:70px;accent-color:#a2e7dd}footer{font-size:14px}
p{color:#a4b0c1;font-size:14px;margin:10px 0}strong{font-weight:500;font-size:15px;color:#a6e2df}nav div{display:flex;flex-wrap:wrap;gap:8px} @media(max-width:720px){body{padding-top:16px}.stage{aspect-ratio:1.45}.controls{gap:7px}button{font-size:13px}.rule:after{width:32px;line-height:28px}}
</style>
<header><h1>雨后厂区　原灯光与湿路对照</h1><small>3840 × 2160　/　Cycles　/　48 次采样</small></header>
<p>左侧为原版，右侧只改地面材质。两侧的灯具、光源、光晕、相机、曝光和天气完全一致。拖动分隔线比较，选择局部按钮放大查看。页面显示 sRGB，原始 HDR 文件可单独打开。</p>
<main></main><script>
const shots=[
 ['蓝调内街','0:08　18:48　蓝调时刻','湿度 0.90　云量 0.22　雾量 0.17',[['灯头',2150,640,916],['路面倒影',2540,1680,1230]]],
 ['清晨厂道','0:05　07:06　雨后清晨','湿度 0.78　云量 0.19　雾量 0.17',[['厂道反光',3365,1760,1220]]]
];
for(const [name,title,weather,areas] of shots){
 const section=document.createElement('section');
 document.querySelector('main').append(section);
 section.innerHTML='<nav><h2>'+title+'</h2><strong>'+weather+'</strong><div></div></nav>'+
 '<div class="stage" style="--split:50%"><img alt="原版"><div class="after"><img alt="只改湿路"></div><div class="rule"></div></div>'+
 '<div class="controls"><span>原版</span><input aria-label="调整原版显示比例" type="range" min="0" max="100" value="50" step=".1"><span>只改湿路</span></div><footer></footer>';
 const st=section.querySelector('.stage'), slider=section.querySelector('input'), pics=st.querySelectorAll('img');
 const choices=[['全景',1920,1080,3840],...areas];
 let index=0;
 function slide(n){slider.value=n;st.style.setProperty('--split',slider.value+'%')}
 slider.oninput=()=>slide(slider.value);
 function drag(e){const b=st.getBoundingClientRect();slide(100*(e.clientX-b.left)/b.width)}
 st.onpointerdown=e=>{st.setPointerCapture(e.pointerId);drag(e)};
 st.onpointermove=e=>{if(st.hasPointerCapture(e.pointerId))drag(e)};
 function zoom(){
  const [,cx,cy,width]=choices[index],w=st.clientWidth,h=st.clientHeight;
  const factor=index?Math.max(w/width,h/2160):Math.min(w/3840,h/2160);
  function pos(length,total,c){return total<=length?(length-total)/2:Math.min(0,Math.max(length-total,length/2-c*factor))}
  pics.forEach(p=>{p.style.width=3840*factor+'px';p.style.left=pos(w,3840*factor,cx)+'px';p.style.top=pos(h,2160*factor,cy)+'px'});
  section.querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',String(index===i)));
 }
 choices.forEach(([label],i)=>{let b=document.createElement('button');b.textContent=label;b.onclick=()=>{index=i;slide(50);zoom()};section.querySelector('nav div').append(b)});
 ['原版','只改湿路'].forEach((ver,i)=>{
  const file=name+'_'+ver;
  pics[i].src=file+'.png';
  for(const ext of ['','_HDR']){
   let a=document.createElement('a');a.href=file+ext+'.png';a.textContent=ver+(ext?' HDR':' 4K');section.querySelector('footer').append(a)
  }
 });
 let a=document.createElement('a');a.href=name+'_只改湿路.blend';a.textContent='原灯光湿路版 Blender 工程';section.querySelector('footer').append(a);
 new ResizeObserver(zoom).observe(st);zoom();
}
</script></html>"""

if __name__=='__main__':compare()
