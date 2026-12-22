"""逐帧读回 Rec.2100-PQ，保存供本地进度页查看的小图和亮度记录。"""
import json,sys
from pathlib import Path
import numpy as np
from PIL import Image
from flight_render import FRAMES,SIZE,JOB,TEST
from encode_hdr10 import read_frames,LIGHT,TARGET_LIGHT
from master_queue import replace

def frame_path(i):
    return FRAMES/f'{i:04}.png'

def inspect(i,show=True):
    path=frame_path(i)
    st=path.stat()
    result=JOB/'records'/f'{i:04}.json'
    result.parent.mkdir(exist_ok=True,parents=True)
    if not show and result.is_file():
        old=json.loads(result.read_text('utf8'))
        if (old['bytes'],old['time'])==(st.st_size,st.st_mtime_ns):return old
    rgb,peak=next(read_frames([path],SIZE))
    light=TARGET_LIGHT[peak]
    if light.max()<.1 or light.mean()<.001:raise ValueError(f'异常黑帧 {i}')
    info=dict(frame=i,bytes=st.st_size,time=st.st_mtime_ns,cll=float(light.max()),fall=float(light.mean()),
              over400=int(np.count_nonzero(light>400)))
    if show or i in TEST:
        # 仅进度页使用。以三倍缩图近似显示，原始 PQ 帧未经改写。
        rgb=LIGHT[rgb[1::3,1::3]]
        rgb=rgb@np.array([[1.6605,-.5876,-.0729],[-.1246,1.1329,-.0083],[-.0182,-.1006,1.1187]]).T
        rgb=np.maximum(rgb,0.)
        srgb=np.clip((rgb/(rgb+110.))**(1/2.2)*1.09,0,1)
        im=Image.fromarray(np.rint(srgb*255).astype('u1'))
        for name in (['latest'] if show else [])+([f'view_{i:04}'] if i in TEST else []):
            tmp=JOB/(name+'.part.jpg')
            im.save(tmp,quality=91)
            tmp.replace(JOB/(name+'.jpg'))
    replace(result,json.dumps(info))
    return info

if __name__=='__main__':
    for i in TEST:
        if frame_path(i).is_file():
            print(inspect(i),flush=True)
