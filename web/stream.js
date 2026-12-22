'use strict';
// 文件版按脚本装入小块，局域网版优先让工作线程下载、解压并移交可转移缓冲。
// 首屏仅等待厂区的主体网格。其余批次根据当前镜头重排，受驻留预算约束。
window.AssetStream=function(engine,blocks,redraw,report){
 const mobile=window.CN_MOBILE,safe=window.CN_SAFE;
 const local=location.protocol==='file:',revision=encodeURIComponent(window.CN_VERSION?.id||'');
 const limit=(safe?23:mobile?46:248)*1048576;
 const list=CN_MAP.map(([name,nv,ni,size,rows,tier],id)=>({
   id,nv,ni,size,tier,bytes:12*nv+4*ni,boxes:rows.map(r=>r.slice(7,13)),
   url:new URL('assets/'+name+'?v='+revision,document.baseURI).href
 }));
 const base=list.filter(r=>r.tier===0),mountains=list.filter(r=>r.tier===7);
 const resident=new Set(),failed=new Map(),stat={limit,loaded:0,target:base.length,base:base.length,bytes:0,peak:0,downloads:0,removed:0,errors:0,busy:true,finished:false};
 let worker=null,working=false,stopped=false,plan=[],wanted=new Set(),previous=null,nextPlan=0,updated=0;
 if(!local&&window.Worker)try{worker=new Worker('decoder.js?v='+revision)}catch{}
 function stop(){stopped=true;worker?.terminate()}
 function readLocal(m){
   return new Promise((resolve,reject)=>{
     let tag=document.createElement('script'),data=null;
     const finish=()=>{tag.remove();delete window.CN_SECTOR};
     window.CN_SECTOR=(id,text)=>{if(m.id===id)data=text};
     tag.src=m.url;
     tag.onerror=()=>{finish();reject(Error('缺少分块 '+m.id))};
     tag.onload=()=>{finish();if(data)resolve(data);else reject(Error('场景分块版本不符'))};
     document.head.appendChild(tag);
   });
 }
 async function read(m){
   if(local)return unpackSector(m,await readLocal(m));
   if(!worker)return downloadSector(m);
   return new Promise((resolve,reject)=>{
     worker.onmessage=e=>e.data.error?reject(Error(e.data.error)):resolve(e.data);
     worker.onerror=e=>{
       e.preventDefault();worker.terminate();worker=null;
       downloadSector(m).then(resolve,reject);
     };
     const {id,nv,ni,size,url}=m;worker.postMessage({id,nv,ni,size,url});
   });
 }
 function remove(id){
   if(!resident.delete(id))return;
   engine.remove(id);blocks[id]=false;
   stat.bytes-=list[id].bytes;stat.removed++;stat.loaded=resident.size;
 }
 function upload(m,data){
   if(stopped||resident.has(m.id))return;
   if(stat.bytes+m.bytes>limit){
     for(const id of resident){
       if(!wanted.has(id))remove(id);
       if(stat.bytes+m.bytes<=limit)break;
     }
   }
   if(stat.bytes+m.bytes>limit)throw Error('超出场景驻留预算');
   engine.add(data);resident.add(m.id);blocks[m.id]=true;
   stat.bytes+=m.bytes;stat.peak=Math.max(stat.peak,stat.bytes);
   stat.downloads++;stat.loaded=resident.size;
 }
 async function start(progress){
   if(!window.DecompressionStream)throw Error('此浏览器缺少解压支持，请升级系统或使用新版浏览器');
   if(!base.length)throw Error('缺少首屏数据，请更新完整的网页文件夹');
   for(let i=0;i<base.length;i++){
     const m=base[i];
     let data;try{data=await read(m)}catch{data=await read(m)}
     upload(m,data);progress(i+1,base.length);
   }
 }
 function priority(m,f){
   const {eye,front}=f;
   if(m.tier===0)return -1e8;
   if(m.tier===8)return -1e7;
   if(m.tier===1)return -1e6;
   if(mobile&&(m.tier===6||m.tier===7))return Infinity;
   if(m.tier===7)return 750;
   const cost=[0,0,0,32,143,298,335];
   const factor=[0,0,.46,.88,1.69,3.2,1.9];
   const reach=mobile?[0,0,4400,970,270,95,0]:[0,0,18000,4600,1700,740,540];
   let best=Infinity;
   for(const [x,y,z,X,Y,Z] of m.boxes){
     const dx=Math.max(0,x-eye[0],eye[0]-X),dy=Math.max(0,y-eye[1],eye[1]-Y),dz=Math.max(0,z-eye[2],eye[2]-Z);
     const distance=Math.hypot(dx,dy,dz);
     if(distance>reach[m.tier])continue;
     const cx=(x+X)*.5-eye[0],cy=(y+Y)*.5-eye[1],cz=(z+Z)*.5-eye[2];
     const r=.5*Math.hypot(X-x,Y-y,Z-z);
     const cos=(cx*front[0]+cy*front[1]+cz*front[2]+r)/(Math.hypot(cx,cy,cz)+.01);
     const off=Math.max(0,.81-cos);
     const score=cost[m.tier]+distance*factor[m.tier]+off*(Math.min(distance,420)+56);
     best=Math.min(best,score);
   }
   return best-(resident.has(m.id)?14:0);
 }
 function update(f){
   const now=performance.now();
   if(stopped||now<nextPlan)return;
   if(previous&&Math.hypot(...f.eye.map((x,i)=>x-previous.eye[i]))<7&&Math.hypot(...f.front.map((x,i)=>x-previous.front[i]))<.105)return;
   previous={eye:f.eye.slice(),front:f.front.slice()};
   nextPlan=now+(mobile?180:140);
   clearTimeout(update.timer);update.timer=setTimeout(redraw,mobile?205:165);
   for(const m of list)m.rank=priority(m,f);
   const sorted=list.filter(m=>Number.isFinite(m.rank)&&!failed.has(m.id)).sort((a,b)=>a.rank-b.rank);
   const next=[];let bytes=0;
   for(const m of sorted){
     if(bytes+m.bytes>limit)continue;
     bytes+=m.bytes;next.push(m);
   }
   plan=next;wanted=new Set(plan.map(m=>m.id));stat.target=plan.length;
   pump();
 }
 function signal(){
   const full=mountains.length&&mountains.every(m=>resident.has(m.id));
   if(full)for(const m of list)if(m.tier===8)blocks[m.id]=false;
   updated=performance.now();redraw();report(stat);
 }
 async function pump(){
   if(working||stopped||document.hidden)return;
   working=true;stat.busy=true;stat.finished=false;
   try{
     while(!stopped&&!document.hidden){
       const m=plan.find(m=>!resident.has(m.id)&&!failed.has(m.id));
       if(!m)break;
       let data;
       try{data=await read(m)}
       catch{
         await new Promise(r=>setTimeout(r,320));
         if(!wanted.has(m.id))continue;
         try{data=await read(m)}
         catch(err){failed.set(m.id,err.message);stat.errors=failed.size;console.warn('区域暂不可用',m.id,err.message);continue}
       }
       if(stopped)break;
       if(wanted.has(m.id))upload(m,data);
       data=null;
       if(performance.now()-updated>(mobile?110:85))signal();
       // 一次只解压一个分块，给合成器和触控事件留出调度时间。
       await new Promise(r=>setTimeout(r,mobile?12:1));
     }
     if(!stopped&&!document.hidden){
       for(const id of resident)if(!wanted.has(id))remove(id);
       stat.finished=true;stat.busy=false;signal();
     }
   }catch(e){stop();window.dispatchEvent(new CustomEvent('device-error',{detail:e.message}))}
   finally{working=false}
 }
 function resume(){
   if(!document.hidden){previous=null;nextPlan=0;failed.clear();stat.errors=0;redraw()}
 }
 document.addEventListener('visibilitychange',resume);
 window.addEventListener('pageshow',resume);
 window.addEventListener('online',resume);
 return {start,update,stop,stat,resume,ids:()=>[...resident]};
};
