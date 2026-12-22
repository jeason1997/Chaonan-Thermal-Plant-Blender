"""并排比较前十五秒的两条运镜，检查共用段的机位和视频衔接。"""
from pathlib import Path
from fractions import Fraction
import av
import numpy as np
from tour_path import JOIN, ROUTES, trajectory
from encode_tour import verify

ROOT=Path(__file__).resolve().parents[1]
def main():
    fps=12
    n=JOIN*fps
    base=trajectory()
    for route in ['lane','south']:
        data=trajectory(route)
        a,b,c,d=data[JOIN-1]
        assert np.array_equal(data[JOIN:],base[JOIN:])
        assert np.allclose([a+b+c+d,b+2*c+3*d,c+3*d],base[JOIN,:3])
    target=ROOT/'潮南漫游_开场对比.mp4'
    temp=ROOT/'tmp/tour/compare.mp4'
    def source(route):
        return av.open(str(ROOT/f'潮南漫游_{ROUTES[route]}.mp4'))
    with source('lane') as l,source('south') as r, av.open(str(temp),'w',options={'movflags':'+faststart'}) as out:
        video=out.add_stream('libx264',rate=fps)
        video.width=1536
        video.height=432
        video.pix_fmt='yuv420p'
        video.options={'crf':'16','preset':'veryfast'}
        codec=video.codec_context
        codec.time_base=Fraction(1,fps)
        codec.colorspace=codec.color_primaries=codec.color_trc=1
        codec.color_range=1
        seq=[]
        for i,(left,right) in enumerate(zip(l.decode(video=0),r.decode(video=0))):
            seq.append([f.reformat(192,108,'gray').to_ndarray() for f in (left,right)])
            if i>=n:
                continue
            frame=av.VideoFrame(1536,432,'yuv420p')
            for dst,lp,rp in zip(frame.planes,left.planes,right.planes):
                def raw(p):
                    return np.frombuffer(p,dtype='u1').reshape(p.height,p.line_size)[:,:p.width]
                raw(dst)[:]=np.hstack((raw(lp),raw(rp)))
            frame.time_base=Fraction(1,fps)
            frame.pts=i
            out.mux(video.encode(frame))
        out.mux(video.encode(None))
        assert len(seq)==360
        delta=np.abs(np.diff(np.array(seq,dtype='i2'),axis=0)).mean(axis=(2,3))
        print('前后衔接',delta[n-2:n+1],'最大变化量',delta.max(axis=0),'最小变化量',delta.min(axis=0))
    verify(temp,Fraction(fps),n)
    temp.replace(target)
    print(target.name,target.stat().st_size)
if __name__=='__main__':
    main()
