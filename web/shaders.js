// 所有光照和雾色运算均在线性空间内进行。阴影按近景和厂区分为两级。
'use strict';
window.CN_SHADER=(()=>{
// 两种后端共用风场和水汽的几何、密度公式。只把类型声明和函数签名按语言展开。
function environment(gpu){
 const float=gpu?'f32':'float',v2=gpu?'vec2f':'vec2',v3=gpu?'vec3f':'vec3',v4=gpu?'vec4f':'vec4';
 const F=gpu?'let':'float',V=gpu?'let':'vec2',P=gpu?'let':'vec3',M=gpu?'var':'float',I=gpu?'var':'int';
 function signature(type,name,args){
   const params=Object.entries(args).map(([arg,t])=>gpu?arg+':'+t:t+' '+arg).join(',');
   return gpu?'fn '+name+'('+params+')->'+type:type+' '+name+'('+params+')';
 }
 const tree=`
 ${signature(v2,'crown',{baseXY:v2,breeze:v4,travel:v4,clock:float})}{
   ${F} seed=dot(baseXY,${v2}(.37,.43));
   ${F} gust=sin(dot(baseXY-travel.xy,${v2}(.132,.093))+clock*1.3);
   ${F} sway=sin(seed+clock*2.82)+.32*sin(3.41*seed+clock*5.1);
   ${V} side=${v2}(-breeze.y,breeze.x);
   return (breeze.xy*(.87+.42*gust+.41*sway)+side*.36*sway)*breeze.z*.0034*travel.z;
 }`;
 const water=`
 ${signature(v3,'windWaves',{xy:v2,breeze:v4,travel:v4})}{
   ${V} dir=breeze.xy;
   ${V} axis=${v2}(dot(xy,dir),dot(xy,${v2}(-dir.y,dir.x)));
   ${F} drift=dot(travel.xy,dir);
   ${F} wave=noise(axis*${v2}(.51,.18)-${v2}(.052*drift,0.));
   ${F} chop=noise(axis*${v2}(2.15,.38)-${v2}(.093*drift,.009*drift));
   ${F} grain=noise(axis*${v2}(5.4,2.6)-${v2}(.25*drift,0.));
   return clamp(${v3}(.5)+(${v3}(wave,chop,grain)-${v3}(.5))*min(1.45,breeze.z/5.5)*travel.w,${v3}(0.),${v3}(1.));
 }`;
 // 云底随仰角收敛，避免近地平线的采样被挤成一条线。远处分层降低对比度。
 const sky=`
 ${signature(v2,'cloudLayer',{camera:v3,ray:v3,travel:v2,coverage:float,amount:float})}{
   ${F} dz=665.-camera.z;
   if(dz*ray.z<=0. || abs(ray.z)<.025 || amount<=0.){return ${v2}(0.);}
   ${F} horizon=abs(dz)/(.265+.735*abs(ray.z));
   ${V} p=(camera.xy+ray.xy*horizon-travel*1.86)*.0027+${v2}(.65,1.3);
   ${F} broad=noise(p*.53);
   ${F} puff=noise(p*1.73+${v2}(12.7,3.1));
   ${F} wisps=noise(p*5.3)+.45*noise(p*14.5)+.2*noise(p*41.);
   ${F} mass=broad*.44+puff*.35+wisps*.13;
   ${F} edge=.714-.416*coverage;
   ${F} opacity=smoothstep(edge-.064,edge+.059,mass)*smoothstep(.035,.215,abs(ray.z));
   return ${v2}(min(.985,opacity*amount),clamp(.63*puff+.22*wisps+.17*broad,0.,1.));
 }`;
 // 以筒口为原点，在烟羽的局部坐标盒内积分。深度缓冲截断被楼房、山脊或树木挡住的部分。
 const steam=`
 ${signature(float,'plume',{camera:v3,ray:v3,limit:float,vent:v4,breeze:v4,clock:float,humidity:float,shower:float})}{
   ${P} delta=camera-vent.xyz;
   ${V} side=${v2}(-breeze.y,breeze.x);
   ${P} ro=${v3}(dot(delta.xy,breeze.xy),dot(delta.xy,side),delta.z);
   ${P} rd=${v3}(dot(ray.xy,breeze.xy),dot(ray.xy,side),ray.z);
   ${P} inv=${v3}(1.)/(rd+${v3}(.0000001));
   ${P} a=(${v3}(-24.,-25.,.2)-ro)*inv;
   ${P} b=(${v3}(126.,25.,130.)-ro)*inv;
   ${P} lo=min(a,b);
   ${P} hi=max(a,b);
   ${F} begin=max(0.,max(lo.z,max(lo.x,lo.y)));
   ${F} end=min(limit,min(hi.z,min(hi.x,hi.y)));
   if(begin>=end || begin>2800.){return 0.;}
   // 浅角度穿过水汽时细分采样，让卷吸边缘平滑过渡。
   ${F} width=(end-begin)/64.;
   ${F} bend=breeze.z*.0042;
   ${M} depthSum=0.;
   for(${I} k=0;k<64;k++){
     ${P} p=ro+rd*(begin+(${float}(k)+.5)*width);
     ${F} s=p.x+p.z;
     if(s<.3 || s>119.){continue;}
     ${F} u=1./(1.+s*bend);
     ${F} crossDist=(s*u-p.z)/max(.705,length(${v2}(u*u,1.-u*u)));
     ${F} radius=1.99+.142*s;
     if(abs(crossDist)>radius*1.82 || abs(p.y)>radius*1.82){continue;}
     ${F} phase=s-clock*(6.6+.22*breeze.z);
     ${V} radial=${v2}(crossDist,p.y);
     ${V} parcel=${v2}(phase*.045+crossDist*.018,p.y*.059+phase*.012);
     ${V} core=${v2}(noise(parcel),noise(parcel.yx+${v2}(41.,17.)))-${v2}(.5);
     ${V} warp=radial*.069+${v2}(phase*.023,-phase*.037)+core;
     ${V} swirl=core*.89+${v2}(noise(warp),noise(warp.yx+${v2}(17.)))-${v2}(.5);
     ${F} grown=smoothstep(1.,24.,s);
     ${V} tuft=warp*2.36+swirl*.83+parcel.yx;
     ${F} curls=noise(tuft)+.47*noise(tuft*2.43)-.735;
     ${F} d=length(radial/radius+swirl*grown*.99)+curls*grown*.77;
     ${F} mask=(1.-smoothstep(.16,1.15,d))*smoothstep(.15,3.65,s)*(1.-smoothstep(21.,74.+humidity*23.+shower*16.,s));
     depthSum+=mask*max(.09,.82+swirl.x*.74-curls*.82)/(1.+.056*s);
   }
   ${F} strength=vent.w*(.157+.126*humidity+.032*shower);
   return (1.-exp(-strength*depthSum*width*length(rd)))*exp(-.00072*begin);
 }`;
 return {tree,water,sky,steam};
}
const wg=environment(true);
const common=`
struct Scene{
 vp:mat4x4f, nearShadow:mat4x4f, farShadow:mat4x4f,
 eye:vec4f, right:vec4f, up:vec4f, front:vec4f, sun:vec4f, amb:vec4f, beam:vec4f,
 low:vec4f, high:vec4f, weather:vec4f, light:vec4f, display:vec4f, fx:vec4f,
 wind:vec4f, flow:vec4f, stack:vec4f, layers:vec4f,
}
@group(0) @binding(0) var<uniform> c: Scene;
fn sat(x:f32)->f32{return clamp(x,0.,1.);}
fn sq(x:f32)->f32{return x*x;}
fn lum(x:vec3f)->f32{return dot(x,vec3f(.2126,.7152,.0722));}
fn hash(p:vec2f)->f32{
 let v=fract(p.xyx*vec3f(.1031,.1030,.0973));
 let u=v+dot(v,v.yzx+33.33);return fract((u.x+u.y)*u.z);
}
fn noise(p:vec2f)->f32{
 let a=floor(p);let f=fract(p);let w=f*f*(3.-2.*f);
 return mix(mix(hash(a),hash(a+vec2f(1,0)),w.x),mix(hash(a+vec2f(0,1)),hash(a+1.),w.x),w.y);
}
struct Quad{@builtin(position) clip:vec4f,@location(0) uv:vec2f}
${wg.tree}
${wg.water}
${wg.sky}
${wg.steam}
@vertex fn fullscreen(@builtin(vertex_index)i:u32)->Quad{
 let xy=vec2f(f32((i<<1u)&2u),f32(i&2u));
 return Quad(vec4f(xy*2.-1.,0.,1.),vec2f(xy.x,1.-xy.y));
}
fn rayUV(uv:vec2f)->vec3f{
 return c.front.xyz+c.right.xyz*((uv.x*2.-1.)*c.right.w)+c.up.xyz*((1.-uv.y*2.)*c.up.w);
}
`;
const scene=common+`
struct Cell{start:vec4f,span:vec4f}
struct Lamp{pos:vec4f,col:vec4f}
@group(0) @binding(1) var<storage,read> cells:array<Cell>;
@group(0) @binding(2) var<storage,read> lamps:array<Lamp>;
@group(0) @binding(3) var<storage,read> lightmap:array<u32>;
@group(1) @binding(0) var surface:texture_2d_array<f32>;
@group(1) @binding(1) var aux:texture_2d_array<f32>;
@group(1) @binding(2) var skyTex:texture_2d<f32>;
@group(1) @binding(3) var tower:texture_2d<f32>;
@group(1) @binding(4) var sam:sampler;
@group(1) @binding(5) var nearMap:texture_depth_2d;
@group(1) @binding(6) var farMap:texture_depth_2d;
@group(1) @binding(7) var cmp:sampler_comparison;
@group(1) @binding(9) var ashMap:texture_2d<f32>;
@group(1) @binding(10) var ceiling:texture_depth_2d;
@group(1) @binding(11) var imported:texture_2d_array<f32>;
struct Vtx{@location(0) pos:vec4f,@location(1) color:vec4f,@builtin(instance_index) id:u32}
struct Mesh{@builtin(position) clip:vec4f,@location(0) pos:vec3f,@location(1) @interpolate(flat) col:vec4f,@location(2) texcoord:vec2f}
fn world(v:Vtx)->vec4f{
 let info=cells[v.id];
 return vec4f(info.start.xyz+v.pos.xyz*info.span.xyz,1.);
}
@vertex fn geom(v:Vtx)->Mesh{
 let w=world(v);var clip=c.vp*w;
 if(i32(v.color.a*255.+.5)==22){clip=vec4f(2.,2.,2.,1.);}
 let bytes=vec3u(round(v.color.rgb*255.));
 let pair=vec2u(bytes.x+((bytes.y&15u)<<8u),(bytes.y>>4u)+(bytes.z<<4u));
 return Mesh(clip+vec4f(c.fx.yz*clip.w,0.,0.),w.xyz,v.color,vec2f(pair)/1365.-1.);
}
@vertex fn depthA(v:Vtx)->@builtin(position) vec4f{return c.nearShadow*world(v);}
@vertex fn depthB(v:Vtx)->@builtin(position) vec4f{return c.farShadow*world(v);}
fn air(ray:vec3f)->vec3f{
 let facing=sat(dot(ray,c.sun.xyz));
 return c.low.rgb+c.beam.rgb*(.18*pow(facing,6.)+.56*pow(facing,45.));
}
fn dome(r:vec3f)->vec3f{
 let elevation=max(0.,r.z);
 let u=atan2(r.y,r.x)*.15915494-atan2(c.sun.y,c.sun.x)*.15915494;
 let tx=vec2f(.58154+u,.5-asin(elevation)*.31831);
 let sky=textureSampleLevel(skyTex,sam,vec2f(tx.x,clamp(tx.y,.002,.499)),.2).rgb;
 let v=smoothstep(.625,.925,lum(sky));
 let density=smoothstep(.45-.53*c.weather.x,1.-.56*c.weather.x,v);
 let bright=.81+1.24*v;
 let tint=mix(c.high.rgb*(.9+.39*v),c.low.rgb*bright,density);
 let bank=mix(vec3f(.55,.52,.61),vec3f(1.,1.,1.),v)*c.low.rgb*(.63+1.31*v);
 let cloudy=mix(tint,bank,sat(.75*c.weather.x+.69*(1.-c.amb.w)+.41*c.weather.z));
 let f=1.-exp(-14.*elevation);
 let scatter=air(r);
 let clear=mix(c.high.rgb*vec3f(.54,.84,1.07),c.low.rgb,exp(-9.5*elevation));
 let base=mix(clear,cloudy*(.92+.34*v),sat(.065+.67*c.weather.x+.68*(1.-c.amb.w)));
 return mix(scatter*(1.01+.12*c.amb.w),base,f);
}
@fragment fn sky(i:Quad)->@location(0) vec4f{
 let r=normalize(rayUV(i.uv));let sunDist=length(c.sun.xyz-r);
 let clouds=cloudLayer(c.eye.xyz,r,c.flow.xy,c.weather.x,c.layers.x);
 let sunEdge=pow(sat(dot(c.sun.xyz,r)),8.);
 let tint=mix(c.low.rgb*.36,vec3f(1.67,1.6,1.49),c.amb.w);
 var rgb=mix(dome(r),tint*(.56+.49*clouds.y+sunEdge*.3)*(1.-.54*c.weather.x),clouds.x);
 let disc=1.-smoothstep(.0044,.0068,sunDist);
 let fall=exp(-sunDist*15.);
 rgb+=c.beam.rgb*(.44*fall+.94*exp(-sunDist*58.)+24.*disc)*(1.-clouds.x*.94);
 let stars=hash(floor(r.xy*960./max(.18,r.z+.3)));
 rgb+=smoothstep(.99955,1.,stars)*.39*smoothstep(.13,.56,r.z)*(1.-c.weather.x)*c.light.y;
 return vec4f(rgb,0.);
}
fn projection(m:mat4x4f,p:vec3f)->vec3f{
 let q=(m*vec4f(p,1.)).xyz;
 return q*vec3f(.5,-.5,1.)+vec3f(.5,.5,0.);
}
fn visibility(p:vec3f,n:vec3f)->f32{
 let a=projection(c.nearShadow,p+n*.057);
 let b=projection(c.farShadow,p+n*.24);
 let k=max(abs(a.x-.5),abs(a.y-.5));
 let l=max(abs(b.x-.5),abs(b.y-.5));
 var close=1.;var far=1.;
 if(k<.5 && a.z>0. && a.z<1.){
   let d=.00033*(1.+c.weather.x);
   close=.25*(textureSampleCompareLevel(nearMap,cmp,a.xy+vec2f(-d,-d),a.z-.000035)+
              textureSampleCompareLevel(nearMap,cmp,a.xy+vec2f(d,-d),a.z-.000035)+
              textureSampleCompareLevel(nearMap,cmp,a.xy+vec2f(-d,d),a.z-.000035)+
              textureSampleCompareLevel(nearMap,cmp,a.xy+vec2f(d,d),a.z-.000035));
 }
 if(l<.5 && b.z>0. && b.z<1.){
  far=mix(textureSampleCompareLevel(farMap,cmp,b.xy,b.z-.00013),1.,smoothstep(.42,.5,l));
 }
 return mix(close,far,smoothstep(.41,.49,k));
}
fn line(x:f32,width:f32,h:f32)->f32{
 return 1.-smoothstep(width,width+max(.001,h),abs(fract(x+.5)-.5));
}
@fragment fn paint(i:Mesh)->@location(0) vec4f{
 let p=i.pos;
 let view=c.eye.xyz-p;
 let dist=length(view);
 let V=view/max(.0001,dist);
 let dx=dpdx(p);let dy=dpdy(p);
 let face=normalize(cross(dx,dy));
 if(c.front.w<0.&&p.z<c.high.w+.012){discard;}
 var N=select(-face,face,dot(face,V)>0.);
 let k=i32(i.col.a*255.+.5);
 let wet=c.weather.z;
 let night=c.light.y;
 let an=abs(N);
 let pavement=k==1||k==21||(p.z<.09&&p.z>-.08&&k==0&&an.z>.96);
 let glass=k==5||k==9||k==10;
 let steel=k==11||k==12||k==15;
 let surf=p.z<-.19&&p.z>-.59&&p.x>655.&&p.z>-.59&&min(abs(p.z+.21),min(abs(p.z+.31),abs(p.z+.48)))<.013;
 let water=k==6||surf;
 let horiz=an.z>max(an.x,an.y);
 var albedo=i.col.rgb;
 var rough=.71;
 var shine=.026;
 var reflection=0.;
 var ao=1.;
 var local=vec3f(0.);
 let uv=select(select(p.xz,p.yz,an.x>an.y),p.xy,horiz);
 let pixel=max(.0001,max(length(dx),length(dy)));
 let detail=1.-smoothstep(.09,.58,pixel);
 let uvDx=dpdx(uv);let uvDy=dpdy(uv);
 let variation=noise(uv*.233);
 let stain=noise(uv*.052);
 let coord=vec2f(i.texcoord.x,1.-i.texcoord.y);
 let du=dpdx(coord);let dv=dpdy(coord);
 if(k==8){
   albedo=textureSampleGrad(tower,sam,coord,du,dv).rgb*vec3f(1.04,1.16,1.31);
   rough=.80;
 }else if(k==23){
   albedo=textureSampleGrad(ashMap,sam,coord,du,dv).rgb*vec3f(.76,.92,1.05);
   rough=.78;
 }else if(k>=32){
   albedo=textureSampleGrad(imported,sam,coord,k-32,du,dv).rgb;
 }else if(k==24){
   // 车漆只在底边积灰，保留清漆的掠射高光。
   let dust=(1.-smoothstep(.21,1.51,p.z))*(.036+.083*noise(uv*vec2f(6.7,1.8)));
   albedo=mix(albedo,vec3f(.44,.395,.357),dust);
   rough=.268+.052*variation+.48*dust-.06*wet;shine=.061;
 }else if(k==25){
   albedo=mix(albedo,vec3f(.067,.124,.142),.78);
   rough=.135;shine=.118;
 }else if(k==26){
   rough=.76-.09*wet;shine=.021;
   albedo*=.965+.057*noise(uv*41.)*detail;
 }else if(k==27){
   rough=.24;shine=.066;
 }else if(glass){
   let pane=hash(floor(uv*vec2f(.8,.48)));
   albedo=mix(albedo,vec3f(.17,.24,.30),.55);
   let drapes=hash(floor(uv*vec2f(.45,.31)));
   let folds=.77+.23*cos((uv.x+.12*V.y)*31.)*detail;
   let gauze=smoothstep(.6,.92,drapes)*folds;
   albedo=mix(albedo*(.58+.53*pane),vec3f(.47,.44,.39),gauze*.72);
   shine=.15;rough=.22;
   if(k>5){
    let room=hash(floor(uv/vec2f(2.9,3.1)));
    let tint=select(mix(vec3f(1.,.53,.23),vec3f(1.,.85,.59),room),mix(vec3f(.51,.78,1.),vec3f(.97,.94,.81),room),k==10);
    let blind=.7+.3*smoothstep(.0,.16,abs(fract(uv.x*2.)-.5));
    local+=tint*(.22+1.55*room)*(.53+.47*pane)*blind*night;
   }
 }else if(water){
   let ripple=windWaves(p.xy,c.wind,c.flow);
   let wave=ripple.x;let chop=ripple.y;let grain=ripple.z;
   let sand=1374.+.442*clamp(p.y,-415.,1690.)+.26*clamp(p.y+415.,-1390.,0.)+15.*sin(p.y/136.)+4.*sin(p.y/56.)+1.2*cos(p.y*.13);
   let near=1.-smoothstep(4.,160.,p.x-sand);
   let foam=smoothstep(.62,.84,.44*wave+.39*chop+.17*grain+select(0.,.104,surf))*near;
   N=normalize(N+vec3f(c.wind.xy*(chop-.5)*.21+vec2f(-c.wind.y,c.wind.x)*(wave-.5)*.23,0.));
   albedo=mix(vec3f(.085,.239,.325),vec3f(.195,.452,.458),near*(.5+wave*.42));
   albedo=mix(albedo,vec3f(.72,.75,.74),foam);
   shine=.082;rough=.23;reflection=0.;
 }else if(k==7||k==16||k==17||k==18){
   let cover=noise(p.xy*.013);
   albedo*=mix(vec3f(.6,.74,.66),vec3f(1.09,1.04,.95),cover);
   albedo*=.83+.20*stain+.12*variation;
   if(k==7){
     N=normalize(N*.7+vec3f(0.,0.,.53));ao=.85+.15*variation;
     albedo*=.72+.4*noise(uv*3.);
   }
   if(k==16){albedo*=1.-.16*detail*(.5+.5*cos(p.x*11.2+p.y*.24));}
   rough=.93;
 }else if((pavement||steel||k>=13||k==0)&&dist<1600.){
   var slot=select(1,2,k==14||k==19);
   if(k==1){slot=0;}else if(steel){slot=3;}else if(k==20){slot=4;}
   let span=array<f32,5>(6.9,10.4,6.3,5.2,8.7)[slot];
   let avg=array<f32,5>(.23,.435,.54,.35,.445)[slot];
   let tex=textureSampleGrad(surface,sam,uv/span,slot,uvDx/span,uvDy/span).rgb;
   let map=textureSampleGrad(aux,sam,uv/span,slot,uvDx/span,uvDy/span).rgb;
   let grit=clamp(lum(tex)/avg,.35,1.8);
   let contrast=select(.38,select(.64,.17,steel),pavement||steel);
   let fade=sat(1.-dist/1600.);
   albedo*=mix(1.,(.952+.096*stain)*mix(1.,grit,contrast)*(.92+.14*variation),fade);
   ao=mix(1.,map.b,.38*detail);rough=clamp(map.g,.24,.95);
   if(!horiz){
    let dirt=noise(uv*vec2f(1.81,.12));
    albedo*=1.-(.1+.16*dirt)*(1.-smoothstep(.08,2.8,p.z))-.11*(1.-dirt)*detail;
   }
   if(pavement){
    let cracks=1.-smoothstep(.16,.48,map.r);
    let rainPool=smoothstep(.31,.70,stain*.27+variation*.34+(.98-map.r)*.24+.15*noise(p.xy*2.8));
    let film=wet*(.56+.45*rainPool+.035*grit)*select(.64,1.,k==1);
    albedo*=1.-.36*film;
    albedo*=1.-.15*cracks*detail;
    rough=mix(.76+.19*map.g,.12+.18*map.g,film);
    shine=.025+.069*film;
    reflection=film*(.16+.83*rainPool);
    let waves=noise(p.xy*4.6)*.45+noise(p.xy*21.2)*.55-.5;
    N=normalize(N+vec3f(waves,variation-.5,0.)*(.032+.12*wet)*detail);
   }
   if(steel){
    shine=.10;rough=.43+map.g*.24;
    if(k==11){
      albedo*=vec3f(.87,1.11,1.22);
      if(horiz){
       let strip=uv*vec2f(.7,.085);
       let wear=noise(strip)+.26*noise(strip*vec2f(5.,2.));
       let gap=abs(fract(uv.x*.48)-.5);
       let grime=smoothstep(.42,.94,wear);
       let channels=1.-smoothstep(.002,.035+pixel,gap);
       albedo*=1.04-.31*grime-.16*channels-wet*.28;
       rough=mix(.39,.69,grime)*(1.-.32*wet);shine=.16+.12*wet;
       N=normalize(N+vec3f(.095*(wear-.5),.048*(variation-.5),0.));
      }
    }
    if(k!=15){
     let t=uv.x*5.8;let ribs=1.-smoothstep(.012,.081,pixel);
     albedo*=1.-ribs*(.065+.063*cos(t*6.283));
     let dark=line(uv.x/1.2,.007,pixel*.25)*ribs;
     albedo*=1.-dark*.21;
     let side=select(vec3f(1,0,0),vec3f(0,1,0),an.x>an.y);
     N=normalize(N+side*sin(t*6.283)*.115*ribs);
    }
   }
   if(k==14){
    let seam=max(line(uv.x*3.,.012,pixel*3.),line(uv.y*6.,.021,pixel*6.));
    albedo*=1.-.26*seam*(1.-smoothstep(.006,.067,pixel));shine=.064;rough=.37;
   }
 }
 albedo=pow(max(albedo,vec3f(.001)),vec3f(2.2));
 let skyFacing=.63+.37*N.z;
 let shade=select(1.,visibility(p,N),c.sun.z>-.02);
 let diffuse=max(0.,dot(N,c.sun.xyz));
 let R=reflect(-V,N);
 let H=normalize(c.sun.xyz+V);
 let dh=max(dot(H,N),0.);
 let grazing=pow(1.-sat(dot(N,V)),4.);
 let fres=shine+(1.-shine)*grazing;
 let env=mix(air(R),c.high.rgb,sat(R.z*1.55));
 let specPower=clamp(2./max(.0004,pow(rough,4.))-2.,3.,1800.);
 let spec=pow(dh,specPower)*(specPower+2.)*.061*fres;
 let limit=max(abs(p.x),abs(p.y));
 if(limit<272.&&p.z<117.){
   let q=(p+N*.26).xy*vec2f(1.,-1.)/544.+.5;
   let delta=vec2f(.001,.001);
   let h=.5-(p.z+.59)/400.;
   let skyAccess=.25*(textureSampleCompareLevel(ceiling,cmp,q+delta,h)+textureSampleCompareLevel(ceiling,cmp,q-delta,h)+
      textureSampleCompareLevel(ceiling,cmp,q+vec2f(-delta.x,delta.y),h)+textureSampleCompareLevel(ceiling,cmp,q+vec2f(delta.x,-delta.y),h));
   ao*=1.-(1.-skyAccess)*(.68-.22*abs(N.z))*(1.-smoothstep(250.,272.,limit));
 }
 var color=albedo*(c.amb.rgb*skyFacing*ao*(.69+.31*shade)+c.beam.rgb*(diffuse*shade));
 color+=env*(.07+.39*max(0.,R.z))*fres*sq(1.-rough);
 color+=shade*c.beam.rgb*min(13.,spec)*smoothstep(-.03,.18,diffuse);
 if(glass){color+=env*(.082+.39*grazing)*smoothstep(-.17,.28,R.z)*(.44+.56*variation);}
 if(k==25){color+=env*(.026+.22*grazing)*smoothstep(-.18,.51,R.z);}
 if(k==24){color+=env*(.014+.086*grazing)*smoothstep(-.17,.38,R.z);}
 if(water){color+=env*(.09+.15*grazing);}
 if(night>.001&&dist<480.){
   let grid=vec2i(floor(p.xy/14.))+vec2i(192);
   let addr=(grid.y*384+grid.x)*8;
   if(all(grid>=vec2i(0))&&all(grid<vec2i(384))){
     for(var j=0;j<8;j++){
       let id=lightmap[addr+j];if(id==0u){break;}
       let light=lamps[id-1u];
       let delta=light.pos.xyz-p;
       let length2=max(.08,dot(delta,delta));
       let L=delta*inverseSqrt(length2);
       let strength=night*light.pos.w*.097/(length2+.93)*(1.-smoothstep(197.,782.,length2));
       let fall=smoothstep(-.38,.6,L.z);
       let refl=pow(sat(dot(L,R)),mix(64.,2500.,reflection));
       color+=light.col.rgb*strength*(albedo*(.09+fall*1.25)*max(.0,dot(N,L))+refl*(.075+14.*reflection*reflection));
     }
   }
 }
 if(k>=2&&k<=4){
   let warm=select(vec3f(1.,.64,.29),vec3f(.68,.84,1.),k==3);
   local+=night*select(warm*7.3,vec3f(7.6,.065,.015)*c.layers.y,k==4);
 }
 color+=local;
 let mtn=select(1.,1.-(.33+.39*c.weather.x)*(1.-exp(-max(0.,p.z)*.017)),k==17);
 let optical=max(0.,dist-.74*min(110.,dist))*c.low.a*mtn;
 let veil=1.-exp(-optical);
 let fog=mix(c.low.rgb,air(-V),.65)*mix(.69,1.,smoothstep(100.,2100.,dist));
 color=mix(color,fog,veil);
 let road=select(0.,reflection,abs(p.z-c.high.w)<.25&&an.z>.91);
 return vec4f(max(color,vec3f(0.)),road);
}
struct Tree{pw:vec4f, attr:vec4f}
@group(0) @binding(4) var<storage,read> trees:array<Tree>;
@group(1) @binding(8) var leaves:texture_2d<f32>;
struct Plant{@builtin(position) clip:vec4f,@location(0) p:vec3f,@location(1) uvh:vec4f}
@vertex fn treeVS(@builtin(vertex_index) v:u32,@builtin(instance_index) id:u32)->Plant{
 let tree=trees[id];let h=tree.attr.x;let idx=u32(tree.attr.y);
 let points=array<vec2f,6>(vec2f(0,0),vec2f(1,0),vec2f(0,1),vec2f(0,1),vec2f(1,0),vec2f(1,1));
 let tc=points[v];
 let flip=select(1.,-1.,(id&1u)==0u);
 let up=mix(vec3f(0.,0.,1.),c.up.xyz,smoothstep(.25,.94,-c.front.z)*.8);
 let bend=crown(tree.pw.xy,c.wind,c.flow,c.light.x);
 let p=tree.pw.xyz+c.right.xyz*(tc.x-.5)*tree.pw.w*flip+(up+vec3f(bend,0.))*h*tc.y;
 let q=c.vp*vec4f(p,1.);
 let uv=(vec2f(f32(idx%4u),f32(idx/4u))+.004+vec2f(tc.x,1.-tc.y)*.992)*.25;
 return Plant(q+vec4f(c.fx.yz*q.w,0.,0.),p,vec4f(uv,tc.y,tree.attr.z));
}
@fragment fn treeFS(i:Plant)->@location(0) vec4f{
 let uv=i.uvh.xy;
 let dim=f32(textureDimensions(leaves,0).x);
 let level=clamp(log2(max(length(dpdx(uv)),length(dpdy(uv)))*dim)-.46,0.,log2(dim)-6.);
 let leaf=textureSampleLevel(leaves,sam,uv,level);
 if(leaf.a<.34){discard;}
 let rel=i.p-c.eye.xyz;let dist=length(rel);
 let n=vec3f(0.,0.,1.);let shade=visibility(i.p,n);
 let bounce=c.amb.rgb*(.69+.45*i.uvh.z);
 let sun=c.beam.rgb*(.22+.58*sat(c.sun.z))*(.63+.37*shade);
 let pigment=mix(leaf.rgb,vec3f(lum(leaf.rgb)),.22)*vec3f(.82,.79,.84);
 let rgb=pow(pigment,vec3f(2.2))*i.uvh.w*(bounce+sun);
 let fog=mix(c.low.rgb,air(normalize(rel)),.65)*mix(.69,1.,smoothstep(100.,2100.,dist));
 return vec4f(mix(rgb,fog,1.-exp(-max(0.,dist-.74*min(110.,dist))*c.low.a)),0.);
}
struct Flare{@builtin(position) clip:vec4f,@location(0) p:vec2f,@location(1) tint:vec3f}
@vertex fn flareVS(@builtin(vertex_index) v:u32,@builtin(instance_index) id:u32)->Flare{
 let pts=array<vec2f,6>(vec2f(-1,-1),vec2f(1,-1),vec2f(-1,1),vec2f(-1,1),vec2f(1,-1),vec2f(1,1));
 let l=lamps[id];let delta=c.eye.xyz-l.pos.xyz;let far=length(delta);
 let r=pts[v];var q=c.vp*vec4f(l.pos.xyz+vec3f(0.,0.,select(.32,.0,l.col.g<.15))+normalize(delta)*.18,1.);
 let radius=clamp((.74+sqrt(l.pos.w)*.041)*c.display.x*.5/c.right.w/max(.1,far),c.display.y*.011,c.display.y*.14);
 let shine=select(vec2f(radius),max(radius,c.display.y*.033)*vec2f(1.15,4.6),c.front.w<0.);
 q+=vec4f(r*shine*2.*q.w/c.display.xy,0.,0.);
 let tint=l.col.rgb*exp(-far*c.low.a)*c.light.y*min(1.,158./far)*(.75+sat(l.pos.w*.003))*select(1.,c.layers.y,l.col.g<.15);
 return Flare(q,r,tint);
}
@fragment fn flareFS(i:Flare)->@location(0) vec4f{
 let d=length(i.p);
 let reflection=select(1.,2.1,c.front.w<0.);
 let core=length(i.p*select(vec2f(.75,1.2),vec2f(1.,.73),c.front.w<0.));
 return vec4f(i.tint*(12.*reflection*exp(-core*core*202.)+.26*exp(-d*7.)+.03*exp(-d*2.))*(1.-smoothstep(.63,1.,d)),0.);
}
`;
return {scene,common,gl:environment(false)};
})();
