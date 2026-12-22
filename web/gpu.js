'use strict';
// 原生 WebGPU。全程保留 RGBA16F 中间结果，显示端区分线性扩展、sRGB 扩展和标准动态范围。
window.makeGPU=async function(canvas,images){
 const adapter=await navigator.gpu?.requestAdapter({powerPreference:'high-performance'});
 if(!adapter)throw Error('系统没有提供 WebGPU 适配器');
 const dev=await adapter.requestDevice();
 let online=false;
 try{
 const ctx=canvas.getContext('webgpu');
 if(!ctx)throw Error('浏览器未提供 WebGPU 画布');
 const gpu=adapter.info||{};
 const software=gpu.isFallbackAdapter||/swiftshader|llvmpipe/i.test([gpu.description,gpu.architecture].join(' '));
 const B=GPUBufferUsage,U=GPUTextureUsage,S=GPUShaderStage;
 let failed=false;
 dev.onuncapturederror=e=>{if(online&&!failed){failed=true;console.error(e.error.message);window.dispatchEvent(new CustomEvent('device-error',{detail:e.error.message}))}};
 dev.lost.then(e=>{if(online&&e.reason!=='destroyed')window.dispatchEvent(new CustomEvent('device-error',{detail:'显卡连接中断'}))});
 dev.pushErrorScope('validation');
 function buffer(data,usage){
   const b=dev.createBuffer({size:data.byteLength,usage,mappedAtCreation:true});
   new Uint8Array(b.getMappedRange()).set(new Uint8Array(data.buffer,data.byteOffset,data.byteLength));b.unmap();return b;
 }
 function texture(keys,array=false){
   const image=images[keys[0]];
   let w=image.naturalWidth||image.width,h=image.naturalHeight||image.height;
   const levels=Math.floor(Math.log2(Math.max(w,h)))+1;
   const tex=dev.createTexture({size:[w,h,keys.length],format:'rgba8unorm',mipLevelCount:levels,usage:U.COPY_DST|U.RENDER_ATTACHMENT|U.TEXTURE_BINDING});
   const cv=document.createElement('canvas'),g=cv.getContext('2d',{alpha:keys[0]==='tree'});
   for(let m=0;m<levels;m++){
     cv.width=w;cv.height=h;g.imageSmoothingQuality='high';
     for(let j=0;j<keys.length;j++){
       g.drawImage(images[keys[j]],0,0,w,h);
       dev.queue.copyExternalImageToTexture({source:cv},{texture:tex,mipLevel:m,origin:[0,0,j]},[w,h]);
     }
     w=Math.max(1,w>>1);h=Math.max(1,h>>1);
   }
   cv.width=cv.height=1;
   return tex.createView({dimension:keys.length>1||array?'2d-array':'2d'});
 }
 function module(source){return dev.createShaderModule({code:source})}
 const main=module(CN_SHADER.scene),post=module(CN_POST);
 for(let m of [main,post]){
   const errors=(await m.getCompilationInfo()).messages.filter(q=>q.type==='error');
   if(errors.length)throw Error(errors.map(q=>q.lineNum+' '+q.message).join('\n'));
 }
 // Scene 末尾的四组向量供主视图、反射及后处理共用。
 const sceneFloats=116;
 const frame=dev.createBuffer({size:sceneFloats*4,usage:B.UNIFORM|B.COPY_DST});
 const mirror=dev.createBuffer({size:sceneFloats*4,usage:B.UNIFORM|B.COPY_DST});
 let raw=new Float32Array(World.cells.length*8);
 World.cells.forEach(c=>{raw.set([...c.origin,0,...c.span,0],c.id*8)});
 const tiles=buffer(raw,B.STORAGE);
 const grid=new Uint32Array(384*384*8),cells=new Map();
 CN_LIGHTS.forEach(([x,y,z,r,g,b,w],id)=>{
   const a=192+Math.floor(x/14),d=192+Math.floor(y/14);
   for(let u=a-2;u<=a+2;u++)for(let v=d-2;v<=d+2;v++){
     if(u<0||u>=384||v<0||v>=384)continue;
     const dist=Math.hypot((u-191.5)*14-x,(v-191.5)*14-y);
     if(dist>35)continue;
     let idx=(384*v+u)*8;
     if(!cells.has(idx))cells.set(idx,[]);
     cells.get(idx).push([id+1,(dist+1)/Math.sqrt(w)]);
   }
 });
 for(const [i,entries] of cells)grid.set(entries.sort((a,b)=>a[1]-b[1]).slice(0,8).map(e=>e[0]),i);
 const light=buffer(CN_LIGHTS.length?new Float32Array(CN_LIGHTS.flatMap(([x,y,z,r,g,b,w])=>[x,y,z,w,r,g,b,0])):new Float32Array(8),B.STORAGE);
 const gridBuffer=buffer(grid,B.STORAGE);
 const layout=entries=>dev.createBindGroupLayout({entries:entries.map((v,binding)=>({binding,visibility:S.FRAGMENT,...v}))});
 const forestData=new Float32Array(Math.max(1,CN_FOREST.trees.length)*8);
 let treeIndex=0;
 CN_FOREST.trees.forEach(v=>forestData.set(v,treeIndex++*8));
 const forestBuffer=buffer(forestData,B.STORAGE);
 const globals=layout(['uniform','read-only-storage','read-only-storage','read-only-storage','read-only-storage'].map(type=>({buffer:{type},visibility:S.VERTEX|S.FRAGMENT})));
 const surfaces=layout([{texture:{viewDimension:'2d-array'}},{texture:{viewDimension:'2d-array'}},{texture:{}},{texture:{}},{sampler:{}},{texture:{sampleType:'depth'}},{texture:{sampleType:'depth'}},{sampler:{type:'comparison'}},{texture:{}},{texture:{}},{texture:{sampleType:'depth'}},{texture:{viewDimension:'2d-array'}}]);
 const output=layout([{texture:{}},{texture:{sampleType:'depth'}},{sampler:{}},{texture:{}},{texture:{}}]);
 const bind=(layout,list)=>dev.createBindGroup({layout,entries:list.map((resource,binding)=>({binding,resource}))});
 const g0=bind(globals,[frame,tiles,light,gridBuffer,forestBuffer].map(buffer=>({buffer})));
 const mirrored=bind(globals,[mirror,tiles,light,gridBuffer,forestBuffer].map(buffer=>({buffer})));
 const material=['asphalt','concrete','plaster','metal','gravel'];
 function target(w,h,format){return dev.createTexture({size:[w,h],format,usage:U.RENDER_ATTACHMENT|U.TEXTURE_BINDING})}
 const side=window.CN_MOBILE?1024:2048,topSide=window.CN_MOBILE?1024:3072;
 const a=target(side,side,'depth32float').createView(),b=target(side,side,'depth32float').createView();
 // 厂区固定的顶视深度图，补足画面外屋顶及高架廊道对于漫射光的遮蔽。
 const cover=target(topSide,topSide,'depth32float').createView();
 const overVP=new Float32Array([1/272,0,0,0,0,1/272,0,0,0,0,-1/400,0,0,0,.5,1]);
 const ceilingData=new Float32Array(sceneFloats);ceilingData.set(overVP,16);
 const ceiling=bind(globals,[buffer(ceilingData,B.UNIFORM),tiles,light,gridBuffer,forestBuffer].map(buffer=>({buffer})));
 let built=false;
 const smooth={magFilter:'linear',minFilter:'linear',mipmapFilter:'linear'};
 const s=dev.createSampler({...smooth,maxAnisotropy:4,addressModeU:'repeat',addressModeV:'repeat'});
 const shade=dev.createSampler({compare:'less-equal',magFilter:'linear',minFilter:'linear'});
 const uvMaps=texture(CN_SCENE.images?Array.from({length:CN_SCENE.images},(_,i)=>'uv'+i):['ash'],true);
 const g1=bind(surfaces,[texture(material),texture(material.map(k=>k+'Aux')),texture(['sky']),texture(['stack']),s,a,b,shade,texture(['tree']),texture(['ash']),cover,uvMaps]);
 const mesh=[{arrayStride:12,attributes:[{shaderLocation:0,offset:0,format:'unorm16x4'},{shaderLocation:1,offset:8,format:'unorm8x4'}]}];
 const makeLayout=(...arr)=>dev.createPipelineLayout({bindGroupLayouts:arr});
 const base=makeLayout(globals),mat=makeLayout(globals,surfaces),finish=makeLayout(globals,output);
 const makeDepth=(entryPoint)=>dev.createRenderPipeline({layout:base,vertex:{module:main,entryPoint,buffers:mesh},depthStencil:{format:'depth32float',depthWriteEnabled:true,depthCompare:'less',depthBias:2,depthBiasSlopeScale:1.3}});
 const depthA=makeDepth('depthA'),depthB=makeDepth('depthB');
 const scene=(entryPoint,f,depthWriteEnabled=false,blend=undefined)=>dev.createRenderPipeline({layout:mat,vertex:{module:main,entryPoint,buffers:entryPoint==='geom'?mesh:[]},fragment:{module:main,entryPoint:f,targets:[{format:'rgba16float',blend}]},depthStencil:{format:'depth32float',depthWriteEnabled,depthCompare:'greater-equal'}});
 const trees=scene('treeVS','treeFS',true);
 const sk=scene('fullscreen','sky'),paint=scene('geom','paint',true),flare=scene('flareVS','flareFS',false,{color:{srcFactor:'one',dstFactor:'one'},alpha:{srcFactor:'zero',dstFactor:'one'}});
 const present=format=>dev.createRenderPipeline({layout:finish,vertex:{module:post,entryPoint:'fullscreen'},fragment:{module:post,entryPoint:'finish',targets:[{format},{format:'rgba16float'}]}});
 const fmt=navigator.gpu.getPreferredCanvasFormat();
 const sdr=present(fmt),hdr=present('rgba16float');
 const err=await dev.popErrorScope();if(err)throw Error(err.message);
 const media=matchMedia('(dynamic-range: high)');
 let display=0,mode='',support=true,blocked=false;
 function configure(preference){
   // 必须同时具备浏览器报告的 HDR 能力和真实的 16 位浮点扩展画布。
   const canUse=!!media.matches&&!blocked&&typeof ctx.getConfiguration==='function';
   const key=preference+canUse;
   if(mode===key)return;
   mode=key;display=0;
   support=!blocked&&typeof ctx.getConfiguration==='function';
   if(preference==='auto'&&canUse){
     for(const colorSpace of ['srgb-linear','srgb']){
       dev.pushErrorScope('validation');
       try{
         ctx.configure({device:dev,format:'rgba16float',colorSpace,usage:U.RENDER_ATTACHMENT|U.COPY_SRC,toneMapping:{mode:'extended'},alphaMode:'opaque'});
         const active=ctx.getConfiguration?.();
         if(active?.toneMapping?.mode==='extended'&&active.format==='rgba16float'){
           display=active.colorSpace==='srgb-linear'?2:1;break;
         }
       }catch{}finally{
         dev.popErrorScope().then(err=>{
           if(err&&display&&mode===key&&ctx.getConfiguration?.()?.colorSpace===colorSpace){
             blocked=true;mode='';window.dispatchEvent(new Event('display-fallback'));
           }
         });
       }
     }
     support=!!display;
   }
   if(!display)ctx.configure({device:dev,format:fmt,colorSpace:'srgb',usage:U.RENDER_ATTACHMENT|U.COPY_SRC,alphaMode:'opaque'});
 }
 const linear=dev.createSampler(smooth);
 let sceneTexture,depthTexture,finishGroup,colorView,zView,w=0,h=0,history=[],pair=0;
 let reflection,mirrorDepth,reflectionView,mirrorView,reflecting=false,lastMirror='';
 function resize(width,height,reflect){
   if(w===width&&h===height&&reflecting===reflect)return;
   reflecting=reflect;lastMirror='';
   w=width;h=height;sceneTexture?.destroy();depthTexture?.destroy();
   sceneTexture=target(w,h,'rgba16float');depthTexture=target(w,h,'depth32float');
   colorView=sceneTexture.createView();zView=depthTexture.createView();
   reflection?.destroy();mirrorDepth?.destroy();
   const rw=reflect?Math.ceil(w*.67):1,rh=reflect?Math.ceil(h*.67):1;
   reflection=target(rw,rh,'rgba16float');mirrorDepth=target(rw,rh,'depth32float');
   reflectionView=reflection.createView();mirrorView=mirrorDepth.createView();
   history.forEach(t=>t.destroy());history=[target(w,h,'rgba16float'),target(w,h,'rgba16float')];finishGroup=history.map(t=>bind(output,[colorView,zView,linear,t.createView(),reflectionView]));
 }
 const buffers=[];
 let nearVP,farVP,lastNear='',lastFar='';
 function invalidate(id){
   lastNear=lastFar=lastMirror='';
   if(CN_MAP[id][4].some(r=>r[7]<272&&r[8]<272&&r[10]>-272&&r[11]>-272))built=false;
 }
 function remove(id){
   const pair=buffers[id];if(!pair)return;
   buffers[id]=null;pair[0].destroy();pair[1].destroy();invalidate(id);
 }
 function add({id,vertices,indices}){
   remove(id);
   buffers[id]=[buffer(vertices,B.VERTEX),buffer(indices,B.INDEX)];invalidate(id);
 }
 function geometry(pass,list){
   let current=-1;
   for(const v of list){
     if(current!==v.block){
       current=v.block;pass.setVertexBuffer(0,buffers[current][0]);pass.setIndexBuffer(buffers[current][1],'uint32');
     }
     pass.drawIndexed(v.count,1,v.first,0,v.id);
   }
 }
 const depth=(view,depthClearValue)=>({view,depthClearValue,depthLoadOp:'clear',depthStoreOp:'store'});
 const color=view=>({view,clearValue:[0,0,0,1],loadOp:'clear',storeOp:'store'});
 const data=new Float32Array(sceneFloats);
 let busy=0,probe=null;
 function draw(f){
   if(busy>1)return false;
   configure(f.mode);
   let ground=CN_SCENE.waterline,nearest=Infinity;
   if(f.wet>.015){
     for(const [x0,y0,x1,y1,z] of CN_SCENE.roads){
       const d=Math.max(0,x0-f.eye[0],f.eye[0]-x1)**2+Math.max(0,y0-f.eye[1],f.eye[1]-y1)**2;
       if(d<nearest||d===nearest&&z>ground){nearest=d;ground=z}
     }
   }
   const useMirror=f.wet>.015&&f.eye[2]-ground<38&&f.front[2]<f.hy+.1;
   resize(f.width,f.height,useMirror);
   const enc=dev.createCommandEncoder();
   if(!built){
     const p=enc.beginRenderPass({colorAttachments:[],depthStencilAttachment:depth(cover,1)});
     p.setPipeline(depthA);p.setBindGroup(0,ceiling);
     geometry(p,World.select({vp:overVP,eye:[0,0,0],width:3072,hx:1,lod:1},.145));p.end();built=true;
   }
   const snap=(v,size)=>Math.round(v/size)*size;
   let origin=[snap(f.eye[0]+f.front[0]*42,24),snap(f.eye[1]+f.front[1]*42,24),snap(f.eye[2]*.62,20)];
   const outer=[snap(f.eye[0],240),snap(f.eye[1],240),40];
   const key=f.sun.map(n=>n.toFixed(4)).join(',');
   const keyA=key+'/'+origin,keyB=key+'/'+outer;
   function shadow(center,size,view,pipe){
     const vp=World.shadow(center,f.sun,size);
     if(f.sun[2]<-.04)return vp;
     const calls=World.select({vp,eye:center,width:2048,hx:1,lod:1},size/1210);
     const p=enc.beginRenderPass({colorAttachments:[],depthStencilAttachment:depth(view,1)});
     p.setPipeline(pipe);p.setBindGroup(0,g0);geometry(p,calls);p.end();return vp;
   }
   if(keyA!==lastNear){nearVP=shadow(origin,104,a,depthA);lastNear=keyA}
   if(keyB!==lastFar){farVP=shadow(outer,584,b,depthB);lastFar=keyB}
   data.set(f.vp,0);data.set(nearVP,16);data.set(farVP,32);
   data.set([...f.eye,f.near,...f.right,f.hx,...f.up,f.hy,...f.front,0,...f.sun,0,...f.ambient,f.day,...f.beam,0,...f.lo,f.fog,...f.hi,0,
     f.cloud,f.haze,f.wet,f.rain,f.seconds,f.night,f.time,0,w,h,display,f.peak/203,
     Math.pow(2,f.exposure),2*(f.jitter?.[0]||0)/w,2*(f.jitter?.[1]||0)/h,f.history||0],48);
   data[83]=ground;
   data.set([...f.wind,...f.flow,...f.stack,...f.layers],100);
   function panorama(view,depthView,group,calls){
     const pass=enc.beginRenderPass({colorAttachments:[color(view)],depthStencilAttachment:depth(depthView,0)});
     pass.setBindGroup(0,group);pass.setBindGroup(1,g1);pass.setPipeline(sk);pass.draw(3);
     pass.setPipeline(paint);geometry(pass,calls);
     pass.setPipeline(trees);pass.draw(6,CN_FOREST.trees.length);
     if(f.night>.001){pass.setPipeline(flare);pass.draw(6,CN_LIGHTS.length);}
     pass.end();
   }
   // 以路面标高翻转相机，屏幕外的路灯和墙面也能投进水迹。静止时复用反射。
   if(useMirror){
     data[63]=1;
     const key=[...f.eye,...f.front,f.hx,f.time,f.rain,f.cloud,f.haze,f.wet,...f.wind,Math.floor(f.seconds*8)].join(',');
     if(key!==lastMirror){
       const m=data.slice();lastMirror=key;
       const flip=v=>[v[0],v[1],-v[2]];
       const r={...f,eye:flip(f.eye),front:flip(f.front),up:flip(f.up),right:flip(f.right),width:reflection.width,lod:1.5,far:3200};
       r.eye[2]+=2*ground;r.vp=World.projection(r,true);
       m.set(r.vp);m.set([...r.eye,f.near,...r.right,f.hx,...r.up,f.hy,...r.front,-1],48);
       m[92]=reflection.width;m[93]=reflection.height;m[97]=m[98]=0;
       dev.queue.writeBuffer(mirror,0,m);
       panorama(reflectionView,mirrorView,mirrored,World.select(r));
     }
   }
   dev.queue.writeBuffer(frame,0,data);
   panorama(colorView,zView,g0,f.calls);
   const out=ctx.getCurrentTexture();
   const pp=enc.beginRenderPass({colorAttachments:[color(out.createView()),color(history[1-pair].createView())]});
   pp.setPipeline(display?hdr:sdr);pp.setBindGroup(0,g0);pp.setBindGroup(1,finishGroup[pair]);pp.draw(3);pp.end();pair=1-pair;
   if(probe&&display){
     const resolve=probe;probe=null;
     const stride=Math.ceil(w*8/256)*256;
     const read=dev.createBuffer({size:stride*h,usage:B.COPY_DST|B.MAP_READ});
     enc.copyTextureToBuffer({texture:out},{buffer:read,bytesPerRow:stride},[w,h]);
     setTimeout(async()=>{
       await read.mapAsync(GPUMapMode.READ);
       const row=new Uint16Array(read.getMappedRange());
       let max=0,count=0;
       for(let y=0;y<h;y++)for(let i=y*stride/2;i<y*stride/2+w*4;i+=4){
         const v=Math.max(row[i],row[i+1],row[i+2]);if(v>15360)count++;if(v>max)max=v;
       }
       read.unmap();read.destroy();resolve({aboveWhite:count,peak:(1+(max&1023)/1024)*2**((max>>10)-15),display,w,h});
     },0);
   }
   dev.queue.submit([enc.finish()]);busy++;
   dev.queue.onSubmittedWorkDone().then(()=>busy--);
   return true;
 }
 online=true;
 return {add,remove,draw,reverse:true,info:gpu,software,dev,ctx,get hd(){return display},get support(){return support},probeHDR:()=>display?new Promise(r=>probe=r):Promise.resolve(null),dispose:()=>dev.destroy()};
 }finally{
   // 初始化失败后释放纹理与管线，给 WebGL 2 回退保留显存。
   if(!online)dev.destroy();
 }
};
