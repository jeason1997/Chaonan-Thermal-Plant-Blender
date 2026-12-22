// 本地分块读取。文件协议下使用脚本装载，无需关闭浏览器的本地文件保护。
'use strict';
window.World=(()=>{
const $=s=>document.querySelector(s), PI=Math.PI, RAD=PI/180;
const clip=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,k)=>a+(b-a)*k;
const unit=v=>{const k=Math.hypot(...v)||1;return v.map(x=>x/k)};
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const scale=(v,s)=>v.map(n=>n*s),blend=(a,b,t)=>a.map((n,i)=>mix(n,b[i],t));
function smooth(x){x=clip(x);return x*x*(3-2*x)}
const cells=[], blocks=[];
for(const [block,m] of CN_MAP.entries()){
  for(const row of m[4]){
    let low=row.slice(7,10),high=row.slice(10,13);
    const tile={id:cells.length,block,first:row[0],origin:row.slice(1,4),span:row.slice(4,7),low,high,counts:row[13]};
    tile.mid=blend(low,high,.5);tile.rad=high.map((x,i)=>x-tile.mid[i]+.015);
    cells.push(tile);
  }
}
function view(p){
  const a=p[3]*RAD,b=p[4]*RAD,x=Math.cos(a),y=Math.sin(a),s=Math.sin(b),c=Math.cos(b);
  return {right:[y,-x,0],up:[-x*s,-y*s,c],front:[x*c,y*c,s],eye:p.slice(0,3)};
}
function projection(v,reverse=false){
  const {eye,right,up,front,hx,hy,near,far}=v;
  let a=far/(far-near),b=-near*a;
  if(reverse){a=1-a;b=-b}
  const m=new Float32Array(16);
  for(let j=0;j<3;j++){
    m[4*j]=right[j]/hx;m[4*j+1]=up[j]/hy;m[4*j+2]=front[j]*a;m[4*j+3]=front[j];
  }
  m[12]=-dot(right,eye)/hx;m[13]=-dot(up,eye)/hy;m[14]=b-a*dot(front,eye);m[15]=-dot(front,eye);return m;
}
function shadow(center,sun,size){
  const right=unit([sun[1],-sun[0],0]),up=[-sun[2]*right[1],sun[2]*right[0],sun[0]*right[1]-sun[1]*right[0]];
  const m=new Float32Array(16);
  for(let i=0;i<3;i++){m[4*i]=right[i]/size;m[4*i+1]=up[i]/size;m[4*i+2]=-sun[i]/1800}
  m[12]=-dot(right,center)/size;m[13]=-dot(up,center)/size;m[14]=.5+dot(sun,center)/1800;m[15]=1;
  return m;
}
function planes(m){
  let pl=[];
  for(const [i,k] of [[0,1],[0,-1],[1,1],[1,-1],[2,-1],[2,1]]){
    const a=[0,4,8,12].map(j=>((i===2&&k===1)?0:m[j+3])+k*m[j+i]);
    pl.push([...a,Math.abs(a[0]),Math.abs(a[1]),Math.abs(a[2])])
  }
  return pl;
}
function select(v,shadowSize=0){
  const result=[],pl=planes(v.vp),[x,y,z]=v.eye,unit=v.hx*2/v.width;
  outer:for(let c of cells){
    if(!blocks[c.block])continue;
    const [a,b,h]=c.mid,[rx,ry,rz]=c.rad;
    for(const p of pl){
      if(a*p[0]+b*p[1]+h*p[2]+p[3]+rx*p[4]+ry*p[5]+rz*p[6]<-.001)continue outer;
    }
    const d=Math.hypot(Math.max(0,Math.abs(x-a)-rx),Math.max(0,Math.abs(y-b)-ry),Math.max(0,Math.abs(z-h)-rz));
    const threshold=shadowSize?shadowSize:Math.max(0,d-10)*unit*v.lod;
    let n=0;
    while(n<CN_CUTS.length-1&&CN_CUTS[n]>threshold)n++;
    const count=c.counts[n];if(!count)continue;
    result.push({id:c.id,block:c.block,first:c.first,count,origin:c.origin,span:c.span,d});
  }
  if(!shadowSize)result.sort((a,b)=>a.d-b.d);
  return result;
}
function sky(time,cloud,haze,wet,rain){
  let angle=(time-12)*PI/12,alt=Math.cos(angle)*.94;
  let sunAngle=angle+.039*Math.sin(angle);
  const sun=[-Math.sin(sunAngle)*Math.cos(alt),-Math.cos(sunAngle)*Math.cos(alt),Math.sin(alt)];
  const day=smooth((alt+.19)/.49),night=1-smooth((alt+.145)/.24);
  const warm=Math.exp(-Math.pow((alt-.06)/.193,2))*(1-cloud*.90);
  const dusk=smooth((alt+.55)/.48)*(1-day);
  const fog=.000092+.00082*Math.pow(haze,1.57)+.00112*rain+.00019*cloud;
  const over=smooth(cloud),rise=smooth((alt+.13)/.31);
  const amb=blend([.09,.143,.276],[.408,.49,.63],day);
  const ambient=blend(amb.map((x,i)=>x+dusk*[.032,.054,.086][i]),scale([.81,.88,.98],(.18+.71*day)*(1-rain*.48)),over);
  const beam=scale(blend([1,.899,.77],[1,.438,.154],warm),smooth((alt+.024)/.15)*(1-.975*over)*(1.46+.5*day));
  let hi=blend([.003,.009,.028],[.061,.248,.58],day);
  hi=blend(hi,scale([.46,.56,.69],(.09+.94*day)*(1-rain*.55)),over);
  hi=hi.map((x,i)=>x+dusk*[.011,.024,.067][i]);
  let lo=blend([.009,.019,.045],[.59,.72,.91],day);
  lo=blend(lo,scale([.83,.94,1.09],(.042+day)*(1-.53*rain)),over);
  lo=lo.map((x,i)=>x+rise*warm*[.34,.189,.103][i]+dusk*[.029,.055,.115][i]);
  return {sun,time,cloud,haze,wet,rain,night,ambient:scale(ambient,1.12),beam:scale(beam,1.21),hi,lo,day,warm,over,fog,rise};
}
// 同一份米制风场传入两种渲染器。逐帧积累位移，风向、风速改动不会让云跳到另一边。
function atmosphere(source={}){
 const a={wind:5.5,heading:155,rate:1,steam:1,clouds:1,trees:1,water:1,pulse:1,stack:[0,0,102.12],...source};
 if(!a.stack)a.steam=0;
 let seconds=0,x=0,y=0;
 a.advance=dt=>{
   const t=dt*a.rate;
   seconds+=t;x+=Math.cos(a.heading*RAD)*a.wind*t;y+=Math.sin(a.heading*RAD)*a.wind*t;
 };
 a.sample=right=>{
   const dx=Math.cos(a.heading*RAD),dy=Math.sin(a.heading*RAD);
   const lean=clip((right[0]*dx+right[1]*dy)*a.wind*.057,-.72,.72);
   const blink=1-a.pulse*.94*(1-Math.pow(.5+.5*Math.cos(seconds*1.5*PI),3));
   return {seconds,wind:[dx,dy,a.wind,lean],flow:[x,y,a.trees,a.water],stack:[...(a.stack||[0,0,0]),a.stack?a.steam:0],
     layers:[a.clouds,blink,0,0]};
 };
 return a;
}
return {cells,blocks,view,projection,select,shadow,sky,atmosphere,clip,mix,blend,scale,smooth,RAD};
})();
