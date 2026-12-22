'use strict';
// 主界面共用这套显示逻辑。根据实际能力选择全屏接口和输出路径。
window.installDisplay=({panel,redraw,toast})=>{
 const $=s=>document.getElementById(s);
 const root=document.documentElement,ui=$('overlay');
 const isApp=()=>!!navigator.standalone||matchMedia('(display-mode: standalone)').matches||matchMedia('(display-mode: fullscreen)').matches;
 const isIOS=/iPad|iPhone|iPod/.test(navigator.userAgent)||(navigator.maxTouchPoints>1&&/Mac/.test(navigator.platform));
 const inFull=()=>!!(document.fullscreenElement||document.webkitFullscreenElement||document.webkitIsFullScreen);
 const standard=root.requestFullscreen&&document.exitFullscreen&&document.fullscreenEnabled!==false;
 const request=standard?root.requestFullscreen:root.webkitRequestFullscreen||root.webkitRequestFullScreen;
 const exit=standard?document.exitFullscreen:document.webkitExitFullscreen||document.webkitCancelFullScreen;
 function refresh(){
   const full=inFull(),immersive=ui.classList.contains('immersive');
   $('full').setAttribute('aria-pressed',String(full||immersive));
   $('full').title=full?'退出全屏 F':isApp()?'切换沉浸模式 F':'全屏 F';
   $('full').setAttribute('aria-label',full?'退出全屏':'切换全屏');
   redraw();
 }
 function reset(){
   ui.classList.remove('off','immersive');
   $('reveal').hidden=true;
   refresh();
 }
 function minimal(mode){
   panel('');
   ui.classList.remove('off','immersive');ui.classList.add(mode);
   $('reveal').hidden=false;
   $('reveal').title=mode==='off'?'显示界面 H':'退出沉浸模式';
   $('reveal').setAttribute('aria-label',$('reveal').title);
   refresh();
 }
 function guide(failed){
   $('homeTip').hidden=!isIOS;
   $('fullInfo').textContent=failed?'浏览器拒绝了全屏请求。可使用沉浸模式收起场景界面，保留移动操作。':
      '当前浏览器不允许三维网页直接进入系统全屏。沉浸模式可以收起场景界面，保留移动操作。';
   panel('fullscreenHelp');
 }
 async function toggle(){
   if(ui.classList.contains('immersive')){reset();return}
   if(inFull()){
     try{await exit.call(document)}catch{toast('请使用浏览器的退出全屏操作')}
     refresh();return;
   }
   if(isApp()){minimal('immersive');return}
   if(!request||!exit||(!standard&&document.webkitFullscreenEnabled===false)){
     guide(false);return;
   }
   try{
     await request.call(root);
     if(!inFull())setTimeout(()=>{if(!inFull()&&!isApp())guide(true)},550);
     refresh();
   }catch{guide(true)}
 }
 $('full').onclick=toggle;
 $('immerse').onclick=()=>minimal('immersive');
 $('hide').onclick=()=>ui.classList.contains('off')||ui.classList.contains('immersive')?reset():minimal('off');
 $('reveal').onclick=reset;
 for(const e of ['fullscreenchange','webkitfullscreenchange'])document.addEventListener(e,refresh);
 for(const e of ['fullscreenerror','webkitfullscreenerror'])document.addEventListener(e,()=>guide(true));
 window.addEventListener('pageshow',refresh);
 refresh();
 return {cancel(){reset();panel('')}};
};
window.displayStatus=function(engine,media,preference,fallback){
 const $=s=>document.getElementById(s);
 const high=!!engine.hd&&media.matches,backend=engine.reverse?'WebGPU':'WebGL 2';
 const extended=engine.hd===2?'线性 RGBA16F':'RGBA16F';
 const secure=window.isSecureContext;
 const environment=location.protocol==='file:'?'本地文件':location.protocol==='https:'?'HTTPS':secure?'本机安全环境':'HTTP · 非安全环境';
 let reason='',action='';
 if(high){
   reason='已启用 HDR 扩展画布，峰值为显示映射目标。';
   action='系统负责把高光映射到屏幕。网页无法测量屏幕实际亮度。';
 }else if(preference==='sdr'){
   reason='已选择仅 SDR。';action='选自动 HDR / SDR 可重新检测。';
 }else if(fallback==='safe'||fallback==='compat'){
   reason=fallback==='safe'?'省内存模式使用 SDR。':'兼容模式使用 SDR。';
   action='返回自动模式后，会按连接和显示能力选择 HDR 或 SDR。';
 }else if(!secure){
   reason='局域网 HTTP 无法启用 WebGPU，当前使用 SDR。';
   action='手机需要浏览器已信任的 HTTPS 网址才能尝试 HDR。电脑可使用启动器显示的本机地址。';
 }else if(!navigator.gpu){
   reason='浏览器未提供 WebGPU，已使用 SDR。';
   action='如使用 iPhone，请检查系统和 Safari 版本。Safari 26 开始提供 WebGPU。';
 }else if(!engine.reverse){
   reason='WebGPU 初始化失败，已使用 SDR。';
   action=fallback==='adapter'?'没有可用的 WebGPU 适配器。':'图形设备或着色器初始化未通过。';
 }else if(!media.matches){
   reason='浏览器未报告 HDR 显示能力，已使用 SDR。';
   action='请检查系统显示设置。支持 HDR 视频的设备也可能只为网页提供 SDR。';
 }else{
   reason='浏览器未确认 HDR 扩展画布，已使用 SDR。';
   action='需要浏览器接受 16 位浮点画布和扩展色调映射。';
 }
 const details={badge:high?'HDR':'SDR',signal:reason,reason:action,contextInfo:environment,backendInfo:backend,rangeInfo:media.matches?'支持高动态范围':'未报告 HDR',canvasInfo:high?extended+' · HDR':'标准 SDR'};
 for(const [id,text] of Object.entries(details))if($(id).textContent!==text)$(id).textContent=text;
 $('peak').disabled=!high;
 $('peak').parentElement.style.opacity=high?'1':'.55';
 $('peak').nextElementSibling.textContent=high?$('peak').value+' nit':'—';
};
