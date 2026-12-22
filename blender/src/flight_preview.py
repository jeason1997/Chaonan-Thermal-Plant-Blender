"""生成无窗口、无光追的 30 帧实体预览。先运行 draft_geometry.py 提取网格。"""
from fractions import Fraction
import json
from math import cos, sin, pi
import sys
import time
import av
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from day_flight import CACHE,ROOT,NAME,FPS,COUNT,TITLES,sample,basis,export
import draft_programs as glsl
from encode_tour import verify
sys.path.insert(0,str(CACHE/'gpu_modules'))
import moderngl as gl

W,H=1280,720
S=(W,H)

def colors(w):
    h,c,haze,wet,lamps,exposure,rain=w
    b=(h-12)*pi/12
    u=cos(b)
    el=.9402*u
    a=b+.039*sin(b)
    sun=(-sin(a)*cos(el),-cos(a)*cos(el),sin(el))
    # 天光按太阳高度插值。可读的暗部用于校对建筑轮廓。
    track=[
        (-.50,[42,57,92],[10,20,45],[86,104,149],[0,0,0]),
        (-.21,[73,96,140],[23,40,81],[104,131,174],[0,0,0]),
        (-.09,[155,134,150],[52,79,138],[120,133,170],[0,0,0]),
        (0.,[249,180,126],[78,126,185],[159,154,176],[98,48,27]),
        (.23,[249,220,193],[83,148,212],[179,192,215],[165,123,84]),
        (.65,[214,230,244],[66,141,211],[169,189,215],[161,153,136]),
        (1.,[217,232,244],[63,139,214],[168,191,221],[148,142,131])]
    x=np.array([a[0] for a in track])
    col=np.array([a[1:] for a in track])
    k=min(len(track)-2,max(0,np.searchsorted(x,u)-1))
    t=np.clip((u-x[k])/(x[k+1]-x[k]),0.,1.)
    horizon,top,amb,beam=(col[k]*(1-t)+col[k+1]*t)/255.
    def grey(v,level):
        return v*(1-c)+np.mean(v)*np.array([.935,.973,1.01])*c*level
    return dict(sun=sun,sky0=grey(horizon,.92),sky1=grey(top,1.28),
                ambient=grey(amb,1.13),beam=beam*(1-c**1.4),wet=wet,cloud=c,
                fog=.00036+.0028*haze+.00046*c,night=lamps*np.clip((.078-u)*7.5,0,1),rain=rain)

class View:
    def __init__(self):
        ctx=self.ctx=gl.create_standalone_context(require=430)
        print(ctx.info['GL_RENDERER'],flush=True)
        self.geo=ctx.program(vertex_shader=glsl.VERT,fragment_shader=glsl.SOLID)
        self.bg=ctx.program(vertex_shader=glsl.FULL,fragment_shader=glsl.SKY)
        self.post=ctx.program(vertex_shader=glsl.FULL,fragment_shader=glsl.FINISH)
        self.pic=ctx.vertex_array(self.bg,[])
        self.fx=ctx.vertex_array(self.post,[])
        index=np.asarray(json.loads((CACHE/'mesh.json').read_text()))
        self.slices=index[:,:2].astype('i')
        self.centers=(index[:,2:5]+index[:,5:8])*.5
        self.extent=(index[:,5:8]-index[:,2:5])*.5
        vbo=ctx.buffer(np.memmap(CACHE/'mesh.bin',dtype='u1',mode='r'))
        self.vao=ctx.vertex_array(self.geo,[(vbo,'3f 4f1','aPos','aCol')])
        self.raw=ctx.framebuffer(ctx.renderbuffer(S,4,samples=4),ctx.depth_renderbuffer(S,samples=4))
        self.z=ctx.depth_texture(S)
        self.z.compare_func=''
        self.z.filter=(gl.NEAREST,gl.NEAREST)
        self.color=ctx.texture(S,4)
        self.resolve=ctx.framebuffer(self.color,self.z)
        self.result=ctx.framebuffer(ctx.renderbuffer(S,4))
        self.post['canvas'].value=0
        self.post['zmap'].value=1
        self.color.repeat_x=self.color.repeat_y=self.z.repeat_x=self.z.repeat_y=False
        self.font=ImageFont.truetype('msyh.ttc',22)
        self.small=ImageFont.truetype('msyh.ttc',17)
        self.cache={}

    def label(self,img,t,hour):
        key=int(hour*60+.5),next(name for at,name in reversed(TITLES) if at<=t),int(t)
        if key not in self.cache:
            minutes,name,sec=key
            line=f'{minutes//60:02}:{minutes%60:02}   {name}'
            overlay=Image.new('RGBA',(W,86))
            pen=ImageDraw.Draw(overlay)
            for y in range(86):
                pen.line((0,y,W,y),fill=(4,12,22,int(135*(y/86)**1.35)))
            pen.text((38,49),line,font=self.font,anchor='lm',fill='white',stroke_width=1,stroke_fill=(0,0,0,85))
            pen.text((W-37,50),f'运镜预览     {sec//60:02}:{sec%60:02} / 02:30',font=self.small,anchor='rm',
                     fill=(235,240,246,246),stroke_width=1,stroke_fill=(0,0,0,90))
            self.cache={key:overlay}
        strip=self.cache[key]
        img.paste(strip,(0,H-86),strip)

    def draw(self,t):
        p,lens,w=sample(t)
        ctx=self.ctx
        rot=basis(p)
        hx=18/lens
        hy=hx*H/W
        n=max(.1,min(1.1,p[2]*.012))
        f=18000
        proj=np.array([[1/hx,0,0,0],[0,1/hy,0,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0]])
        view=np.eye(4)
        view[:3,:3]=rot
        view[:3,3]=-rot@p[:3]
        mvp=proj@view
        fr=np.vstack((mvp[3]+mvp[:3],mvp[3]-mvp[:3]))
        a=fr[:,:3].T
        vis=(self.centers@a+self.extent@np.abs(a)+fr[:,3]>=-.02).all(axis=1)
        params=dict(colors(w),eye=p[:3],nearZ=n,stamp=t,minute=t)
        for prog in (self.geo,self.bg,self.post):
            # 未被当前着色器使用的参数可能已被编译器消去。
            for key,value in params.items():
                if key in prog:
                    prog[key].value=tuple(value) if np.ndim(value) else float(value)
        self.geo['mvp'].write(mvp.T.astype('f').tobytes())
        self.bg['axes'].write((np.diag([hx,hy,-1])@rot).astype('f').tobytes())
        self.raw.use()
        self.raw.clear()
        ctx.disable(gl.DEPTH_TEST)
        self.pic.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        edges=np.flatnonzero(np.diff(np.r_[False,vis,False])).reshape(-1,2)
        for i,j in edges:
            start=int(self.slices[i,0])
            stop=int(self.slices[j-1].sum())
            self.vao.render(vertices=stop-start,first=start)
        ctx.disable(gl.DEPTH_TEST)
        ctx.copy_framebuffer(self.resolve,self.raw)
        self.result.use()
        self.color.use(0)
        self.z.use(1)
        self.fx.render(vertices=3)
        raw=self.result.read(components=3,alignment=1)
        img=Image.frombytes('RGB',S,raw,'raw','RGB',0,-1)
        self.label(img,t,w[0])
        return img

def sheets(view):
    moments=[0,6,10,14,20,30,43,55,64,73,81,88,92,96,100,104,108,111,114,117,120,126,131,135,142,149.96,68]
    for page in range(3):
        grid=Image.new('RGB',(1440,810))
        for j,t in enumerate(moments[9*page:9*page+9]):
            img=view.draw(t)
            grid.paste(img.resize((480,270),Image.Resampling.LANCZOS),(480*(j%3),270*(j//3)))
            if t in (0,73,92,120,149.96):
                img.save(CACHE/f'shot{int(t)}.jpg',quality=94)
        grid.save(CACHE/f'check{page}.jpg',quality=94)
    print(view.ctx.error,flush=True)

def movie(view):
    temp=CACHE/'draft.pending.mp4'
    start=time.monotonic()
    with av.open(str(temp),'w',options={'movflags':'+faststart','movie_timescale':'30000'}) as out:
        stream=out.add_stream('libx264',rate=FPS)
        stream.width,stream.height,stream.pix_fmt=W,H,'yuv420p'
        stream.options={'preset':'veryfast','crf':'16','g':'90','threads':'5'}
        code=stream.codec_context
        code.colorspace=code.color_primaries=code.color_trc=code.color_range=1
        code.time_base=Fraction(1,FPS)
        for i in range(COUNT):
            img=view.draw(i/FPS)
            frame=av.VideoFrame.from_image(img).reformat(format='yuv420p',dst_colorspace='ITU709')
            frame.time_base=Fraction(1,FPS)
            frame.pts=i
            for packet in stream.encode(frame):
                out.mux(packet)
            if i%150==149:
                elapsed=time.monotonic()-start
                print(i+1,round(elapsed,1),'s',round((i+1)/elapsed,2),'fps',view.ctx.error,flush=True)
        for packet in stream.encode():
            out.mux(packet)
    verify(temp,Fraction(FPS),COUNT)
    temp.replace(ROOT/NAME)
    print(NAME,(ROOT/NAME).stat().st_size,'bytes',flush=True)

def review():
    # 从编码后的视频抽取画面，核对构图、亮度突变和静帧。
    grid=Image.new('RGB',(1920,1080))
    moments=[2,13,26,48,73,92,106,122,149]
    wanted={t*FPS:i for i,t in enumerate(moments)}
    previous=None
    changes=[]
    with av.open(str(ROOT/NAME)) as video:
        stream=video.streams.video[0]
        stream.thread_type='AUTO'
        print(stream.width,stream.height,stream.frames,stream.average_rate,stream.codec_context.name)
        for i,frame in enumerate(video.decode(stream)):
            if i in wanted:
                j=wanted[i]
                grid.paste(frame.to_image().resize((640,360),Image.Resampling.LANCZOS),(640*(j%3),360*(j//3)))
            plane=frame.planes[0]
            y=np.frombuffer(plane,'u1').reshape(-1,plane.line_size)[:H-80:6,:W:6].astype('i2')
            if previous is not None:
                changes.append(abs(y-previous).mean())
            previous=y
    assert len(changes)==COUNT-1
    print('静帧数',np.count_nonzero(np.array(changes)==0),'最大变化时刻',round((1+np.argmax(changes))/FPS,2),
          '平均逐像素差值分位数',np.round(np.percentile(changes,[0,50,99,100]),2))
    grid.save(ROOT/'潮南漫游_150秒预览分镜.jpg',quality=95,subsampling=0)

if __name__=='__main__':
    if '--review' in sys.argv:
        review()
        sys.exit()
    export()
    start=time.monotonic()
    v=View()
    if '--preview' in sys.argv:
        movie(v)
    else:
        sheets(v)
    print('耗时',round(time.monotonic()-start,2),flush=True)
