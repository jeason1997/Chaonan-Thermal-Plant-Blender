// 线性 HDR 后处理。湿面使用屏幕空间反射，屏幕外保留环境与灯光项。
window.CN_POST=window.CN_SHADER.common+`
@group(1) @binding(0) var film:texture_2d<f32>;
@group(1) @binding(1) var zmap:texture_depth_2d;
@group(1) @binding(2) var linearSampler:sampler;
@group(1) @binding(3) var history:texture_2d<f32>;
@group(1) @binding(4) var mirror:texture_2d<f32>;
struct Output{@location(0) picture:vec4f,@location(1) color:vec4f}
fn sampleFilm(uv:vec2f)->vec3f{return textureSampleLevel(film,linearSampler,uv,0.).rgb;}
fn zAt(uv:vec2f)->f32{
 let pixel=vec2i(clamp(uv*c.display.xy,vec2f(0.),c.display.xy-1.));
 let z=textureLoad(zmap,pixel,0);
 return c.eye.w/max(.0000004,z+c.eye.w/26000.);
}
fn reflected(uv:vec2f,depth:f32,w:f32)->vec3f{
 let ray=rayUV(uv);
 let org=c.eye.xyz+ray*depth;
 let reflectedRay=vec3f(ray.xy,-ray.z);
 var h=0.;var last=0.;
 let jitter=hash(floor(org.xy*17.));
 for(var j=0;j<15;j++){
  let t=(exp((f32(j)+jitter)*.288)-.75)*.62;
  let q=c.vp*vec4f(org+reflectedRay*t,1.);
  let xy=q.xy/q.w*vec2f(.5,-.5)+.5;
  if(q.w<=0.||any(abs(xy-.5)>=vec2f(.5))){break;}
  let dz=q.w-zAt(xy);
  if(dz>.03&&dz<1.+t*.35&&last<.06&&j>1){
   let edge=1.-smoothstep(.32,.49,max(abs(xy.x-.5),abs(xy.y-.5)));
   let s=(.8+6.*(1.-w))/c.display.xy;
   let blur=(sampleFilm(xy+s)+sampleFilm(xy-s)+sampleFilm(xy+vec2f(-s.x,s.y))+sampleFilm(xy+vec2f(s.x,-s.y)))*.25;
   return min(blur,vec3f(2.5))*edge*.46*w;
  }
  last=dz;h=t;
 }
 return vec3f(0.);
}
fn damp(uv:vec2f,z:f32,amount:f32)->vec3f{
 let v=rayUV(uv);let p=c.eye.xyz+v*z;
 let detail=1.-smoothstep(16.,74.,z);
 let grain=noise(p.xy*17.)-.5;let swirls=noise(p.xy*4.)-.5;
 let ripple=noise(p.xy*vec2f(6.,21.))-.5;
 let spread=(.17+1.32*(1.-amount))*mix(.48,1.,detail);
 let d=vec2f(.0062*(grain+swirls),.042*(.63*grain+.71*ripple+.27*swirls));
 let xy=uv+d*spread;
 let s=vec2f(.0014,.006)*spread;
 var glow=textureSampleLevel(mirror,linearSampler,xy,0.).rgb*.28;
 for(var j=0;j<6;j++){
   let k=f32(j)*2.399;
   let st=s*vec2f(cos(k),sin(k));
   glow+=textureSampleLevel(mirror,linearSampler,xy+st,0.).rgb*.12;
 }
 let edge=1.-smoothstep(.43,.51,abs(uv.x-.5));
 let grazing=pow(1.-sat(abs(normalize(v).z)),3.);
 return glow*edge*(.12+.58*grazing)*amount*(.90+.24*grain);
}
fn occlusion(uv:vec2f,z:f32,px:vec2f)->f32{
 let center=rayUV(uv)*z;
 let x=vec2f(px.x,0.);let y=vec2f(0.,px.y);
 let l=zAt(uv-x);let r=zAt(uv+x);let u=zAt(uv-y);let d=zAt(uv+y);
 let a=select(rayUV(uv+x)*r-center,center-rayUV(uv-x)*l,abs(r-z)>abs(z-l));
 let b=select(rayUV(uv+y)*d-center,center-rayUV(uv-y)*u,abs(d-z)>abs(z-u));
 let n=normalize(cross(b,a));
 let radius=clamp((1.7+.021*z)*.5*c.display.x/(z*c.right.w),4.,42.);
 let theta=6.283*fract(hash(floor(uv*c.display.xy))+.31*c.fx.w);
 var dir=vec2f(cos(theta),sin(theta));
 var shadow=0.;
 let falloff=2.2+.023*z;
 for(var j=0;j<14;j++){
   let delta=dir*px*(1.+radius*sq((f32(j)+1.)/14.));
   let t=uv+delta;let diff=rayUV(t)*zAt(t)-center;
   let len=max(.0001,length(diff));
   let cosine=dot(diff,n)/len;
   shadow+=max(0.,cosine-.086)*(1.-smoothstep(falloff*.15,falloff,len));
   dir=mat2x2f(-.738,.675,-.675,-.738)*dir;
 }
 return 1.-min(.69,shadow*.137);
}
fn drizzle(coord:vec2f,speed:f32)->f32{
 var r=coord*900./c.display.y;
 r.x-=c.wind.w*r.y;
 let x=floor(r.x/4.5);
 r.y-=speed*c.light.x+hash(vec2f(0,x))*700.;
 let id=floor(r/vec2f(4.5,42.));
 let v=fract(r/vec2f(4.5,42.));
 let seed=hash(id);
 let line=smoothstep(0.,.24,.24-abs(v.x-.25-seed*.5))*smoothstep(0.,.22,.26-abs(v.y-.5));
 return line*smoothstep(.74,.92,seed);
}
fn srgb(v:vec3f)->vec3f{
 return select(v*12.92,1.055*pow(max(v,vec3f(0.)),vec3f(.4166667))-.055,v>vec3f(.0031308));
}
@fragment fn finish(i:Quad)->Output{
 let uv=i.uv;let px=1./c.display.xy;
 let input=textureSampleLevel(film,linearSampler,uv,0.);
 let z=zAt(uv);
 var rgb=input.rgb;
 let l=sampleFilm(uv-vec2f(px.x,0));let r=sampleFilm(uv+vec2f(px.x,0));
 let u=sampleFilm(uv-vec2f(0,px.y));let d=sampleFilm(uv+vec2f(0,px.y));
 let average=(l+r+u+d)*.25;
 let edges=abs(vec2f(lum(l-r),lum(u-d)));
 let weight=smoothstep(.02,.29,max(edges.x,edges.y)/(.25+lum(rgb)));
 let stepUV=normalize(vec2f(edges.y,edges.x)+.0001)*px*.65;
 rgb=mix(rgb,.5*(sampleFilm(uv+stepUV)+sampleFilm(uv-stepUV)),.39*weight);
 if(z<540.){
   rgb*=occlusion(uv,z,px);
   if(input.a>.017&&z<130.){
      var refl=vec3f(0.);
      if(c.front.w>.5){refl=damp(uv,z,input.a);}
      else{refl=reflected(uv,z,input.a);}
      rgb+=refl*(1.-smoothstep(86.,130.,z));
   }
 }
 var bloom=vec3f(0.);
 var off=vec2f(0.,1.);
 for(var j=0;j<12;j++){
   let rad=(1.+f32(j)*1.24)*c.display.y/1000.;
   bloom+=max(vec3f(0.),sampleFilm(uv+off*rad*px)-1.1)*(.026/(1.+rad*.21));
   off=mat2x2f(-.738,.675,-.675,-.738)*off;
 }
 rgb+=bloom;
 if(c.stack.w>0.){
   let alpha=plume(c.eye.xyz,rayUV(uv),z,c.stack,c.wind,c.light.x,c.weather.z,c.weather.w);
   let steam=mix(c.amb.rgb*.24,vec3f(1.26,1.29,1.32)+.21*c.beam.rgb,c.amb.w);
   rgb=mix(rgb,steam,alpha);
 }
 if(c.weather.w>.002){
   let drop=drizzle(i.clip.xy,630.)+.6*drizzle(i.clip.xy*1.61+57.,402.);
   rgb+=vec3f(.58,.71,.83)*drop*c.weather.w*.32*(.27+c.amb.w);
 }
 let vig=1.-.095*dot(uv-.5,uv-.5);
 let gain=mix(1.19,.94,c.amb.w)+.24*c.light.y;
 rgb=max(vec3f(0.),(rgb+.095*(rgb-average))*c.fx.x*vig*gain);
 let peak=max(max(rgb.r,rgb.g),rgb.b);
 let limit=c.display.w;
 let prev=textureLoad(history,vec2i(i.clip.xy),0).rgb;
 rgb=mix(rgb,prev,c.fx.w);
 let saved=vec4f(rgb,1.);
 let highest=max(max(rgb.r,rgb.g),rgb.b);
 // 1 对应浏览器参考白。扩展模式的肩部曲线让灯具、湿面反射和太阳保留白以上亮度。
 if(c.display.z>.5){
   let knee=.75;
   let y=knee+(limit-knee)*(1.-exp(-max(0.,highest-knee)/(limit-knee)));
   rgb*=min(1.,y/max(highest,.00001));
   if(c.display.z<1.5){rgb=srgb(rgb);}
 }else{
   rgb=pow(rgb*1.5/(rgb*1.5+1.08),vec3f(1.108))*1.28;
   rgb=srgb(rgb)+(hash(i.clip.xy)-.5)/255.;
 }
 return Output(vec4f(rgb,1.),saved);
}
`;
