'use strict';
(()=>{
const $=s=>document.getElementById(s),all=s=>[...document.querySelectorAll(s)];
const {clip,blend}=World,mark=(s)=>'<svg aria-hidden="true" viewBox="0 0 24 24">'+s+'</svg>';
const sun='<circle cx="12" cy="12" r="4.2"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2"/>';
const cloud='<path d="M6 18a4.5 4.5 0 0 1-1-8.9 6.3 6.3 0 0 1 12 1 4 4 0 0 1 1 8z"/>';
const partial='<path d="M4 12a4 4 0 0 1 6-6M8 1v2M1 9h2m0-6 1.6 1.6M14 3l-1.5 1.5"/><path d="M8 19a4 4 0 0 1-1-7.8 5.7 5.7 0 0 1 11 .8 3.5 3.5 0 0 1 .2 7z"/>';
const paths={sliders:'M3 6h5m4 0h9M3 12h11m4 0h3M3 18h3m4 0h11M8 4h4v4H8zM14 10h4v4h-4zM6 16h4v4H6z',
full:'M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5',close:'M6 6l12 12M6 18 18 6',
play:'M6 4v16l14-8z',pause:'M8 5v14M16 5v14',alt:'M4 20h16M12 16V3m-5 5 5-5 5 5M4 16h2m12 0h2',
kbd:'M2 5h20v14H2zM6 9h.2m3.8 0h.2m3.8 0h.2M18 9h.2M6 12h.2m3.8 0h.2m3.8 0h.2M18 12h.2M8 15h8',
road:'M9 4 4 21m11-17 5 17M12 5v3m0 3v3m0 3v4',bay:'M2 15q2 3 5 0 2 3 5 0 2 3 5 0 2 3 5 0M2 20q2 3 5 0 2 3 5 0 2 3 5 0 2 3 5 0M7 11a5 5 0 0 1 10 0',
city:'M2 21h20M4 21V9h6V3h9v18M10 9v12m4-13h1m-1 4h1m-1 4h1',
plant:'M3 20V9l6 4V9l6 4 1-10h3l2 17zM7 16h1m4 0h1',
fog:'M2 8h20M6 4h11M3 12h13m3 0h2M4 16h3m3 0h12M6 20h12',
plane:'M21 3 3 10l7 3 4 7zM10 13 21 3'};
const icons={sun,partial,cloud,wet:partial+'<path d="M7 22h10"/>',rain:'<g transform="translate(0 -3)">'+cloud+'</g><path d="m8 18-1 3m6-3-1 4m6-4-1 3"/>',
 eye:'<path d="M2 12Q12 -3 22 12 12 27 2 12Z"/><circle cx="12" cy="12" r="3"/>'};
const icon=name=>mark(icons[name]||'<path d="'+paths[name]+'"/>');
all('[data-icon]').forEach(e=>e.innerHTML=icon(e.dataset.icon));
let canvas=$('scene'),engine,toastTimer,ready=false;
const params=new URLSearchParams(location.search),media=matchMedia('(dynamic-range: high)');
// 设备预算与输入方式分开判断，含用桌面 UA 的 iPad 和外接鼠标的手机。
const isPhone=!!navigator.userAgentData?.mobile||/iPhone|iPod|iPad|Android|Mobile/i.test(navigator.userAgent)||
 (navigator.maxTouchPoints>1&&/Mac/.test(navigator.platform))||
 (navigator.maxTouchPoints>0&&matchMedia('(pointer: coarse) and (hover: none)').matches&&Math.min(window.screen.width,window.screen.height)<800);
const mobile=window.CN_MOBILE=isPhone||params.has('mobile')||params.has('safe');
const safe=window.CN_SAFE=params.has('safe');
let stream=null,stick=[0,0,0,false],broken=false;
let fallback=safe?'safe':params.has('compat')?'compat':'';
if(safe)$('quality').value='eco';
if(fallback){
 $('memory').textContent='返回自动模式';$('memory').href='index.html';
}
const points=window.CN_SCENE?.views||{};
const views=[
 ['全景','plane',[-165,-92,89,24,-12,24]],
 ['街道','road',CN_PATH[0].slice(0,6)],
 ['厂区','plant',CN_PATH[144].slice(0,6)],
 ['村庄','city',[-838,93,38,8,-12,30]],
 ['海岸','bay',[1202,-280,45,57,-8,35]],
 // 与统一工程中的「观察 · 城南」使用同一米制机位、方向和水平焦距。
 ['城南','sun',points['城南']||[-74,-151,24,55.657946,12.436075,26]]
];
const fields=['cloud','rain','haze','wet'],presets=[
 ['晴天','sun',.08,0,.07,0],['多云','partial',.45,0,.15,.03],['阴天','cloud',.92,0,.42,.05],
 ['雨后','wet',.19,0,.17,.78],['降雨','rain',.99,.73,.49,1],['浓雾','fog',.84,0,1,.36]];
let pose=views[0][2].slice(),time=7.1,weather=presets[3].slice(2),cycle=false,route=false,play=false,cursor=0,active=0;
const afternoon=[.16,0,.078,.028],motion=World.atmosphere(window.CN_SCENE?.motion);
const initial=window.CN_SCENE?.manual;
if(initial){
 time=initial.hour;weather=[initial.cloud,initial.rain,initial.haze,initial.wet];
 $('followWeather').checked=false;
}
let count=0,last=0,dirty=true,tickTime=0,update=0,frames=0,drag=null,pressed=new Set(),routeLamp=1,routeEV=0;
const pad=x=>String(x).padStart(2,'0'),hm=m=>pad(Math.floor(m/60))+':'+pad(Math.floor(m%60));
const redraw=()=>{count=0;dirty=true};
function toast(text){clearTimeout(toastTimer);$('notice').textContent=text;$('notice').classList.add('on');toastTimer=setTimeout(()=>$('notice').classList.remove('on'),2300)}
function panel(id){
 $('overlay').classList.toggle('has-pop',!!id);
 if(id)$('overlay').dispatchEvent(new Event('reset-stick'));
 all('.pop').forEach(e=>e.hidden=e.id!==id);
 all('[data-panel]').forEach(e=>e.setAttribute('aria-expanded',e.dataset.panel===id));
}
all('[data-panel]').forEach(e=>e.onclick=()=>panel($(e.dataset.panel).hidden?e.dataset.panel:''));
all('[data-close]').forEach(e=>e.onclick=()=>panel(''));
panel(innerWidth<=850||innerHeight<550?'':'weather');
const display=installDisplay({panel,redraw,toast});
function showRange(id,label){
 const e=$(id);e.style.setProperty('--pct',100*(+e.value-Number(e.min))/(Number(e.max||100)-Number(e.min))+'%');
 if(label!=null)e.nextElementSibling.textContent=label;
}
function clock(){
 const m=Math.round(time*60)%1440;
 $('clock').textContent=hm(m);
 if(document.activeElement!==$('time'))$('time').value=hm(m);
 $('hour').value=m;
 $('sunny').setAttribute('aria-pressed',String(m===1020&&weather.every((x,i)=>Math.abs(afternoon[i]-x)<.005)));
}
function weatherUI(){
 clock();
 fields.forEach((id,i)=>{$(id).value=Math.round(100*weather[i]);showRange(id,$(id).value+'%')});
 const sel=presets.findIndex(p=>weather.every((x,i)=>Math.abs(p[i+2]-x)<.005));
 [...$('presets').children].forEach((e,i)=>e.classList.toggle('active',sel===i));
 document.querySelector('.actions i').innerHTML=icon(presets[sel]?.[1]||(weather[1]>.05?'rain':weather[0]>.7?'cloud':'partial'));
}
function changeCycle(enable){
 cycle=enable;$('cycle').classList.toggle('on',cycle);$('cycle').innerHTML=icon(cycle?'pause':'play')+'昼夜';
}
function choose(i){
 active=i;[...$('views').children].forEach((e,j)=>e.classList.toggle('active',j===active));
}
function routeUI(){
 $('tourBar').hidden=!route;$('overlay').classList.toggle('has-tour',route);
 $('tour').innerHTML=icon(play?'pause':'play')+(play?'暂停':route?'继续':'航线');
}
function leave(){
 if(route){route=play=false;routeUI();redraw()}
}
function manual(){leave();if(active!==-1)choose(-1);redraw()}
function go(i){leave();pressed.clear();pose=views[i][2].slice();choose(i);redraw()}
const sensitivity=$('sensitivity');
try{
 const saved=Number(localStorage.getItem('cn.viewer.turn'));
 if(saved>=50&&saved<=200)sensitivity.value=String(saved);
}catch{}
sensitivity.oninput=()=>showRange('sensitivity',sensitivity.value+'%');
sensitivity.onchange=()=>{try{localStorage.setItem('cn.viewer.turn',sensitivity.value)}catch{}};
sensitivity.oninput();
function rotate(x,y){
 if(!x&&!y)return;manual();
 const gain=2.5/pose[5]*(sensitivity.valueAsNumber/100);
 pose[3]-=x*gain;pose[4]=clip(pose[4]-y*gain,-89.5,89.5);
}
function holdWeather(){
 $('followWeather').checked=false;routeLamp=1;routeEV=0;
}
function setTime(t){holdWeather();changeCycle(false);time=(t%24+24)%24;clock();redraw()}
function setWeather(i){holdWeather();weather=presets[i].slice(2);weatherUI();redraw()}
function routeAt(t){
 cursor=clip(t,0,150);const i=Math.min(Math.floor(cursor*4),599);
 const p=blend(CN_PATH[i],CN_PATH[i+1],cursor*4-i);
 pose=p.slice(0,6);
 if($('followWeather').checked){
  time=(p[6]%24+24)%24;weather=[p[7],p[12],p[8],p[9]].map(x=>clip(x));
  routeLamp=p[10];routeEV=p[11];weatherUI();
 }
 $('seek').value=cursor;showRange('seek');$('position').textContent=hm(cursor)+' / 02:30';redraw();
}
function tour(){
 if($('followWeather').checked)changeCycle(false);
 choose(-1);play=!play;
 if(!route||cursor>=150){route=true;routeAt(0)}
 routeUI();
}
function button(id,name,symbol,fn,tip){
 const b=document.createElement('button');b.innerHTML='<i>'+icon(symbol)+'</i>'+name;b.title=tip||name;b.onclick=fn;$(id).appendChild(b);return b;
}
presets.forEach(([name,s],i)=>button('presets',name,s,()=>setWeather(i)));
$('viewKeys').textContent='1 – '+views.length;
views.forEach(([name,s],i)=>button('views',name,s,()=>go(i),name+' · '+(i+1)));
const start=button('views','航线','play',tour,'播放原片航线 · 空格');start.id='tour';start.className='route';
$('seek').oninput=()=>{play=false;routeUI();routeAt(+$('seek').value)};
$('stop').onclick=leave;
$('cycle').onclick=()=>{holdWeather();changeCycle(!cycle);redraw()};
$('followWeather').onchange=()=>{
 if($('followWeather').checked){
   changeCycle(false);if(route)routeAt(cursor);
 }else holdWeather();
 redraw();
};
$('sunny').onclick=()=>{setTime(17);weather=afternoon.slice();weatherUI()};
$('time').oninput=()=>{if($('time').value)setTime($('time').valueAsNumber/3600000)};
$('time').onblur=clock;
$('hour').oninput=()=>setTime(+$('hour').value/60);
fields.forEach((id,i)=>$(id).oninput=()=>{holdWeather();weather[i]=Number($(id).value)/100;weatherUI();redraw()});
for(const [id,format] of Object.entries({
 wind:n=>n.toFixed(1)+' m/s',heading:n=>['东','东北','北','西北','西','西南','南','东南'][Math.round(n/45)%8]+' '+Math.round(n)+'°',
 steam:n=>n?Math.round(n*100)+'%':'关闭',rate:n=>n?n.toFixed(1)+'×':'暂停'
})){
 const el=$(id);el.value=motion[id];
 el.oninput=()=>{motion[id]=el.valueAsNumber;showRange(id,format(motion[id]));redraw()};
 el.oninput();
}
if(!motion.stack){$('steam').disabled=true;showRange('steam','无烟囱')}
function levels(){
 showRange('peak',$('peak').value+' nit');showRange('exposure',($('exposure').value/10).toFixed(1)+' EV');redraw();
}
for(const id of ['peak','exposure','output','quality'])$(id).oninput=levels;
$('profiler').onchange=()=>{$('stats').hidden=!$('profiler').checked;redraw()};
function screen(){displayStatus(engine,media,$('output').value,fallback)}
function zoom(factor){manual();pose[5]=clip(pose[5]*factor,14,80)}
function compass(){
 const angle=((90-pose[3])%360+360)%360,mid=Math.round(angle/5)*5;
 const names=['北','东北','东','东南','南','西南','西','西北'];
 let html='';
 for(let a=mid-55;a<=mid+55;a+=5){
  const m=(a+360)%360;
  html+='<span style="left:'+((a-angle)*3.8)+'px" class="'+(m%15?'':'major')+'">'+(m%45===0?names[m/45]:m%15===0?m:'')+'</span>';
 }
 $('ticks').innerHTML=html;$('bearing').textContent=(Math.round(angle)%360)+'°';
 $('alt').textContent=pose[2].toFixed(1);
}
function begin(){if(play){play=false;routeUI()}}
function bindControls(){
 const lock=()=>document.pointerLockElement===canvas;
 canvas.oncontextmenu=e=>e.preventDefault();
 canvas.onpointerdown=e=>{
  if(lock())return;canvas.focus();canvas.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,total:0};begin();
 };
 canvas.onpointermove=e=>{
  if(!drag||lock()||e.pointerId!==drag.id)return;
  let x=e.clientX-drag.x,y=e.clientY-drag.y;
  drag.x=e.clientX;drag.y=e.clientY;drag.total+=Math.hypot(x,y);
  if(drag.total>2)rotate(x,y);
 };
 canvas.onpointerup=async e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const click=drag.total<=2&&e.button===0&&e.pointerType==='mouse';drag=null;
  if(click){try{await canvas.requestPointerLock()}catch{toast('按住鼠标拖动即可转向')}}
 };
 canvas.onpointercancel=()=>drag=null;
 document.onmousemove=e=>{if(lock())rotate(e.movementX,e.movementY)};
 document.onpointerlockchange=()=>{pressed.clear();drag=null;if(lock()){manual();toast('鼠标已锁定 · 按 Esc 释放')}};
 canvas.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0012))};
 const motion=['KeyW','KeyS','KeyA','KeyD','KeyQ','KeyE','ShiftLeft','ShiftRight'];
 addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey)return;
  if(e.target.type==='time'||e.target.tagName==='SELECT'&&e.code==='Space')return;
  if(motion.includes(e.code)){
   e.preventDefault();pressed.add(e.code);
   if(e.code.startsWith('Key')){canvas.focus();manual()}return;
  }
  if(e.repeat)return;
  if(/^Digit[1-9]$/.test(e.code)&&Number(e.code.slice(-1))<=views.length){go(Number(e.code.slice(-1))-1);return}
  const command={Space:tour,KeyF:$('full').onclick,KeyR:()=>go(0),KeyH:$('hide').onclick,Escape:display.cancel}[e.code];
  if(command){e.preventDefault();command()}
 });
 addEventListener('keyup',e=>pressed.delete(e.code));
 addEventListener('blur',()=>{pressed.clear();drag=null});
 document.addEventListener('visibilitychange',()=>{last=0;pressed.clear();redraw()});
 addEventListener('resize',redraw);
 addEventListener('focus',redraw);
 addEventListener('display-fallback',redraw);
 media.addEventListener('change',redraw);
}
function move(dt){
 const held=k=>Number(pressed.has('Key'+k)),x=held('W')-held('S')+stick[0],y=held('D')-held('A')+stick[1],z=held('E')-held('Q')+stick[2];
 if(!x&&!y&&!z)return;
 const {front,right}=World.view(pose);
 const v=+$('pace').value*dt*(stick[3]||pressed.has('ShiftLeft')||pressed.has('ShiftRight')?4:1)/Math.max(1,Math.hypot(x,y,z));
 for(let i=0;i<3;i++)pose[i]+=v*(x*front[i]+y*right[i]+(i===2?z:0));
 pose[2]=clip(pose[2],.58,3500);manual();
}
function radical(i,b){let f=1,s=0;while(i){f/=b;s+=f*(i%b);i=Math.floor(i/b)}return s}
function tick(now){
 if(broken)return;
 if(document.hidden){requestAnimationFrame(tick);return}
 const dt=last?Math.min(.1,(now-last)*.001):0;last=now;
 motion.advance(dt);
 if(pressed.size||stick[0]||stick[1]||stick[2])move(dt);
 if(play){routeAt(cursor+dt);if(cursor===150){play=false;routeUI()}}
 if(cycle){time=(time+dt*.1)%24;clock();redraw()}
 const quality=mobile?{ultra:[1,1680,9,.68],high:[.95,1380,6,.83],balanced:[.82,1170,4,1],eco:[.72,920,1,1.25]}:
   {ultra:[1.4,3840,24,.5],high:[1,2880,12,.77],balanced:[.92,1920,6,1],eco:[.78,1280,1,1.55]};
 const [scale,maxWidth,limit,lod]=quality[$('quality').value];
 const factor=Math.min(devicePixelRatio*scale,maxWidth/Math.max(innerWidth,innerHeight),Math.sqrt(maxWidth*maxWidth*.625/(innerWidth*innerHeight)));
 const width=Math.max(2,Math.round(innerWidth*factor)),height=Math.max(2,Math.round(innerHeight*factor));
 if(width!==canvas.width||height!==canvas.height){canvas.width=width;canvas.height=height;redraw()}
 const rain=weather[1],maxSamples=engine.reverse?limit:1;
 const animated=motion.rate>0&&(rain||motion.wind||motion.steam||motion.pulse&&(time<6.4||time>17.6));
 if(!dirty&&count>=maxSamples&&(!animated||now-tickTime<31)){
  requestAnimationFrame(tick);return;
 }
 const hx=18/pose[5]*Math.min(1,Math.sqrt(width/height)),j=count%maxSamples;
 const view=World.view(pose);
 const f={...view,...World.sky(time,weather[0],weather[2],weather[3],rain),...motion.sample(view.right),width,height,near:.055,far:26000,hx,hy:hx*height/width,lod,mode:$('output').value,peak:+$('peak').value,exposure:$('exposure').value/10,history:Math.min(animated?(rain?.46:.78):1,count/(count+1)),jitter:j?[radical(j,2)-.5,radical(j,3)-.5]:[0,0]};
 f.night*=routeLamp;f.exposure+=routeEV*.22;
 stream.update(f);
 f.vp=World.projection(f,!!engine.reverse);f.calls=World.select(f);
 if(engine.draw(f)!==false){
  if(dirty){compass();screen()}
  dirty=false;count++;frames++;tickTime=now;
  if(now-update>500||count===maxSamples){
   if(!$('stats').hidden)$('stats').textContent=width+' × '+height+'  '+(count===maxSamples&&!animated?'静止':Math.round(frames*1000/(now-update))+' FPS')+'\n'+pose.slice(0,3).map(x=>x.toFixed(1)).join('   ')+' m\n模型 '+((engine.residentBytes??stream.stat.bytes)/1048576).toFixed(1)+' MiB · '+stream.stat.loaded+' 块';
   update=now;frames=0;
  }
  if(!ready){$('loading').classList.add('hidden');$('loading').hidden=true;ready=true;performance.mark('factory-visible')}
 }
 requestAnimationFrame(tick);
}
function fail(msg){
 broken=true;stream?.stop();
 console.error(msg);$('loading').hidden=false;$('loading').classList.remove('hidden');
 $('loadText').textContent=String(msg).slice(0,160);$('retry').hidden=false;
 $('retry').textContent=safe?'重新加载':'尝试省内存模式';
 $('retry').onclick=()=>{params.set('safe','1');location.search=params.toString()};
 window.webError=String(msg);
}
function loadScript(name){
 return new Promise((resolve,reject)=>{
  const tag=document.createElement('script');
  tag.src='assets/'+name+'.js?v='+encodeURIComponent(window.CN_VERSION?.id||'');
  tag.onload=()=>{tag.remove();resolve()};tag.onerror=()=>{tag.remove();reject(Error('读取场景文件失败 '+name))};
  document.head.appendChild(tag);
 })
}
// 后台分块静默更新。只有自动重试失败时才提供手动重试入口。
const retryArea=$('streaming');
retryArea.onclick=()=>{retryArea.hidden=true;stream.resume()};
function status(s){
 const hide=s.errors===0;
 if(retryArea.hidden!==hide)retryArea.hidden=hide;
}
async function init(){
 window.addEventListener('device-error',e=>fail(e.detail));
 const images={};$('loadText').textContent='正在读取表面与植被纹理';
 if(mobile)await loadScript('mobile');
 else{await Promise.all([loadScript('surfaces'),loadScript('forest')]);await loadScript('tower')}
 CN_TEXTURES.tree=CN_FOREST.atlas;
 async function decode(k){
  const a=new Image();a.src=CN_TEXTURES[k];await a.decode();images[k]=a;
 }
 const keys=Object.keys(CN_TEXTURES);
 if(mobile){for(const k of keys)await decode(k)}
 else await Promise.all(keys.map(decode));
 $('loadText').textContent='正在准备显卡与光照';
 if(!fallback&&window.isSecureContext&&navigator.gpu){
  try{engine=await makeGPU(canvas,images)}catch(e){fallback=e.message?.includes('适配器')?'adapter':'initialization';console.warn('WebGPU 不可用',e.message)}
 }
 if(!engine){
  const replacement=canvas.cloneNode(false);canvas.replaceWith(replacement);canvas=replacement;
  engine=await makeCompat(canvas,images);
 }
 $('device').textContent=(engine.reverse?'WebGPU':'WebGL 2')+' · '+(engine.software?'软件渲染':engine.info?.description||engine.info?.vendor?.toUpperCase()||engine.renderer||'图形适配器');
 if(safe)$('device').textContent+=' · 省内存';
 for(const k of keys){delete images[k];delete CN_TEXTURES[k]}
 delete CN_FOREST.atlas;
 stream=AssetStream(engine,World.blocks,redraw,status);
 await stream.start((i,n)=>{
  $('loadText').textContent='正在载入厂区主体   '+i+' / '+n;
  document.querySelector('progress').value=8+92*i/n;
 });
 bindControls();clock();weatherUI();choose(0);levels();
 window.installTouch?.({canvas,rotate,begin,move:(...v)=>{stick=v;if(v[0]||v[1]||v[2])manual()},zoom});
 const original=window.CN_VERSION?.id;
 $('reload').onclick=()=>location.reload();
 // 发布网站不轮询导出版本。只有文件、本机或私网调试使用自动同步。
 const local=location.protocol==='file:'||/^(?:localhost|\[::1\]|(?:127|10)\.\d+\.\d+\.\d+|(?:192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d+\.\d+)$/.test(location.hostname);
 if(local||params.get('watch')==='1')setInterval(()=>{
   if(document.hidden||!$('reload').hidden||!original)return;
   const script=document.createElement('script');
   script.onload=()=>{script.remove();$('reload').hidden=CN_VERSION.id===original};
   script.onerror=()=>script.remove();
   script.src='assets/version.js?rev='+Date.now();document.head.appendChild(script);
 },6000);
 window.viewer={engine,stream,go,setTime,setWeather,routeAt,redraw,get count(){return count},get pose(){return pose.slice()},get time(){return time},get weather(){return weather.slice()},get ready(){return ready}};
 if(engine.software)toast('浏览器当前未使用硬件显卡，请检查图形加速设置');
 requestAnimationFrame(tick);
}
init().catch(e=>fail(e.message||e));
})();
