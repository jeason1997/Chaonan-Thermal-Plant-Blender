'use strict';
// 触摸单独追踪每根手指。转向、升降、摇杆互不夺取对方的指针。
window.installTouch=function installTouch({canvas,rotate,move,zoom,begin}){
  const $=key=>document.getElementById(key);
  if(!navigator.maxTouchPoints||$('touchFlight'))return;
  const ui=$('overlay');
  const area=document.createElement('div');
  area.id='touchFlight';
  area.innerHTML=`
    <div id="touchStick" role="group" aria-label="移动摇杆，推至外圈加速">
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <path d="M44 15 50 10 56 15M44 21 50 16 56 21"/>
        <path d="M15 44 10 50 15 56M44 85 50 90 56 85M85 44 90 50 85 56"/>
      </svg>
      <i id="touchThumb"></i>
    </div>
    <div id="touchLift" role="group" aria-label="高度控制">
      <button type="button" aria-label="按住上升"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 4h14M6 14l6-6 6 6M12 8v12"/></svg></button>
      <button type="button" aria-label="按住下降"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 20h14M6 10l6 6 6-6M12 16V4"/></svg></button>
    </div>`;
  ui.append(area);
  // 混合输入设备以实际使用的方式切换控件，避免触屏笔记本常驻摇杆。
  const coarse=matchMedia('(pointer: coarse), (hover: none)');
  area.hidden=!coarse.matches;
  coarse.addEventListener('change',()=>{reset();area.hidden=!coarse.matches});
  window.addEventListener('pointerdown',e=>{
    if(e.pointerType==='touch')area.hidden=false;
    else if(e.pointerType==='mouse'&&!coarse.matches&&!area.contains(e.target)){
      if(!area.hidden)reset();
      area.hidden=true;
    }
  },true);
  const stick=$('touchStick'),thumb=$('touchThumb'),[ascend,descend]=$('touchLift').children;
  const active=new Map(),fingers=new Map();
  let forward=0,right=0,boost=false;
  function sync(){
    const up=active.has(ascend),down=active.has(descend);
    ascend.classList.toggle('held',up);descend.classList.toggle('held',down);
    stick.classList.toggle('held',active.has(stick));
    stick.classList.toggle('boost',boost);
    move(forward,right,Number(up)-Number(down),boost);
  }
  function center(){
    forward=right=0;boost=false;thumb.style.transform='';
  }
  function steer(e){
    const r=stick.getBoundingClientRect();
    const x=e.clientX-r.left-r.width*.5,y=e.clientY-r.top-r.height*.5;
    const d=Math.hypot(x,y),radius=r.width*.34,length=Math.min(d,radius);
    const gain=Math.max(0,(length/radius-.1)/.9);
    right=x/(d||1)*gain;forward=-y/(d||1)*gain;
    // 边缘加速带回差，手指停在阈值附近时速度不会来回跳。
    boost=d>r.width*(boost?.36:.43);
    thumb.style.transform='translate('+x/(d||1)*length+'px,'+y/(d||1)*length+'px)';
    sync();
  }
  function capture(node,e){
    if(e.cancelable)e.preventDefault();
    try{node.setPointerCapture(e.pointerId)}catch{}
  }
  for(const node of [stick,ascend,descend]){
    node.addEventListener('pointerdown',e=>{
      if(active.has(node))return;
      capture(node,e);active.set(node,e.pointerId);
      if(node===stick)steer(e);else sync();
    });
    node.addEventListener('contextmenu',e=>e.preventDefault());
  }
  stick.addEventListener('pointermove',e=>{if(e.pointerId===active.get(stick))steer(e)});
  function release(e){
    for(const [node,id] of active){
      if(id!==e.pointerId)continue;
      active.delete(node);
      if(node===stick)center();
      sync();
    }
    fingers.delete(e.pointerId);
  }
  for(const name of ['pointerup','pointercancel','lostpointercapture'])document.addEventListener(name,release,true);
  function reset(){
    active.clear();fingers.clear();center();sync();
  }
  for(const name of ['blur','pagehide','orientationchange','resize'])window.addEventListener(name,reset);
  document.addEventListener('visibilitychange',reset);
  // 手机端用两个触点间距的相对变化缩放，结束后可继续单指旋转。
  function distance(){
    const [a,b]=fingers.values();return Math.hypot(a.x-b.x,a.y-b.y);
  }
  function onCanvas(e){
    if(e.pointerType!=='touch')return;
    e.stopImmediatePropagation();
    if(e.cancelable)e.preventDefault();
    const id=e.pointerId;
    if(e.type==='pointerdown'){
      if(fingers.size>=2)return;
      begin();
      capture(canvas,e);fingers.set(id,{x:e.clientX,y:e.clientY});
      return;
    }
    if(e.type!=='pointermove'||!fingers.has(id))return;
    const p=fingers.get(id),dx=e.clientX-p.x,dy=e.clientY-p.y;
    const old=fingers.size===2?distance():0;
    p.x=e.clientX;p.y=e.clientY;
    if(fingers.size===2){
      const next=distance();
      if(old>12&&next>12&&zoom)zoom(next/old);
    }else{
      // 只加快单指转向，双指缩放、摇杆和鼠标保留原来的响应。
      const k=1.6*Math.min(2.3,Math.max(1,1000/canvas.clientWidth));
      rotate(dx*k,dy*k);
    }
  }
  for(const name of ['pointerdown','pointermove','pointerup','pointercancel'])canvas.addEventListener(name,onCanvas,{capture:true,passive:false});
  for(const name of ['gesturestart','gesturechange','gestureend'])canvas.addEventListener(name,e=>e.preventDefault(),{passive:false});
  ui.addEventListener('reset-stick',reset);
};
