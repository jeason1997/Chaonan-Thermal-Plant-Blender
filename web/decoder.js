'use strict';
// 同一解码器供 HTTP 工作线程和本地文件使用，一次只持有一个小块的解压数据。
async function unpackSector(meta,encoded){
 const {id,nv,ni,size}=meta;
 let compressed;
 if(Uint8Array.fromBase64)compressed=Uint8Array.fromBase64(encoded);
 else{
   const bin=atob(encoded);
   compressed=new Uint8Array(bin.length);
   for(let i=0;i<bin.length;i++)compressed[i]=bin.charCodeAt(i);
 }
 if(compressed.length!==size)throw Error('场景版本已更新，请刷新页面');
 const pipe=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('deflate'));
 const data=new Uint8Array(await new Response(pipe).arrayBuffer());
 if(data.byteLength!==10*nv+ni*4)throw Error('场景数据不完整 '+id);
 const vertices=new Uint8Array(nv*12),indices=new Uint32Array(ni);
 for(let i=0,u=0;i<nv;i++,u+=12){
   const a=i*10;
   vertices[u]=data[a];vertices[u+1]=data[a+1];vertices[u+2]=data[a+2];vertices[u+3]=data[a+3];
   vertices[u+4]=data[a+4];vertices[u+5]=data[a+5];
   vertices[u+8]=data[a+6];vertices[u+9]=data[a+7];vertices[u+10]=data[a+8];vertices[u+11]=data[a+9];
 }
 for(let j=0,p=nv*10,v=0;j<ni;j++,p++){
   v=(v+(data[p]|data[p+ni]<<8|data[p+ni*2]<<16|data[p+ni*3]<<24))>>>0;
   if(v>=nv)throw Error('场景索引超界 '+id);
   indices[j]=v;
 }
 return {id,vertices,indices};
}
async function downloadSector(meta) {
 const abort=new AbortController(),timer=setTimeout(()=>abort.abort(),20000);
 try{
  const r=await fetch(meta.url,{signal:abort.signal});
  if(!r.ok)throw Error('区域读取失败 '+r.status);
  const src=(await r.text()).trim(),prefix='CN_SECTOR('+meta.id+',"';
  if(!src.startsWith(prefix)||!src.endsWith('");'))throw Error('场景版本不匹配，请刷新');
  return await unpackSector(meta,src.slice(prefix.length,-3));
 }finally{clearTimeout(timer)}
}
if(typeof document==='undefined'){
 self.onmessage=async e=>{
  try{
   const block=await downloadSector(e.data);
   self.postMessage(block,[block.vertices.buffer,block.indices.buffer]);
  }catch(err){self.postMessage({id:e.data.id,error:err.message})}
 };
}
