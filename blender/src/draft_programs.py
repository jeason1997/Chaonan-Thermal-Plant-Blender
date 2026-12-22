"""离屏实体视图使用的色块和天气示意。只用于审片，不进入成片。"""
FULL="""#version 430
out vec2 xy;
void main(){
    xy=vec2((gl_VertexID==1)?3:-1,(gl_VertexID==2)?3:-1);
    gl_Position=vec4(xy,1,1);
}
"""
VERT="""#version 430
in vec3 aPos;
in vec4 aCol;
uniform mat4 mvp;
out vec3 pos;
flat out vec4 col;
void main(){
    pos=aPos;
    col=aCol;
    gl_Position=mvp*vec4(pos,1);
}
"""
COMMON="""#version 430
uniform vec3 eye,sun,sky0,sky1,ambient,beam;
uniform float fog,wet,night,cloud,minute,shine;
out vec4 outputColor;
float hash(vec2 p){
    vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float noise(vec2 p){
    vec2 a=floor(p),d=fract(p);
    d=d*d*(3.-2.*d);
    return mix(mix(hash(a),hash(a+vec2(1,0)),d.x),
               mix(hash(a+vec2(0,1)),hash(a+1.),d.x),d.y);
}
vec3 air(vec3 ray){
    float v=clamp(dot(ray,sun),0.,1.);
    return sky0+beam*pow(v,8.)*.38;
}
"""
SKY=COMMON+"""
in vec2 xy;
uniform mat3 axes;
void main(){
    vec3 ray=normalize(axes*vec3(xy,1.));
    float h=max(0.,ray.z);
    vec2 uv=ray.xy/(.085+h)*2.+vec2(minute*.013,minute*.003);
    float f=noise(uv)*.55+noise(uv*2.45)*.26+noise(uv*6.26)*.13+noise(uv*14.)*.06;
    float cover=smoothstep(.65-.42*cloud,.96-.38*cloud,f)*min(1.,cloud*3.);
    vec3 dome=mix(sky1,mix(sky0,sky1,.24)*(.90+f*.21),cover);
    vec3 rgb=mix(air(ray),dome,1.-exp(-h*4.1));
    float radius=length(ray-sun);
    rgb+=beam*(.8*exp(-radius*17.)+.95*(1.-smoothstep(.006,.009,radius)))*(1.-cover*.72);
    outputColor=vec4(rgb,1.);
}
"""
SOLID=COMMON+"""
in vec3 pos;
flat in vec4 col;
void main(){
    int k=int(col.a*255.+.5);
    vec3 ray=pos-eye;
    float dist=length(ray);
    ray/=dist;
    vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
    vec3 refl=reflect(ray,n);
    vec3 surf=col.rgb;
    if(k==8){
        float u=atan(pos.y,pos.x);
        float h=pos.z+sin(u*4.+pos.z*.05)*2.;
        float pat=length(vec2(sin(u*2.+floor(h/18.)*1.8)*2.,mod(h,18.)-9.));
        surf=mix(vec3(.17,.41,.64),vec3(.87,.91,.94),1.-smoothstep(2.1,2.22,pat));
    }
    float diff=max(0.,dot(sun,n));
    float dome=clamp(.77+n.z*.23+.045*n.y+.06*n.x,.40,1.08);
    vec3 rgb=surf*(dome*ambient+beam*(diff*.88));
    if(k==1 || k==6){
        float lake=float(k==6);
        float gr=noise(pos.xy*.74)*.6+noise(pos.xy*1.75)*.4;
        float damp=mix(wet*(.36+.64*gr),1.,lake);
        float edge=pow(1.-abs(dot(n,ray)),3.);
        rgb*=1.-.45*damp;
        rgb+=mix(sky0,sky1,.4)*damp*(.15+.31*edge+.17*lake);
        rgb+=beam*pow(max(dot(refl,sun),0.),46.+94.*gr)*.75*damp;
    }
    if(k==7)rgb*=vec3(.87,.94,.93);
    if(night>.005 && pos.z<11. && abs(pos.x+37.)<24.){
        const vec3 street[5]=vec3[5](vec3(-32.6,-20.,7.1),vec3(-33.5,-57.,7.1),
                    vec3(-33.5,22.,7.1),vec3(-40.,-82.,9.),vec3(-23.,-82.,9.));
        for(int j=0;j<5;j++){
            vec3 lv=street[j]-pos;
            float a=max(0.,dot(normalize(lv),n));
            float strength=max(0.,lv.z)*.14*exp(-.014*dot(lv.xy,lv.xy))*a;
            rgb+=vec3(1.,.81,.57)*night*surf*.76*strength;
            if(k==1){
                float spot=max(0.,dot(normalize(lv),refl));
                float rough=.4*noise(pos.xy*13.)+.6*noise(pos.xy*38.);
                float falloff=min(1.,20./max(1.,length(lv)));
                rgb+=vec3(.92,.78,.58)*night*wet*rough*.88*falloff*pow(spot,1420.+rough*2300.);
            }
        }
    }
    if(k==5 || k==9 || k==10){
        rgb=mix(rgb,mix(sky0,sky1,.55),.23);
        if(k!=5){
            float hue=hash(floor(pos.xy*.32));
            vec3 warm=mix(vec3(.96,.59,.27),vec3(.98,.88,.66),hue);
            vec3 glow=k==9?warm:vec3(.81,.90,.98);
            rgb=mix(rgb,glow*(.62+.37*hue),night*.95);
        }
    }
    if(k>=2 && k<=4){
        vec3 glow=k==2?vec3(1.45,1.12,.78):(k==3?vec3(1.25,1.36,1.5):vec3(1.5,.25,.08));
        rgb=mix(rgb,glow,night);
    }
    float haze=1.-exp(-fog*max(dist-10.,0.));
    outputColor=vec4(mix(rgb,air(ray),haze),1.);
}
"""
FINISH=COMMON+"""
uniform sampler2D canvas,zmap;
uniform float rain,stamp,nearZ;
in vec2 xy;
float depth(vec2 uv){return nearZ/(1.000001-texture(zmap,uv).r);}
void main(){
    vec2 uv=.5+.5*xy;
    vec2 px=1./vec2(textureSize(canvas,0));
    vec3 rgb=texture(canvas,uv).rgb;
    float z=depth(uv);
    if(z<600.){
        float oc=0.;
        vec2 base=vec2(clamp(98./z,1.5,12.),0.);
        for(int j=0;j<12;j++){
            vec2 off=px*base*(.28+.71*float(j%2));
            float dz=z-depth(uv+off);
            oc+=smoothstep(.002,.023,dz/z)*(1.-smoothstep(.045,.16,dz/z));
            base=mat2(.843,.538,-.538,.843)*base;
        }
        rgb*=1.-.040*oc;
    }
    if(night>.01){
        vec3 glow=vec3(0);
        for(int i=0;i<8;i++){
            float ang=float(i)*.7854;
            vec2 stepUV=vec2(cos(ang),sin(ang))*px;
            glow+=max(vec3(0),texture(canvas,uv+stepUV*2.).rgb-.65);
            glow+=max(vec3(0),texture(canvas,uv+stepUV*5.).rgb-.65)*.55;
        }
        rgb+=glow*(.12*night);
    }
    if(rain>.001){
        vec2 r=gl_FragCoord.xy;
        r.x-=.19*r.y;
        r.y+=stamp*436.;
        vec2 id=floor(r/vec2(5.,34.));
        vec2 f=fract(r/vec2(5.,34.));
        float drop=hash(id);
        float wetline=(1.-smoothstep(0.,.15,abs(f.x-.5)))*(1.-smoothstep(.01,.23,abs(f.y-.5)));
        rgb+=rain*wetline*step(.75,drop)*.32;
    }
    outputColor=vec4(rgb*(1.018-.045*dot(xy,xy)),1.);
}
"""
