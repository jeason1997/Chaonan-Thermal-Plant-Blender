"""把山海修订版三角网格分块，用浏览器内置 DEFLATE 解码，离线打开无需 HTTP。"""
import base64, json, zlib, io, sys, time
from pathlib import Path
from PIL import Image
import numpy as np
import os
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'tmp/web/export'
OUT=ROOT/os.environ.get('CN_WEB_ASSETS','web/assets')
CUTS=np.array([6.,3.,1.5,.75,.38,.19,.095,.047,.024,.012,.006,.003,0.])
def js(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)

class Block:
    def __init__(self):
        self.nv=self.ni=0
        self.vertices=[]
        self.indices=[]
        self.cells=[]
    def add(self,tri,steps,tier):
        ids=np.argsort(steps,kind='stable')
        flat=tri[ids].reshape(-1,4)
        v=flat[:,:3]
        low=v.min(0).astype('d')
        high=v.max(0).astype('d')
        # 相邻批次使用相同基准网格。每轴单独取量化单位，大地块也保留毫米高差。
        unit=2.**np.ceil(np.log2(np.maximum((high-low)/65532.,1/8192)))
        origin=np.floor(low/unit)*unit
        span=unit*65535.
        packed=np.zeros((len(flat),12),'u1')
        packed.view('<u2')[:,:3]=np.rint((v-origin)/unit).astype('<u2')
        packed[:,8:]=flat.view('u1')[:,12:]
        unique,first,inverse=np.unique(packed.view('V12').ravel(),return_index=True,return_inverse=True)
        order=np.argsort(first)
        rerank=np.zeros(len(first),'<u4')
        rerank[order]=np.arange(len(order),dtype='<u4')+self.nv
        verts=packed[first[order]]
        idx=rerank[inverse.ravel()]
        assert np.array_equal(verts[idx-self.nv],packed)
        counts=(np.bincount(steps,minlength=len(CUTS)).cumsum()*3).tolist()
        self.cells.append([self.ni,*origin.tolist(),*span.tolist(),*low.round(3).tolist(),*high.round(3).tolist(),counts])
        self.vertices.append(verts);self.indices.append(idx)
        self.nv+=len(verts);self.ni+=len(idx)
    def flush(self,index,tier):
        if not self.ni:return
        verts=np.concatenate(self.vertices)
        # 位置、颜色和索引分别按字节平面编码，索引按相邻差值存储。
        tri=np.concatenate(self.indices)
        delta=tri.copy()
        delta[1:]-=tri[:-1]
        raw=verts[:,[0,1,2,3,4,5,8,9,10,11]].tobytes()+delta.view('u1').reshape(-1,4).T.tobytes()
        data=zlib.compress(raw,4)
        assert zlib.decompress(data)==raw and len(raw)==10*self.nv+4*self.ni
        no=len(index)
        name=f'sector-{no:02}.js'
        (OUT/name).write_bytes(b'CN_SECTOR('+str(no).encode()+b',"'+base64.b64encode(data)+b'");\n')
        index.append([name,self.nv,self.ni,len(data),self.cells,tier])
        print(name,self.nv,self.ni//3,len(data),flush=True)
        self.__init__()

def horizon(parts):
    # 合并网格顶点保留连续的山脊线。桌面加载完完整远山后会替换这层。
    a=np.concatenate(parts)
    xyz=a[:,:,:3].reshape(-1,3)
    q=np.rint(xyz/np.array([42,42,20],'f')).astype('i8')
    key=(q[:,0]*100000+q[:,1])*10000+q[:,2]
    _,ids,n=np.unique(key,return_inverse=True,return_counts=True)
    ids=ids.reshape(-1)
    centers=np.column_stack([np.bincount(ids,weights=x)/n for x in xyz.T])
    tri=ids.reshape(-1,3)
    good=(tri[:,0]!=tri[:,1])&(tri[:,1]!=tri[:,2])&(tri[:,2]!=tri[:,0])
    result=a[good].copy()
    result[:,:,:3]=centers[tri[good]]
    return result

def stream_mesh(raw,batches):
    # 0 厂区首屏，1 地平线和大体量，2 街区结构，3 建筑部件，4 门窗及管道，
    # 5 精细附件，6 树影，7 完整远山，8 轻量远山。0 至 7 互斥且合计覆盖全部原三角面。
    queue=[[] for _ in range(9)]
    mountains=[]
    for start,size,*bounds in batches:
        a=raw[start:start+size].reshape(-1,3,4)
        xyz=a[:,:,:3];u=xyz[:,1]-xyz[:,0];v=xyz[:,2]-xyz[:,0]
        area2=np.linalg.norm(np.cross(u,v),axis=1)
        longest=np.maximum(np.linalg.norm(u,axis=1),np.linalg.norm(v,axis=1))
        kind=a.view('u1')[:,0,15]
        value=np.maximum(np.sqrt(area2),longest*.059)
        value[(kind==8)|(kind==17)|(kind==23)]=np.maximum(value[(kind==8)|(kind==17)|(kind==23)],2.)
        value[(kind>=2)&(kind<=4)]*=4.
        levels=np.searchsorted(-CUTS,-value).clip(0,len(CUTS)-1).astype('u1')
        centers=xyz[:,:,:2].mean(1)
        d=np.abs(centers).max(1)
        core=((d<232)&(levels<3))|((d<550)&(levels<1))|(value>56.)
        layer=np.select([kind==17,kind==22,core,(levels<=1)&((d<820)|(value>8.)),levels<=2,levels<=4,levels<=6],[7,6,0,1,2,3,4],5)
        for t in np.unique(layer):
            mask=layer==t
            pts=a[mask];lod=levels[mask]
            if t==7:mountains.append(pts)
            mid=centers[mask].mean(0)
            # 相邻批次按地理位置并包，避免去村庄时连整条海岸一起读取。
            span=128 if max(abs(mid))<500 else 480
            cell=tuple(np.floor(mid/span).astype(int))
            key=(int(max(abs(mid))//span),*cell)
            for pos in range(0,len(pts),46000):
                queue[t].append((key,pts[pos:pos+46000],lod[pos:pos+46000]))
    if mountains:
        lite=horizon(mountains)
        for pos in range(0,len(lite),46000):
            piece=lite[pos:pos+46000]
            queue[8].append(((0,0,0),piece,np.zeros(len(piece),'u1')))
    index=[];blk=Block()
    for t,layer in enumerate(queue):
        last=None
        for key,pts,lod in sorted(layer,key=lambda e:e[0]):
            if blk.ni/3+len(pts)>56000 or (t in (2,3,4,5,6) and last!=key and blk.ni>=78000):
                blk.flush(index,t)
            blk.add(pts,lod,t);last=key
        blk.flush(index,t)
        layer.clear()
    assert sum(a[2] for a in index if a[5]!=8)==len(raw)
    for tier in range(9):
        rows=[m for m in index if m[5]==tier]
        print('层',tier,len(rows),'显存 MiB',round(sum(m[1]*12+4*m[2] for m in rows)/2**20,2),'传输 MiB',round(sum(m[3]*4/3 for m in rows)/2**20,2))
    return index

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    stack=Image.open(SRC/'stack.png').convert('RGB')
    buf=io.BytesIO()
    stack.save(buf,format='JPEG',quality=95,subsampling=0)
    (OUT/'tower.js').write_text("window.CN_TEXTURES.stack='data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()+"';\n",'utf8')
    lights=np.asarray(json.loads((SRC/'lights.json').read_text('utf8')))
    track=json.loads((SRC/'route.json').read_text('utf8'))
    scene=json.loads((SRC/'scene.json').read_text('utf8'))
    assert len(track)==601 and np.isfinite(track).all()
    (OUT/'environment.js').write_text('window.CN_LIGHTS='+js(lights.round(4).tolist())+';\nwindow.CN_PATH='+js(track)+';\nwindow.CN_SCENE='+js(scene)+';\n','utf8')
    batches=json.loads((SRC/'mesh.json').read_text())
    raw=np.memmap(SRC/'mesh.bin',dtype='<f4',mode='r').reshape(-1,4)
    index=stream_mesh(raw,batches)
    (OUT/'catalog.js').write_text('window.CN_CUTS='+js(CUTS.tolist())+';\nwindow.CN_MAP='+js(index)+';\n','utf8')
    print('完整三角面',len(raw)//3,'GPU 缓冲 MiB',round(sum(a[1]*12+a[2]*4 for a in index)/2**20,1))
if __name__=='__main__':main()
