"""从正式 HDR10 队列导出同一亮度映射的全范围 16 位 PQ PNG，保留色域与母版信息。"""
from pathlib import Path
import struct, zlib, sys
import numpy as np
from encode_hdr10 import ROOT, FRAMES, read_frames, extend, LIGHT

def chunk(tag, data):
    return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))

def export(index):
    source=FRAMES/f'{index:04}.png'
    rgb,peak=next(read_frames([source]))
    out=np.rint(extend(rgb,peak)).astype('>u2')
    height,width=out.shape[:2]
    nits=LIGHT[np.amax(out,axis=2)]
    cll,fall=nits.max(),nits.mean()
    dst=ROOT/f'潮南漫游_HDR_{index:04}.png'
    body=b'\x89PNG\r\n\x1a\n'
    body+=chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,16,2,0,0,0))
    body+=chunk(b'cICP',bytes([9,16,0,1]))
    body+=chunk(b'mDCV',struct.pack('>8H2I',34000,16000,13250,34500,7500,3000,15635,16450,16000000,50))
    body+=chunk(b'cLLI',struct.pack('>2I',round(cll*10000),round(fall*10000)))
    rows=b''.join(b'\0'+row.tobytes() for row in out)
    body+=chunk(b'IDAT',zlib.compress(rows,4))+chunk(b'IEND',b'')
    dst.write_bytes(body)
    back,high=next(read_frames([dst]))
    assert np.array_equal(back,out)
    print(dst.name,round(cll),round(fall),len(body))

if __name__=='__main__':
    for f in sys.argv[1:]:
        export(int(f))
