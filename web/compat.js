/* 离线 WebGL 2 兼容渲染器。与主视图共用米制地形、相机、天气和几何批次。 */
window.makeCompat = async function makeCompat(canvas, images) {
  'use strict';
  const mobile=!!window.CN_MOBILE;
  const gl = canvas.getContext('webgl2', {
    alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance',
    // 静止画面由浏览器合成器保留。桌面另行保留可读回的后缓冲，供截图使用。
    preserveDrawingBuffer: !mobile
  });
  if (!gl) throw new Error('无法初始化 WebGL 2，请开启浏览器硬件加速后重试。');
  const programs = [], maps = [], blocks = new Map();
  const maxTexture=gl.getParameter(gl.MAX_TEXTURE_SIZE);
  const maxLayers=gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS);
  const viewport=gl.getParameter(gl.MAX_VIEWPORT_DIMS);
  let residentBytes=0,disposed=false,failure=null;
  // WebKit 可能先在上传或绘制时报告上下文丢失，稍后才派发事件。只提示一次。
  function deviceError(message){
    if(!failure){
      failure=new Error(message);
      if(!disposed)window.dispatchEvent(new CustomEvent('device-error',{detail:message}));
    }
    return failure;
  }
  function lost(){
    return deviceError('WebGL 图形上下文已丢失。请关闭其他占用内存的页面后重新加载。');
  }
  function checkGPU(stage){
    // 仅在分配资源后检查，不在每次绘制时等待图形驱动。
    const error=gl.getError();
    if(error===gl.CONTEXT_LOST_WEBGL || gl.isContextLost())throw lost();
    if(error===gl.OUT_OF_MEMORY)throw deviceError(stage+'时图形内存不足，请关闭其他页面后重新加载。');
    if(error!==gl.NO_ERROR)throw deviceError(stage+'失败，WebGL 错误码 0x'+error.toString(16));
  }
  const shaderHead = '#version 300 es\nprecision highp float;\nprecision highp int;\n';
  function compile(kind, source) {
    const shader = gl.createShader(kind);
    if(!shader)throw gl.isContextLost()?lost():deviceError('无法创建 WebGL 着色器。');
    gl.shaderSource(shader, shaderHead + source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      const error = gl.getShaderInfoLog(shader);
      gl.deleteShader(shader);
      throw new Error('WebGL 着色器编译失败 ' + error);
    }
    return shader;
  }
  function create(vs, fs) {
    const p = gl.createProgram();
    if(!p)throw gl.isContextLost()?lost():deviceError('无法创建 WebGL 着色程序。');
    const v = compile(gl.VERTEX_SHADER, vs), f = compile(gl.FRAGMENT_SHADER, fs);
    gl.attachShader(p, v);
    gl.attachShader(p, f);
    gl.linkProgram(p);
    gl.deleteShader(v);
    gl.deleteShader(f);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    programs.push(p);
    const uniforms = {};
    for (let i=0; i<gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
      const k = gl.getActiveUniform(p, i).name;
      uniforms[k.replace(/\[0\]$/, '')] = gl.getUniformLocation(p, k);
    }
    return { p, u: uniforms };
  }

  const quad = `
    out vec2 uv;
    void main() {
      uv = vec2(gl_VertexID==1 ? 2. : 0., gl_VertexID==2 ? 2. : 0.);
      gl_Position=vec4(2.*uv-1.,1.,1.);
    }
  `;
  const layout = `
    layout(location=0) in vec4 coordinate;
    layout(location=1) in vec4 tint;
    uniform vec3 base, span;
    uniform mat4 lightVP;
  `;
  const field = `
    float hash(vec2 p) {
      vec3 v=fract(p.xyx*vec3(.1031,.1030,.0973));
      v+=dot(v,v.yzx+33.33);
      return fract((v.x+v.y)*v.z);
    }
    float noise(vec2 p){
      vec2 i=floor(p),f=fract(p);
      f=f*f*(3.-2.*f);
      return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
        mix(hash(i+vec2(0,1)),hash(i+vec2(1)),f.x),f.y);
    }
  `;
  const common = field+`
    uniform vec3 sun, eye;
    uniform vec4 wind,flow,layers;
    uniform float cloud, wet, haze, rain, night, seconds;
    uniform sampler2D sky;
    out vec4 color;
    const float PI=3.14159265359;
    float sat(float x){return clamp(x,0.,1.);}
    float day(){return smoothstep(-.24,.18,sun.z);}
    float dusk(){return 1.-smoothstep(.018,.4,abs(sun.z-.012));}
    vec3 sunColor(){
      return mix(vec3(1.17,.54,.235),vec3(1.04,.98,.90),smoothstep(.02,.46,sun.z));
    }
    vec3 atmosphere(vec3 ray){
      float fore=pow(max(0.,dot(ray,sun)),3.);
      vec3 c=mix(vec3(.046,.083,.155),vec3(.75,.825,.894),day());
      c+=.052*fore*day();
      c+=dusk()*mix(vec3(.168,.066,.012),vec3(.45,.195,.048),fore)*(1.-cloud*.78);
      c=mix(c,vec3(.65,.698,.743),cloud*.79*day());
      return c*(1.-.16*rain);
    }
    ${CN_SHADER.gl.sky}
    vec3 vault(vec3 ray) {
      float alt=clamp(ray.z,0.,1.);
      float a=(atan(ray.y,ray.x)-atan(sun.y,sun.x))/(2.*PI);
      vec2 st=vec2(.58154+a,.5-asin(alt)/PI);
      vec3 im=textureLod(sky,st,0.).rgb;
      vec3 zenith=mix(vec3(.018,.034,.103),vec3(.16,.42,.71),day());
      float fill=smoothstep(.555,.893,dot(im,vec3(.25,.6,.15))-.205*(1.-cloud));
      vec3 skylight=mix(zenith,mix(vec3(.07,.108,.204),vec3(.819,.852,.915),day()),
        sat(.835*cloud+fill*.72));
      skylight*=clamp(.9+(im-.70)*(.74+cloud*1.36),.45,1.5);
      vec2 bank=cloudLayer(eye,ray,flow.xy,cloud,layers.x);
      skylight=mix(zenith,skylight,sat(.18+cloud+.6*(1.-day())));
      vec3 c=mix(atmosphere(ray),skylight,smoothstep(.023,.32,alt));
      vec3 white=mix(vec3(.072,.098,.153),vec3(1.08,1.05,.99),day());
      c=mix(c,white*(.68+.38*bank.y)*(1.-.38*cloud),bank.x);
      float angle=distance(ray,sun);
      vec3 glow=sunColor()*(.065*exp(-2.9*angle)+.77*exp(-13.*angle)
        +2.*(1.-smoothstep(.005,.0075,angle)));
      return c*(1.-.21*rain*smoothstep(.02,.54,alt))
        +glow*pow(1.-cloud,1.8)*smoothstep(-.016,.015,sun.z)*(1.-.94*bank.x);
    }
  `;
  const skyPass = create(quad,common+`
    in vec2 uv;
    uniform vec3 front,rightSpan,upSpan;
    void main(){
      vec2 ndc=uv*2.-1.;
      color=vec4(vault(normalize(front+ndc.x*rightSpan+ndc.y*upSpan)),1.);
    }
  `);
  const shadowPass=create(layout+`
    void main(){
      gl_Position=int(round(tint.a*255.))==22 ? vec4(2.,2.,2.,1.) :
        lightVP*vec4(base+span*coordinate.xyz,1.);
    }
  `, 'void main(){}');

  const scenePass=create(layout+`
    uniform mat4 vp;
    flat out vec4 surface;
    out vec2 mapping;
    out vec3 pos;
    void main(){
      surface=tint;
      uvec3 b=uvec3(round(tint.rgb*255.));
      mapping=vec2(b.x+((b.y&15u)<<8u),(b.y>>4u)+(b.z<<4u))/1365.-1.;
      mapping.y=1.-mapping.y;
      pos=base+span*coordinate.xyz;
      gl_Position=vp*vec4(pos,1.);
      gl_Position.z=2.*gl_Position.z-gl_Position.w;
      if(int(round(tint.a*255.))==22)gl_Position=vec4(2.,2.,2.,1.);
    }
  `,common+`
    flat in vec4 surface;
    ${CN_SHADER.gl.water}
    in vec2 mapping;
    in vec3 pos;
    uniform sampler2D stack, ash;
    uniform highp sampler2DArray diffuse,aux,customMaps;
    uniform highp sampler2DShadow shadows;
    uniform mat4 lightVP;
    uniform float shadowGain;
    uniform int count;
    uniform vec4 emitPos[12], emitColor[12];
    float solarVisibility(float cosine){
      if(shadowGain<=0. || cosine<=.001) return 1.;
      vec3 st=(lightVP*vec4(pos,1.)).xyz*.5+.5;
      float edge=max(abs(st.x-.5),abs(st.y-.5))*2.;
      if(edge>=.998 || abs(st.z-.5)>=.4999)return 1.;
      st.z-=.000045+.000095*(1.-cosine);
      float v=texture(shadows,st);
      return mix(1.,v,(1.-smoothstep(.83,.997,edge))*shadowGain);
    }
    vec3 fresnelSky(vec3 r){
      return mix(atmosphere(r),vec3(.26,.502,.81)*(.165+.835*day()),sat(r.z)*(1.-cloud*.94));
    }
    float joint(float p,float w){
      float k=min(fwidth(p),1.);
      return (1.-smoothstep(w,w+max(.002,k),abs(fract(p+.5)-.5)))*(1.-smoothstep(.15,.72,k));
    }
    void main(){
      vec3 delta=pos-eye;
      // 大跨海面与浅滩只有数十厘米落差，按相机距离写入对数深度。
      gl_FragDepth=log2(1.+1./gl_FragCoord.w)/log2(26001.);
      float dist=max(.01,length(delta));
      vec3 ray=delta/dist;
      vec3 dx=dFdx(pos),dy=dFdy(pos);
      vec3 n=normalize(cross(dx,dy));
      vec3 an=abs(n);
      int m=int(round(surface.a*255.));
      bool road=m==1||m==21,glass=m==5||m==9||m==10;
      bool panel=m==11||m==12;
      vec3 baseColor=surface.rgb;
      vec2 st=an.z>.55?pos.xy:an.x>an.y?pos.yz:pos.xz;
      vec2 sx=an.z>.55?dx.xy:an.x>an.y?dx.yz:dx.xz;
      vec2 sy=an.z>.55?dy.xy:an.x>an.y?dy.yz:dy.xz;
      float grit=.5, rough=.77;
      vec2 mx=dFdx(mapping),my=dFdy(mapping);
      if(m==8)baseColor=textureGrad(stack,mapping,mx,my).rgb;
      if(m==23)baseColor=textureGrad(ash,mapping,mx,my).rgb*vec3(.80,.95,1.08);
      if(m>=32)baseColor=textureGrad(customMaps,vec3(mapping,float(m-32)),mx,my).rgb;
      if(m==24){
        float soil=(1.-smoothstep(.21,1.51,pos.z))*(.036+.083*noise(st*vec2(6.7,1.8)));
        baseColor=mix(baseColor,vec3(.44,.395,.357),soil);
        rough=.294+.48*soil-.06*wet;
      }
      if(m==25){baseColor=mix(baseColor,vec3(.067,.124,.142),.78);rough=.135;}
      if(m==26){baseColor*=.965+.057*noise(st*41.);rough=.76-.09*wet;}
      if(m==27)rough=.24;
      if((road || m>=11) && m!=17 && m<22 && dist<1350.){
        int id=m==1?0:(m==20||m==21)?1:(m==14||m==19)?2:(m==15||panel)?3:4;
        float scale=id==0?6.9:id==1?10.4:id==2?6.3:id==3?5.2:8.7;
        float avg=id==0?.2298:id==1?.4346:id==2?.5405:id==3?.3503:.4442;
        vec3 uvw=vec3(st/scale,float(id));
        vec3 albedo=textureGrad(diffuse,uvw,sx/scale,sy/scale).rgb;
        vec3 data=textureGrad(aux,uvw,sx/scale,sy/scale).rgb;
        grit=data.r;
        rough=data.g;
        float tone=clamp(dot(albedo,vec3(.2126,.7152,.0722))/avg,.31,1.69);
        float influence=panel?.18:road?.57:m==18?.8:.39;
        baseColor*=mix(1.,tone*data.b,influence);
        if(panel){
          float pitch=st.x*4.2;
          float rib=joint(pitch,.076);
          float seam=joint(st.x*.68,.006);
          baseColor*=1.-rib*.14-seam*.12;
          rough=.47;
        }else if(m==14){
          baseColor*=1.-.13*max(joint(st.x*3.,.009),joint(st.y*6.,.016));
        }else if(m==16){
          baseColor*=.89+.24*noise(pos.xy*.19);
        }else if(m==21 || m==20){
          baseColor*=1.-.145*max(joint(st.x*.24,.0012),joint(st.y*.17,.001));
        }
        if(an.z<.45){
          float stain=noise(st*vec2(1.4,.15));
          baseColor*=.962+.076*stain-(1.-smoothstep(.03,.83,pos.z))*.16;
        }
      }
      if(m==7 || m==17){
        baseColor*=mix(vec3(.63,.72,.73),vec3(1.08,1.09,.89),
          noise(pos.xy*(m==17?.017:.72)));
      }
      float d=day(),warm=dusk()*(1.-.8*cloud);
      float cosine=max(dot(sun,n),0.);
      float direct=smoothstep(-.016,.22,sun.z)*pow(1.-cloud*.945,1.6);
      float v=solarVisibility(cosine);
      float up=n.z*.25+.79;
      vec3 ambient=mix(vec3(.265,.35,.54),vec3(.754,.824,.922),d);
      ambient+=warm*vec3(.168,.055,.011);
      ambient*=up*(.97+.127*cloud-.12*rain);
      vec3 rgb=baseColor*(ambient+sunColor()*cosine*v*direct*.705);
      if(m==11)rgb*=vec3(.94,1.07,1.12);
      vec3 refl=reflect(ray,n);
      float rim=pow(1.-sat(dot(-ray,n)),3.5);
      bool surf=pos.x>655.&&min(abs(pos.z+.21),min(abs(pos.z+.31),abs(pos.z+.48)))<.013;
      float water=(m==6||surf)?1.:wet*float(road);
      float puddle=.5;
      if(water>0.){
        puddle=m==6?.81:smoothstep(.29,.74,noise(pos.xy*.41)*.47+grit*.3+noise(pos.xy*2.3)*.23);
        float coat=water*(.23+.77*puddle);
        vec3 fromSky=fresnelSky(refl);
        rgb*=1.-.43*water;
        rgb=mix(rgb,fromSky,coat*(m==6?.62:(.062+rim*.42)));
        if(m==6||surf){
          vec3 ripple=windWaves(pos.xy,wind,flow);
          float wave=ripple.x,chop=ripple.y,grain=ripple.z;
          vec2 slope=wind.xy*(chop-.5)*.21+vec2(-wind.y,wind.x)*(wave-.5)*.23;
          refl=reflect(ray,normalize(n+vec3(slope,0.)));
          fromSky=fresnelSky(refl);
          float shore=1374.+.442*clamp(pos.y,-415.,1690.)+.26*clamp(pos.y+415.,-1390.,0.)+15.*sin(pos.y/136.)+4.*sin(pos.y/56.)+1.2*cos(pos.y*.13);
          float nearSurf=pos.x>655.?1.-smoothstep(4.,155.,pos.x-shore):0.;
          float foam=smoothstep(.61,.85,wave*.44+chop*.39+grain*.17+(surf?.11:0.))*nearSurf;
          vec3 seaColor=mix(vec3(.11,.27,.34),vec3(.24,.42,.46),nearSurf*(.5+.42*wave));
          rgb=mix(seaColor,vec3(.74,.77,.77),foam)*ambient+fromSky*(.09+.21*rim+.066*wave);
        }
        float glint=pow(sat(dot(refl,sun)),42.+100.*puddle);
        rgb+=sunColor()*glint*direct*v*coat*.93;
      }
      if(panel||m==15||glass){
        rgb+=sunColor()*(1.2-rough)*pow(sat(dot(refl,sun)),33.)*direct*v*.21;
        rgb=mix(rgb,fresnelSky(refl),glass?.27+.28*rim:.12*rim);
      }
      if(m==24||m==25||m==27){
        rgb+=sunColor()*(1.2-rough)*pow(sat(dot(refl,sun)),m==25?151.:66.)*direct*v*.31;
        rgb=mix(rgb,fresnelSky(refl),m==25?.075+.29*rim:.018+.109*rim);
      }
      if(night>.001 && dist<160.){
        vec3 glow=vec3(0.);
        for(int i=0;i<12;i++){
          if(i>=count)break;
          vec3 diff=emitPos[i].xyz-pos;
          float d2=dot(diff,diff);
          if(d2>11500.||d2<.0001)continue;
          vec3 L=diff*inversesqrt(max(.0001,d2));
          float bright=emitPos[i].w*(1.-smoothstep(310.,880.,d2))/(12.+d2);
          vec3 lamp=emitColor[i].rgb;
          glow+=lamp*baseColor*max(0.,dot(n,L))*bright;
          if(road&&wet>.0&&L.z>0.){
            vec3 H=normalize(L-ray);
            vec2 a=normalize(vec2(ray.x,ray.y)+.00001);
            vec2 b=vec2(-a.y,a.x);
            float dx=dot(H.xy,b)+.062*(grit-.5);
            float dy=dot(H.xy,a)+.19*(noise(pos.xy*9.)-.5);
            float sp=exp(-dx*dx*700.-dy*dy*13.)*smoothstep(.52,.93,H.z);
            float cover=m==1?1.:.32;
            float falloff=min(1.55,130./sqrt(d2))*min(1.,emitPos[i].w/43.);
            glow+=lamp*sp*wet*(.29+grit)*(.24+.94*puddle)*falloff*cover;
          }
        }
        rgb+=glow*night*(1.-smoothstep(86.,160.,dist));
      }
      if(m==9 || m==10){
        float hue=hash(floor(pos.xy*.34)+floor(pos.z*.31));
        vec3 lit=m==9?mix(vec3(1.,.57,.25),vec3(.98,.91,.72),hue):vec3(.79,.883,1.);
        rgb=mix(rgb,lit*(.68+.31*hue),night*.95);
      }
      if(m>=2 && m<=4){
        vec3 bulb=m==2?vec3(1.77,1.3,.88):m==3?vec3(1.18,1.37,1.5):vec3(1.8,.168,.045);
        rgb=mix(rgb,bulb,night*(m==4?layers.y:1.));
      }
      float optical=(.000356+.00136*haze+.00067*rain+.00017*cloud)*max(0.,dist-13.);
      if(m==17){
        optical*=1.-(.35+.38*cloud)*(1.-exp(-max(pos.z,0.)*.017));
        optical*=.81+.38*noise(pos.xy*.003);
      }
      float fog=1.-exp(-optical);
      color=vec4(mix(rgb,atmosphere(ray),fog),1.);
    }
  `);
  // 屏幕空间接触阴影、边缘抗锯齿、夜间光晕和雨线。
  const finish=create(quad,field+`
    in vec2 uv;
    out vec4 color;
    uniform sampler2D rgbTex;
    uniform highp sampler2D zTex;
    uniform vec2 size;
    uniform float rain,night,seconds,wet,exposure;
    uniform vec3 eye,front,rightSpan,upSpan;
    uniform vec4 wind,vent;
    ${CN_SHADER.gl.steam}
    float edge(vec3 col){return dot(col,vec3(.27,.61,.12));}
    float depth(vec2 a){return exp2(log2(26001.)*texture(zTex,a).r)-1.;}
    float streak(vec2 coord,float speed,float pitch){
      coord.x+=wind.w*coord.y;
      coord.y+=seconds*speed;
      vec2 p=coord/vec2(5.*pitch,33.*pitch);
      vec2 tile=floor(p);
      float v=hash(tile);
      vec2 q=abs(fract(p)-vec2(.12+.76*fract(37.*v),.5));
      return (1.-smoothstep(.0,.17,q.x))*(1.-smoothstep(.008,.29,q.y))*step(.78,v);
    }
    void main(){
      vec2 px=1./size;
      vec2 x=vec2(px.x,0.),y=vec2(0.,px.y);
      vec3 c=texture(rgbTex,uv).rgb;
      vec3 a=texture(rgbTex,uv-x).rgb;
      vec3 b=texture(rgbTex,uv+x).rgb;
      vec3 u=texture(rgbTex,uv+y).rgb;
      vec3 d=texture(rgbTex,uv-y).rgb;
      float gx=abs(edge(a-b)),gy=abs(edge(u-d));
      vec3 along=gx>gy?(u+d)*.5:(a+b)*.5;
      c=mix(c,along,.31*smoothstep(.062,.286,max(gx,gy)));
      float z=depth(uv);
      vec2 axis=vec2(1.,0.);
      float oc=0.;
      vec3 halo=vec3(0.);
      for(int j=0;j<10;j++){
        float ring=mod(float(j),2.);
        vec2 stepUV=axis*px;
        if(z<450.){
          float reach=clamp(size.y*.26/max(z,.1),1.8,17.);
          float dz=(z-depth(uv+stepUV*reach*(.36+.64*ring)))/max(z,.01);
          oc+=smoothstep(.002,.025,dz)*(1.-smoothstep(.04,.23,dz));
        }
        if(night>.004){
          vec3 p=texture(rgbTex,uv+stepUV*(1.7+4.8*ring)).rgb;
          halo+=max(p-.625,vec3(0.))*(1.-.35*ring);
        }
        axis=mat2(.809017,.587785,-.587785,.809017)*axis;
      }
      vec2 vignette=uv*2.-1.;
      c*=1.-.046*oc;
      c+=halo*night*.148;
      if(vent.w>0.){
        vec2 ndc=uv*2.-1.;
        vec3 ray=front+ndc.x*rightSpan+ndc.y*upSpan;
        float alpha=plume(eye,ray,z,vent,wind,seconds,wet,rain);
        c=mix(c,mix(vec3(.94,.955,.98),vec3(.12,.155,.24),night),alpha);
      }
      if(rain>.001){
        vec2 q=gl_FragCoord.xy*800./size.y;
        c+=rain*(.41*streak(q,603.,1.2)+.27*streak(q,317.,.77));
      }
      c*=(1.038-.05*dot(vignette,vignette))*exp2(exposure*.5);
      c+=vec3((hash(gl_FragCoord.xy)-.5)*.004);
      color=vec4(c,1.);
    }
  `);

  function alloc(target,filter,wrapX,wrapY) {
    const tex=gl.createTexture();
    if(!tex)throw gl.isContextLost()?lost():deviceError('无法创建 WebGL 纹理，请释放内存后重试。');
    maps.push(tex);
    gl.bindTexture(target,tex);
    gl.texParameteri(target,gl.TEXTURE_MIN_FILTER,filter);
    gl.texParameteri(target,gl.TEXTURE_MAG_FILTER,filter===gl.NEAREST?gl.NEAREST:gl.LINEAR);
    gl.texParameteri(target,gl.TEXTURE_WRAP_S,wrapX);
    gl.texParameteri(target,gl.TEXTURE_WRAP_T,wrapY);
    return tex;
  }
  const T=gl.TEXTURE_2D,A=gl.TEXTURE_2D_ARRAY,clamp=gl.CLAMP_TO_EDGE;
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
  gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
  // 兼容 ImageBitmap、缩放后的 canvas 和原始 HTMLImageElement。
  const imageW=im=>im.naturalWidth||im.width,imageH=im=>im.naturalHeight||im.height;
  function checkSize(w,h,layers=1){
    if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||w>maxTexture||h>maxTexture||layers>maxLayers)
      throw deviceError('贴图尺寸或图层数不受当前设备支持 '+w+'×'+h+'×'+layers);
  }
  function env(image,mips=true){
    checkSize(imageW(image),imageH(image));
    const tex=alloc(T,mips?gl.LINEAR_MIPMAP_LINEAR:gl.LINEAR,gl.REPEAT,clamp);
    gl.texImage2D(T,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
    if(mips)gl.generateMipmap(T);
    return tex;
  }
  // 天空着色器固定采样第 0 级，移动设备无需为其生成缩略层。
  const skyMap=env(images.sky,!mobile),stackMap=env(images.stack),ashMap=env(images.ash);
  const ids=['asphalt','concrete','plaster','metal','gravel'];
  function layers(suffix,idsLocal=ids){
    const tex=alloc(A,gl.LINEAR_MIPMAP_LINEAR,gl.REPEAT,gl.REPEAT);
    const side=imageW(images.asphalt);
    checkSize(side,side,idsLocal.length);
    gl.texStorage3D(A,1+Math.floor(Math.log2(side)),gl.RGBA8,side,side,idsLocal.length);
    idsLocal.forEach((k,i)=>{
      const image=images[k+suffix];
      if(!image||imageW(image)!==side||imageH(image)!==side)
        throw deviceError('缺少贴图或尺寸不匹配 '+k+suffix+'，需要 '+side+'×'+side);
      gl.texSubImage3D(A,0,0,0,i,side,side,1,gl.RGBA,gl.UNSIGNED_BYTE,image);
    });
    gl.generateMipmap(A);
    return tex;
  }
  const albedoMap=layers(''),auxMap=layers('Aux');
  const customMaps=CN_SCENE.images?layers('',Array.from({length:CN_SCENE.images},(_,i)=>'uv'+i)):albedoMap;
  checkGPU('上传场景纹理');
  // 树木在相机与光源空间分别朝向观察者，轮廓与投影使用同一套透明裁切。
  function initForest(data){
    if(!images.tree || !data?.trees?.length)return null;
    const treeVS=`
      layout(location=0) in vec2 corner;
      layout(location=1) in vec4 rootWidth;
      layout(location=2) in vec4 shape;
      uniform vec3 across, rise;
      uniform vec4 wind,flow;
      uniform float seconds;
      ${CN_SHADER.gl.tree}
      uniform mat4 transform;
      uniform bool depthPass;
      out vec3 pos;
      out vec2 local;
      flat out vec3 tile;
      void main(){
        local=corner;
        vec2 bend=crown(rootWidth.xy,wind,flow,seconds);
        pos=rootWidth.xyz+across*(corner.x-.5)*rootWidth.w+(rise+vec3(bend,0.))*corner.y*shape.x;
        tile=shape.yzw;
        gl_Position=transform*vec4(pos,1.);
        if(!depthPass)gl_Position.z=2.*gl_Position.z-gl_Position.w;
      }
    `;
    const cutout=`
      in vec2 local;
      flat in vec3 tile;
      uniform highp sampler2DArray leaves;
      vec3 sampleTree(){
        vec4 leaf=texture(leaves,vec3(.5+(local.x-.5)*tile.z,1.-local.y,tile.x),-.46);
        if(leaf.a<.34)discard;
        return leaf.rgb/max(.34,leaf.a)*sqrt(tile.y);
      }
    `;
    const depth=create(treeVS,cutout+'void main(){sampleTree();}');
    const view=create(treeVS,common+cutout+`
      in vec3 pos;
      uniform vec3 across;
      uniform mat4 lightVP;
      uniform highp sampler2DShadow shadows;
      uniform float shadowGain;
      void main(){
        vec3 leaf=sampleTree();
        gl_FragDepth=log2(1.+1./gl_FragCoord.w)/log2(26001.);
        vec3 d=pos-eye;
        float dist=max(.01,length(d));
        vec3 ray=d/dist;
        float side=dot(sun,across)*(local.x-.5);
        float crown=smoothstep(.10,.96,local.y);
        float direct=smoothstep(-.016,.22,sun.z)*pow(1.-.945*cloud,1.6);
        vec3 st=(lightVP*vec4(pos,1.)).xyz*.5+.5;
        float edge=max(abs(st.x-.5),abs(st.y-.5))*2.;
        if(shadowGain>0. && edge<.998 && abs(st.z-.5)<.4999){
          st.z-=.00012;
          direct*=mix(1.,texture(shadows,st),.37*(1.-smoothstep(.83,.997,edge)));
        }
        vec3 ambient=mix(vec3(.15,.21,.35),vec3(.84,.90,.95),day());
        vec3 rgb=leaf*(ambient*(.86+.14*crown-.11*rain)
            +sunColor()*direct*max(.0,.14+.29*crown+.48*side));
        float optical=(.000356+.00136*haze+.00067*rain+.00017*cloud)*max(0.,dist-13.);
        color=vec4(mix(rgb,atmosphere(ray),1.-exp(-optical)),1.);
      }
    `);
    // 分层生成各级缩略图，远景不会串入相邻树种。预乘避免叶尖出现黑边。
    const atlas=alloc(A,gl.LINEAR_MIPMAP_LINEAR,clamp,clamp);
    const w=imageW(images.tree)/data.columns,h=imageH(images.tree)/data.rows;
    const layers=data.columns*data.rows;
    checkSize(w,h,layers);
    const maxLevel=Math.min(5,Math.floor(Math.log2(Math.max(w,h))));
    gl.texParameteri(A,gl.TEXTURE_MAX_LEVEL,maxLevel);
    gl.texStorage3D(A,maxLevel+1,gl.RGBA8,w,h,layers);
    const cell=document.createElement('canvas');
    cell.width=w;cell.height=h;
    const ctx=cell.getContext('2d',{willReadFrequently:true});
    if(!ctx)throw deviceError('浏览器无法分配树木纹理画布。');
    try{
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);
      for(let i=0;i<layers;i++){
        ctx.clearRect(0,0,w,h);
        ctx.drawImage(images.tree,(i%data.columns)*w,Math.floor(i/data.columns)*h,w,h,0,0,w,h);
        gl.texSubImage3D(A,0,0,0,i,w,h,1,gl.RGBA,gl.UNSIGNED_BYTE,cell);
      }
    }finally{
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);
      // Safari 可能延迟回收临时画布，及时归还像素存储。
      cell.width=cell.height=1;
    }
    gl.generateMipmap(A);
    const count=data.trees.length,packed=new Float32Array(count*8);
    let i=0;
    // 手机逐行解码时 row 由下一次回调复用，必须当场复制。
    data.trees.forEach(row=>{
      packed.set(row,i*8);
      packed[i*8+7]=(i&1)?1:-1;
      i++;
    });
    if(i!==count)throw deviceError('树木实例数据不完整。');
    const vao=gl.createVertexArray(),corners=gl.createBuffer(),instances=gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER,corners);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([0,0,1,0,0,1,1,1]),gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0,2,gl.FLOAT,false,0,0);
    gl.bindBuffer(gl.ARRAY_BUFFER,instances);
    gl.bufferData(gl.ARRAY_BUFFER,packed,gl.STATIC_DRAW);
    for(let i=1;i<=2;i++){
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i,4,gl.FLOAT,false,32,(i-1)*16);
      gl.vertexAttribDivisor(i,1);
    }
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER,null);
    return {view,depth,atlas,vao,corners,instances,count};
  }
  const forest=initForest(window.CN_FOREST);
  images=null;
  checkGPU('上传植被');
  function drawForest(f,depthPass,across,up,shadowGain=0){
    if(!forest)return;
    const pass=depthPass?forest.depth:forest.view;
    weather(pass,f);
    bind(pass,'leaves',5,forest.atlas,A);
    if(!depthPass){
      gl.uniformMatrix4fv(pass.u.lightVP,false,lightVP);
      gl.uniform1f(pass.u.shadowGain,shadowGain);
      bind(pass,'shadows',4,shadow);
    }
    gl.uniformMatrix4fv(pass.u.transform,false,depthPass?lightVP:f.vp);
    gl.uniform1i(pass.u.depthPass,depthPass?1:0);
    gl.uniform3fv(pass.u.across,across);
    // 与主视图一致，树根贴地，俯视时让树冠逐渐展开。
    const t=Math.min(1,Math.max(0,((depthPass?f.sun[2]:-f.front[2])-.25)/.69));
    const tilt=t*t*(3-2*t)*.8,rise=scale(up,tilt);
    rise[2]+=1-tilt;
    gl.uniform3fv(pass.u.rise,rise);
    gl.bindVertexArray(forest.vao);
    gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,forest.count);
    gl.bindVertexArray(null);
  }
  const shadowSize=mobile?1024:1536;
  const shadowFB=gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFB);
  const shadow=alloc(T,gl.LINEAR,clamp,clamp);
  gl.texStorage2D(T,1,gl.DEPTH_COMPONENT24,shadowSize,shadowSize);
  gl.texParameteri(T,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
  gl.texParameteri(T,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL);
  gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,T,shadow,0);
  gl.drawBuffers([gl.NONE]);
  gl.readBuffer(gl.NONE);
  const shadowOK=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;
  checkGPU('创建阴影缓冲');
  const frameFB=gl.createFramebuffer();
  const rgbTex=alloc(T,gl.LINEAR,clamp,clamp),zTex=alloc(T,gl.NEAREST,clamp,clamp);
  let W=0,H=0;
  function resize(w,h) {
    if(W===w && H===h)return;
    if(w>Math.min(maxTexture,viewport[0]) || h>Math.min(maxTexture,viewport[1]))
      throw deviceError('画布尺寸超过设备上限，请降低分辨率后重试。');
    gl.activeTexture(gl.TEXTURE0);
    gl.bindFramebuffer(gl.FRAMEBUFFER,frameFB);
    gl.bindTexture(T,rgbTex);
    gl.texImage2D(T,0,gl.RGBA8,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,T,rgbTex,0);
    gl.bindTexture(T,zTex);
    gl.texImage2D(T,0,gl.DEPTH_COMPONENT24,w,h,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,null);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,T,zTex,0);
    checkGPU('调整画布尺寸');
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)
      throw deviceError('WebGL 兼容模式无法分配画布缓冲区，请降低分辨率后重试。');
    W=w; H=h;
  }
  function bind(program,k,id,tex,target=T){
    if(program.u[k]==null)return;
    gl.activeTexture(gl.TEXTURE0+id);
    gl.bindTexture(target,tex);
    gl.uniform1i(program.u[k],id);
  }
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  const scale=(v,t)=>[v[0]*t,v[1]*t,v[2]*t];
  const dot=(u,v)=>u[0]*v[0]+u[1]*v[1]+u[2]*v[2];
  function freeGeometry(rec){
    if(rec.vao)gl.deleteVertexArray(rec.vao);
    if(rec.v)gl.deleteBuffer(rec.v);
    if(rec.e)gl.deleteBuffer(rec.e);
  }
  function remove(id){
    const rec=blocks.get(id);
    if(!rec)return false;
    blocks.delete(id);
    residentBytes-=rec.bytes;
    freeGeometry(rec);
    shadowReady=false;
    return true;
  }
  function add({id,vertices,indices}){
    if(disposed)throw new Error('WebGL 渲染器已释放。');
    if(failure)throw failure;
    if(gl.isContextLost())throw lost();
    // 重载时先撤销旧引用，不让新旧两份同一街区同时驻留。
    remove(id);
    // WebGL 2 固定重启索引 0xffff 不能指向顶点，所以这里只接受至多 65535 个顶点。
    if(mobile && vertices.byteLength<=65535*12 && indices.BYTES_PER_ELEMENT===4)
      indices=new Uint16Array(indices);
    const step=indices.BYTES_PER_ELEMENT;
    const rec={vao:gl.createVertexArray(),v:gl.createBuffer(),e:gl.createBuffer(),
      bytes:vertices.byteLength+indices.byteLength,step,type:step===2?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT};
    let uploaded=false;
    try{
      if(!rec.vao || !rec.v || !rec.e)
        throw gl.isContextLost()?lost():deviceError('无法分配街区模型缓冲，请释放内存后重试。');
      gl.bindVertexArray(rec.vao);
      gl.bindBuffer(gl.ARRAY_BUFFER,rec.v);
      gl.bufferData(gl.ARRAY_BUFFER,vertices,gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0,4,gl.UNSIGNED_SHORT,true,12,0);
      gl.enableVertexAttribArray(1);
      gl.vertexAttribPointer(1,4,gl.UNSIGNED_BYTE,true,12,8);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,rec.e);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
      checkGPU('上传街区模型');
      uploaded=true;
    }finally{
      gl.bindVertexArray(null);
      gl.bindBuffer(gl.ARRAY_BUFFER,null);
      if(!uploaded)freeGeometry(rec);
    }
    // 只保留显存句柄和索引格式，解码时生成的两个 TypedArray 可立即回收。
    blocks.set(id,rec);
    residentBytes+=rec.bytes;
    shadowReady=false;
  }
  function geometry(program,calls) {
    let prev=null;
    for(const c of calls){
      const m=blocks.get(c.block);
      if(!m || !c.count)continue;
      if(prev!==m){gl.bindVertexArray(m.vao);prev=m;}
      gl.uniform3fv(program.u.base,c.origin);
      gl.uniform3fv(program.u.span,c.span);
      gl.drawElements(gl.TRIANGLES,c.count,m.type,c.first*m.step);
    }
    gl.bindVertexArray(null);
  }
  function weather(pass,f){
    gl.useProgram(pass.p);
    const u=pass.u;
    for(const k of ['wet','rain','cloud','haze','night','seconds','exposure']){
      if(u[k]!=null)gl.uniform1f(u[k],f[k]);
    }
    if(u.wind!=null)gl.uniform4fv(u.wind,f.wind);
    if(u.flow!=null)gl.uniform4fv(u.flow,f.flow);
    if(u.layers!=null)gl.uniform4fv(u.layers,f.layers);
    if(u.vent!=null)gl.uniform4fv(u.vent,f.stack);
    if(u.front!=null){
      gl.uniform3fv(u.front,f.front);
      gl.uniform3fv(u.rightSpan,scale(f.right,f.hx));
      gl.uniform3fv(u.upSpan,scale(f.up,f.hy));
    }
    if(u.sun!=null)gl.uniform3fv(u.sun,f.sun);
    if(u.eye!=null)gl.uniform3fv(u.eye,f.eye);
    bind(pass,'sky',0,skyMap);
  }

  // 光源空间采用固定的世界坐标网格，使相机小范围平移时阴影保持稳定。
  let shadowReady=false,previousLight=null,previousFocus=null,previousDir=null,lastUpdate=-Infinity;
  let lightVP=new Float32Array(16);
  function solar(f){
    if(!shadowOK || f.cloud>.958 || f.sun[2]<.018)return 0;
    const e=f.eye,dir=f.front,L=f.sun;
    const extent=Math.max(60,Math.min(375,57+1.62*e[2]));
    const focus=[e[0]+dir[0]*extent*.48,e[1]+dir[1]*extent*.48,e[2]+dir[2]*extent*.48];
    if(shadowReady && Math.abs(f.seconds-lastUpdate)<.12 && dot(L,previousLight)>.99994
      && Math.hypot(...focus.map((x,i)=>x-previousFocus[i]))<extent*.022)return 1;
    if(shadowReady && (!f.wind[2]||f.seconds===lastUpdate) && dot(L,previousLight)>.9999999 && dot(dir,previousDir)>.998
      && Math.hypot(...focus.map((x,i)=>x-previousFocus[i]))<extent*.022)return 1;
    const side=Math.hypot(L[0],L[1]);
    const h=side<.0001?[1,0,0]:[L[1]/side,-L[0]/side,0];
    const v=[-L[2]*h[1],L[2]*h[0],-side];
    const a=scale(h,1/extent),b=scale(v,1/extent),c=scale(L,-1/630);
    const snap=x=>Math.round(x*shadowSize*.5)*2/shadowSize;
    lightVP=new Float32Array([
      a[0],b[0],c[0],0,a[1],b[1],c[1],0,a[2],b[2],c[2],0,
      -snap(dot(a,focus)),-snap(dot(b,focus)),-dot(c,focus),1
    ]);
    gl.bindFramebuffer(gl.FRAMEBUFFER,shadowFB);
    gl.viewport(0,0,shadowSize,shadowSize);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.useProgram(shadowPass.p);
    gl.uniformMatrix4fv(shadowPass.u.lightVP,false,lightVP);
    gl.enable(gl.POLYGON_OFFSET_FILL);
    gl.polygonOffset(1.05,1.);
    geometry(shadowPass,f.calls);
    drawForest(f,true,h,scale(v,-1));
    gl.disable(gl.POLYGON_OFFSET_FILL);
    lastUpdate=f.seconds;previousFocus=focus;previousLight=Array.from(L);previousDir=Array.from(dir);
    shadowReady=true;
    return 1;
  }
  const emitPos=new Float32Array(48),emitColor=new Float32Array(48);
  const lampRank=new Float64Array(12),lampId=new Uint32Array(12);
  function fixtures(f,u){
    const lights=window.CN_LIGHTS||[];
    if(!lights.length || f.night<.001){gl.uniform1i(u.count,0);return;}
    const focus=f.eye.map((v,i)=>v+f.front[i]*23);
    // 稳定保留距离和功率加权后的前十二盏，避免每帧为整张灯表分配排序数组。
    const n=Math.min(lights.length,lampRank.length);
    lampRank.fill(Infinity);
    for(let i=0;i<lights.length;i++){
      const v=lights[i];
      const rank=((v[0]-focus[0])**2+(v[1]-focus[1])**2+(v[2]-focus[2])**2)/(1+Math.sqrt(v[6]/450));
      let j=n-1;
      if(rank>=lampRank[j])continue;
      while(j>0&&rank<lampRank[j-1]){
        lampRank[j]=lampRank[j-1];lampId[j]=lampId[j-1];j--;
      }
      lampRank[j]=rank;lampId[j]=i;
    }
    for(let i=0;i<n;i++){
      const l=lights[lampId[i]],j=i*4;
      emitPos[j]=l[0];emitPos[j+1]=l[1];emitPos[j+2]=l[2];emitPos[j+3]=Math.min(l[6]*.125,89.);
      emitColor[j]=Math.sqrt(l[3]);emitColor[j+1]=Math.sqrt(l[4]);emitColor[j+2]=Math.sqrt(l[5]);emitColor[j+3]=1;
    }
    gl.uniform4fv(u.emitPos,emitPos);
    gl.uniform4fv(u.emitColor,emitColor);
    gl.uniform1i(u.count,n);
  }
  function draw(f) {
    if(disposed || failure)return false;
    if(gl.isContextLost()){lost();return false;}
    if(!f.width || !f.height)return false;
    try{resize(f.width,f.height)}catch(e){
      if(e===failure)return false;
      throw e;
    }
    gl.enable(gl.DEPTH_TEST);
    gl.depthMask(true);
    gl.clearDepth(1);
    gl.depthFunc(gl.LEQUAL);
    const shadowGain=solar(f);
    gl.bindFramebuffer(gl.FRAMEBUFFER,frameFB);
    gl.viewport(0,0,W,H);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST);
    weather(skyPass,f);
    gl.drawArrays(gl.TRIANGLES,0,3);
    gl.enable(gl.DEPTH_TEST);
    weather(scenePass,f);
    gl.uniformMatrix4fv(scenePass.u.vp,false,f.vp);
    gl.uniformMatrix4fv(scenePass.u.lightVP,false,lightVP);
    gl.uniform1f(scenePass.u.shadowGain,shadowGain);
    fixtures(f,scenePass.u);
    bind(scenePass,'stack',1,stackMap);
    bind(scenePass,'ash',6,ashMap);
    bind(scenePass,'customMaps',7,customMaps,A);
    bind(scenePass,'diffuse',2,albedoMap,A);
    bind(scenePass,'aux',3,auxMap,A);
    bind(scenePass,'shadows',4,shadow);
    geometry(scenePass,f.calls);
    drawForest(f,false,f.right,f.up,shadowGain);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.disable(gl.DEPTH_TEST);
    weather(finish,f);
    bind(finish,'rgbTex',0,rgbTex);
    bind(finish,'zTex',1,zTex);
    gl.uniform2f(finish.u.size,W,H);
    gl.drawArrays(gl.TRIANGLES,0,3);
    return true;
  }
  function dispose(){
    if(disposed)return;
    disposed=true;
    canvas.removeEventListener('webglcontextlost',lost);
    gl.useProgram(null);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER,null);
    if(forest){
      gl.deleteVertexArray(forest.vao);
      gl.deleteBuffer(forest.corners);
      gl.deleteBuffer(forest.instances);
    }
    for(const id of blocks.keys())remove(id);
    gl.deleteFramebuffer(frameFB);
    gl.deleteFramebuffer(shadowFB);
    for(const map of maps)gl.deleteTexture(map);
    for(const pass of programs)gl.deleteProgram(pass);
    maps.length=programs.length=0;
  }
  canvas.addEventListener('webglcontextlost',lost);
  return { add, draw, remove, dispose, gl, forest:!!forest, get residentBytes(){return residentBytes} };
};
